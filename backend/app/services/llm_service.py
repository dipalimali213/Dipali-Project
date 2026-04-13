import asyncio
import json
import logging
import re
from typing import Any

from google.genai import Client
from openai import AsyncOpenAI

from app.core.config import get_settings
from app.db.cache import cache_manager
from app.models.schemas import LLMExtraction, SummaryBlock
from app.services.entity_fallback import spacy_fallback
from app.utils.text_utils import chunk_text, stable_hash


SYSTEM_PROMPT = (
    "You are a document analysis AI. You MUST RETURN ONLY AND EXACTLY a JSON object. "
    "NO markdown. NO extra text. NO explanations. NO markdown code blocks. "
    "Start with { and end with }. All strings must use double quotes. "
    "Temperature: cold analysis. Be factual and brief."
)

EXTRACTION_PROMPT_TEMPLATE = (
    "Analyze this document and extract structured data. Return ONLY a JSON object "
    "(no markdown, no text before or after).\n\n"
    "Required JSON structure (ALL fields must exist. Use empty strings/lists if data missing):\n"
    "{{\n"
    '  "document_type": "one of: invoice, medical_report, research_paper, receipt, legal_document, or unknown",\n'
    '  "entities": {{\n'
    '    "Name": ["array of names found"],\n'
    '    "Date": ["dates in YYYY-MM-DD format"],\n'
    '    "Amount": ["monetary amounts"],\n'
    '    "Organization": ["company/org names"],\n'
    '    "Location": ["places/addresses"],\n'
    '    "IDs": ["document IDs, invoice numbers, etc"]\n'
    "  }},\n"
    '  "summary": {{\n'
    '    "short": "very brief summary (max 100 chars)",\n'
    '    "detailed": "full summary (max 500 chars)"\n'
    "  }},\n"
    '  "highlights": ["key points as list of strings"],\n'
    '  "anomalies": ["unusual findings or missing expected info"],\n'
    '  "confidence_score": 0.85\n'
    "}}\n\n"
    "RULES:\n"
    "1. Return ONLY valid JSON. No markdown. No text before/after.\n"
    "2. All required fields must be present.\n"
    "3. JSON must be properly closed with }}}}.\n"
    "4. Use empty strings and empty arrays if data is missing.\n"
    "5. confidence_score between 0.0 and 1.0.\n\n"
    "Document text:\n{text}"
)

logger = logging.getLogger("app.llm")
logger.setLevel(logging.INFO)


def _terminal_log(message: str) -> None:
    print(message)
    logger.info(message)


def safe_json_parse(content: str, log_func=None) -> dict[str, Any]:
    """
    Safely parse JSON with multiple fallback strategies.
    
    Strategies:
    1. Direct json.loads() - works for valid JSON
    2. Remove trailing commas - fixes common malformations
    3. Extract JSON using regex - removes markdown/text wrapping
    4. Unwrap markdown code blocks - handles ```json ... ``` wrapping
    5. Character-by-character extraction - recovers partially broken JSON
    
    Returns parsed dict or raises ValueError with diagnostic info.
    """
    if not content or not content.strip():
        raise ValueError("Empty response from LLM")
    
    log_func = log_func or _terminal_log
    content = content.strip()
    
    # Strategy 1: Direct parse (most common success path)
    try:
        result = json.loads(content)
        log_func("JSON PARSE: ✓ Direct parsing succeeded")
        return result
    except json.JSONDecodeError as e:
        log_func(f"JSON PARSE: ✗ Direct parsing failed: {e}")
    
    # Strategy 2: Remove trailing commas
    try:
        content_fixed = re.sub(r',(\s*[}\]])', r'\1', content)
        result = json.loads(content_fixed)
        log_func("JSON PARSE: ✓ Fixed trailing commas")
        return result
    except json.JSONDecodeError as e:
        log_func(f"JSON PARSE: ✗ Trailing comma fix failed: {e}")
    
    # Strategy 3: Unwrap markdown code blocks
    try:
        # Remove markdown code block markers ```json ... ```
        match = re.search(r'```(?:json)?\s*(\{[\s\S]*?\})\s*```', content)
        if match:
            content_unwrapped = match.group(1)
            result = json.loads(content_unwrapped)
            log_func("JSON PARSE: ✓ Removed markdown code block wrapper")
            return result
    except json.JSONDecodeError as e:
        log_func(f"JSON PARSE: ✗ Markdown unwrap failed: {e}")
    
    # Strategy 4: Extract JSON object using regex
    try:
        # Find first { to last }
        match = re.search(r'\{[\s\S]*\}', content)
        if match:
            content_extracted = match.group(0)
            # Remove trailing commas before retry
            content_extracted = re.sub(r',(\s*[}\]])', r'\1', content_extracted)
            result = json.loads(content_extracted)
            log_func("JSON PARSE: ✓ Extracted JSON using regex and fixed commas")
            return result
    except json.JSONDecodeError as e:
        log_func(f"JSON PARSE: ✗ Regex extraction failed: {e}")
    
    # Strategy 5: Character-by-character recovery
    try:
        # Find all { and } and reconstruct valid JSON
        chars = []
        depth = 0
        in_string = False
        escape_next = False
        
        for char in content:
            if escape_next:
                chars.append(char)
                escape_next = False
                continue
            
            if char == '\\' and in_string:
                chars.append(char)
                escape_next = True
                continue
            
            if char == '"':
                in_string = not in_string
                chars.append(char)
            elif char == '{':
                depth += 1
                chars.append(char)
            elif char == '}':
                depth = max(0, depth - 1)
                chars.append(char)
                if depth == 0:
                    # Complete JSON object
                    break
            else:
                chars.append(char)
        
        if depth > 0:
            chars.append('}' * depth)  # Close unclosed braces
        
        content_recovered = ''.join(chars)
        content_recovered = re.sub(r',(\s*[}\]])', r'\1', content_recovered)
        
        result = json.loads(content_recovered)
        log_func("JSON PARSE: ✓ Recovered via character-by-character parsing")
        return result
    except json.JSONDecodeError as e:
        log_func(f"JSON PARSE: ✗ Character recovery failed: {e}")
    
    # All strategies failed - provide diagnostic
    log_func(f"JSON PARSE: ✗✗✗ All 5 strategies failed. Content preview: {content[:200]}")
    raise ValueError(
        f"JSON parsing failed after 5 fallback strategies. "
        f"LLM response may be truncated or malformed. "
        f"Response preview: {content[:200]}"
    )



class LLMService:
    def __init__(self) -> None:
        settings = get_settings()
        self.provider = settings.llm_provider.lower().strip()
        self.openai_model = settings.openai_model
        self.gemini_model = settings.gemini_model
        self.openai_client = AsyncOpenAI(api_key=settings.openai_api_key) if settings.openai_api_key else None
        self.gemini_client = Client(api_key=settings.gemini_api_key) if settings.gemini_api_key else None

        openai_masked = self._mask_secret(settings.openai_api_key)
        gemini_masked = self._mask_secret(settings.gemini_api_key)
        logger.info(
            "LLM CONFIG: provider=%s openai_key=%s gemini_key=%s openai_model=%s gemini_model=%s",
            self.provider,
            openai_masked,
            gemini_masked,
            self.openai_model,
            self.gemini_model,
        )
        _terminal_log(
            "LLM CONFIG LOADED | "
            f"provider={self.provider} | openai_key={openai_masked} | gemini_key={gemini_masked}"
        )

    @staticmethod
    def _mask_secret(secret: str) -> str:
        if not secret:
            return "NOT_SET"
        if len(secret) <= 8:
            return "***"
        return f"{secret[:4]}...{secret[-4:]}"

    def _resolve_provider(self) -> str:
        if self.provider == "openai":
            if self.openai_client is not None:
                return "openai"
            if self.gemini_client is not None:
                logger.warning("OPENAI key missing; falling back to Gemini provider.")
                return "gemini"
            raise RuntimeError("No valid LLM provider configured: OPENAI_API_KEY/GEMINI_API_KEY missing.")

        if self.provider == "gemini":
            if self.gemini_client is not None:
                return "gemini"
            if self.openai_client is not None:
                logger.warning("Gemini key missing; falling back to OpenAI provider.")
                return "openai"
            raise RuntimeError("No valid LLM provider configured: GEMINI_API_KEY/OPENAI_API_KEY missing.")

        if self.openai_client is not None:
            return "openai"
        if self.gemini_client is not None:
            return "gemini"
        raise RuntimeError("No valid LLM provider configured.")

    async def _cached_or_none(self, cache_key: str) -> dict[str, Any] | None:
        return await cache_manager.get_json(cache_key)

    async def _call_provider(self, provider: str, prompt: str) -> str:
        _terminal_log(f"LLM REQUEST STARTED | provider={provider}")
        _terminal_log(f"LLM REQUEST PAYLOAD PREVIEW: {prompt[:700].replace(chr(10), ' ')}")

        if provider == "gemini":
            response = await asyncio.wait_for(
                self.gemini_client.aio.models.generate_content(
                    model=self.gemini_model,
                    contents=f"{SYSTEM_PROMPT}\n\n{prompt}",
                    config={
                        "response_mime_type": "application/json",
                        "temperature": 0.1,  # Low temperature for consistent JSON
                        "max_output_tokens": 2000,  # Limit output to prevent truncation
                    },
                ),
                timeout=45,
            )
            raw = (response.text or "{}").strip()
            _terminal_log(f"LLM RESPONSE RECEIVED | provider={provider} | chars={len(raw)}")
            _terminal_log(f"LLM RAW RESPONSE: {raw[:1000]}")
            return raw

        response = await asyncio.wait_for(
            self.openai_client.chat.completions.create(
                model=self.openai_model,
                temperature=0.1,  # Low temperature for consistent output
                max_tokens=2000,  # Limit output tokens
                response_format={"type": "json_object"},
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": prompt},
                ],
            ),
            timeout=45,
        )
        raw = response.choices[0].message.content or "{}"
        _terminal_log(f"LLM RESPONSE RECEIVED | provider={provider} | chars={len(raw)}")
        _terminal_log(f"LLM RAW RESPONSE: {raw[:1000]}")
        return raw

    async def _call_llm_once(self, prompt: str) -> str:
        primary = self._resolve_provider()
        secondary = "gemini" if primary == "openai" else "openai"

        try:
            return await self._call_provider(primary, prompt)
        except Exception as primary_exc:
            logger.exception("LLM API ERROR: provider=%s error=%s", primary, str(primary_exc))
            _terminal_log(f"LLM API ERROR: provider={primary} error={primary_exc}")

            fallback_available = (secondary == "openai" and self.openai_client is not None) or (
                secondary == "gemini" and self.gemini_client is not None
            )
            if not fallback_available:
                raise

            _terminal_log(f"LLM PROVIDER FAILOVER: trying secondary provider={secondary}")
            return await self._call_provider(secondary, prompt)

    async def _call_llm_with_retry(self, prompt: str, max_attempts: int = 2) -> str:
        last_error: Exception | None = None
        for attempt in range(1, max_attempts + 1):
            try:
                return await self._call_llm_once(prompt)
            except Exception as exc:
                last_error = exc
                logger.exception("LLM API ERROR: attempt=%s error=%s", attempt, str(exc))
                _terminal_log(f"LLM API ERROR: attempt={attempt} error={exc}")
                if attempt < max_attempts:
                    logger.warning("RETRYING LLM CALL (Attempt %s)", attempt + 1)
                    _terminal_log(f"RETRYING LLM CALL (Attempt {attempt + 1})")
        raise RuntimeError(f"LLM call failed after {max_attempts} attempts: {last_error}")

    async def _call_llm_with_parse_retry(self, prompt: str, max_api_attempts: int = 2, max_parse_attempts: int = 2) -> dict[str, Any]:
        """
        Combined retry mechanism for both API calls and JSON parsing.
        
        If JSON parsing fails, we retry the ENTIRE pipeline (API + parsing) up to max_parse_attempts times.
        This gives the LLM another chance to produce valid JSON.
        
        Args:
            prompt: The prompt to send to LLM
            max_api_attempts: Max retries for individual API calls (transient errors)
            max_parse_attempts: Max times to retry entire pipeline if parsing fails
        
        Returns:
            Parsed JSON dict
        
        Raises:
            RuntimeError: If all retries exhausted for API
            ValueError: If JSON parsing fails even after retries
        """
        last_error: Exception | None = None
        
        for parse_attempt in range(1, max_parse_attempts + 1):
            try:
                _terminal_log(f"LLM PARSE ATTEMPT: {parse_attempt}/{max_parse_attempts}")
                
                # Get raw response from LLM
                llm_raw = await self._call_llm_with_retry(prompt, max_attempts=max_api_attempts)
                
                # Try to parse it
                parsed = await self._parse_json(llm_raw)
                _terminal_log("LLM JSON PARSING: ✓ Success")
                return parsed
                
            except ValueError as parse_exc:
                # JSON parsing failed
                last_error = parse_exc
                logger.warning("LLM JSON PARSE ERROR (attempt %s): %s", parse_attempt, str(parse_exc))
                _terminal_log(f"LLM JSON PARSE ERROR (attempt {parse_attempt}): {parse_exc}")
                
                if parse_attempt < max_parse_attempts:
                    _terminal_log(f"RETRYING ENTIRE PIPELINE (Parse attempt {parse_attempt + 1}/{max_parse_attempts})")
                else:
                    # All parse attempts exhausted
                    logger.exception("FINAL JSON PARSE FAILURE: All %s parse attempts exhausted", max_parse_attempts)
                    raise ValueError(
                        f"JSON parsing failed after {max_parse_attempts} complete pipeline retries. "
                        f"LLM may not be configured correctly or response consistently malformed. "
                        f"Last error: {last_error}"
                    )
            
            except RuntimeError as api_exc:
                # API call failed - don't retry parsing
                logger.exception("LLM API ERROR (parse attempt %s): %s", parse_attempt, str(api_exc))
                _terminal_log(f"LLM API ERROR (parse attempt {parse_attempt}): {api_exc}")
                raise

    async def _parse_json(self, content: str) -> dict[str, Any]:
        """Parse JSON with advanced fallback strategies."""
        try:
            return safe_json_parse(content, log_func=_terminal_log)
        except ValueError as exc:
            logger.exception("JSON PARSE FAILED: %s", str(exc))
            _terminal_log(f"JSON PARSE FAILED: {exc}")
            raise

    def _validate_payload(self, payload: dict[str, Any]) -> None:
        required_keys = {"document_type", "entities", "summary", "highlights", "anomalies", "confidence_score"}
        missing = [key for key in required_keys if key not in payload]
        if missing:
            raise ValueError(f"Missing required JSON keys: {missing}")

        if not isinstance(payload.get("entities"), dict):
            raise ValueError("entities must be an object")

        summary = payload.get("summary")
        if not isinstance(summary, dict) or "short" not in summary or "detailed" not in summary:
            raise ValueError("summary must contain short and detailed")

        if not isinstance(payload.get("highlights"), list):
            raise ValueError("highlights must be a list")
        if not isinstance(payload.get("anomalies"), list):
            raise ValueError("anomalies must be a list")

    def _normalize_extraction(self, payload: dict[str, Any]) -> LLMExtraction:
        summary = payload.get("summary") or {}
        entities = payload.get("entities") or {}

        return LLMExtraction(
            document_type=str(payload.get("document_type", "unknown") or "unknown"),
            entities={
                "Name": entities.get("Name", []),
                "Date": entities.get("Date", []),
                "Amount": entities.get("Amount", []),
                "Organization": entities.get("Organization", []),
                "Location": entities.get("Location", []),
                "IDs": entities.get("IDs", []),
            },
            summary=SummaryBlock(
                short=str(summary.get("short", "")),
                detailed=str(summary.get("detailed", "")),
            ),
            highlights=[str(item) for item in payload.get("highlights", [])],
            anomalies=[str(item) for item in payload.get("anomalies", [])],
            confidence_score=float(payload.get("confidence_score", 0.0) or 0.0),
        )

    def _classify_document_type_fallback(self, text: str) -> str:
        lowered = text.lower()
        rules = [
            ("invoice", ["invoice", "bill to", "subtotal", "tax"]),
            ("medical_report", ["patient", "diagnosis", "prescription", "hospital", "clinical"]),
            ("research_paper", ["abstract", "methodology", "references", "experiment"]),
            ("receipt", ["receipt", "paid", "cashier", "total amount"]),
            ("legal_document", ["agreement", "contract", "party", "whereas", "witnesseth"]),
        ]
        for doc_type, keywords in rules:
            if any(keyword in lowered for keyword in keywords):
                return doc_type
        return "unknown"

    def _merge_partial_with_fallback(self, extraction: LLMExtraction, text: str, llm_failed: bool) -> LLMExtraction:
        fallback_entities = spacy_fallback.extract(text)

        for key in ["Name", "Date", "Amount", "Organization", "Location", "IDs"]:
            llm_values = extraction.entities.get(key, []) if isinstance(extraction.entities, dict) else []
            if not llm_values and isinstance(fallback_entities.get(key), list):
                extraction.entities[key] = fallback_entities.get(key, [])

        if extraction.document_type in {"", "unknown"}:
            extraction.document_type = self._classify_document_type_fallback(text)

        if not extraction.summary.short and text.strip():
            extraction.summary.short = text.strip().replace("\n", " ")[:220]
        if not extraction.summary.detailed and text.strip():
            extraction.summary.detailed = text.strip()[:1200]

        if llm_failed:
            extraction.anomalies.append("LLM call failed; fallback extraction used.")

        extraction.anomalies = list(dict.fromkeys(extraction.anomalies))
        return extraction

    async def extract(self, full_text: str) -> LLMExtraction:
        chunks = chunk_text(full_text)
        if not chunks:
            return LLMExtraction()

        chunk_results: list[LLMExtraction] = []

        for chunk in chunks:
            cache_key = f"llm:{stable_hash(chunk)}"
            cached = await self._cached_or_none(cache_key)
            if cached:
                chunk_results.append(self._normalize_extraction(cached))
                continue

            # Use improved prompt template that explicitly forbids markdown and extra text
            prompt = EXTRACTION_PROMPT_TEMPLATE.format(text=chunk)

            try:
                # Use combined retry logic: retries both API calls AND JSON parsing
                parsed = await self._call_llm_with_parse_retry(
                    prompt,
                    max_api_attempts=2,  # Retry API calls (transient errors)
                    max_parse_attempts=2  # If JSON parsing fails, retry entire pipeline
                )
                
                self._validate_payload(parsed)
                await cache_manager.set_json(cache_key, parsed, ttl_seconds=12 * 3600)
                normalized = self._normalize_extraction(parsed)
                chunk_results.append(self._merge_partial_with_fallback(normalized, chunk, llm_failed=False))
                
            except Exception as exc:
                logger.exception("FINAL FAILURE: Falling back to NER | reason=%s", str(exc))
                _terminal_log(f"FINAL FAILURE: Falling back to NER | reason={exc}")
                failed = LLMExtraction(
                    document_type="unknown",
                    entities={},
                    summary=SummaryBlock(short="", detailed=""),
                    highlights=[],
                    anomalies=[],
                    confidence_score=0.15,
                )
                chunk_results.append(self._merge_partial_with_fallback(failed, chunk, llm_failed=True))

        return self._merge_chunk_results(chunk_results)

    def _merge_chunk_results(self, chunks: list[LLMExtraction]) -> LLMExtraction:
        if not chunks:
            return LLMExtraction()

        doc_type_votes: dict[str, int] = {}
        entities: dict[str, list[Any]] = {
            "Name": [],
            "Date": [],
            "Amount": [],
            "Organization": [],
            "Location": [],
            "IDs": [],
        }
        highlights: list[str] = []
        anomalies: list[str] = []
        short_parts: list[str] = []
        detailed_parts: list[str] = []
        confidence_scores: list[float] = []

        for chunk in chunks:
            doc_type_votes[chunk.document_type] = doc_type_votes.get(chunk.document_type, 0) + 1
            for key in entities:
                values = chunk.entities.get(key, [])
                if isinstance(values, list):
                    entities[key].extend(values)
            highlights.extend(chunk.highlights)
            anomalies.extend(chunk.anomalies)
            if chunk.summary.short:
                short_parts.append(chunk.summary.short)
            if chunk.summary.detailed:
                detailed_parts.append(chunk.summary.detailed)
            confidence_scores.append(max(0.0, min(1.0, chunk.confidence_score)))

        document_type = max(doc_type_votes, key=doc_type_votes.get) if doc_type_votes else "unknown"

        for key, values in entities.items():
            entities[key] = list(dict.fromkeys(str(v) for v in values if str(v).strip()))

        return LLMExtraction(
            document_type=document_type,
            entities=entities,
            summary=SummaryBlock(
                short=" ".join(short_parts[:2])[:800],
                detailed="\n\n".join(detailed_parts)[:5000],
            ),
            highlights=list(dict.fromkeys(highlights))[:20],
            anomalies=list(dict.fromkeys(anomalies))[:20],
            confidence_score=round(sum(confidence_scores) / len(confidence_scores), 3) if confidence_scores else 0.0,
        )


llm_service = LLMService()
