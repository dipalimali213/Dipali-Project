# Error Handling & Logging

## 🛡️ Error Handling Philosophy

The system follows a **"Never Crash, Always Respond"** principle with graceful degradation at every level:

```
┌─────────────────────────────────────┐
│ Primary Method (LLM)                │
├─────────────────────────────────────┤
│ OpenAI/Gemini API Call              │
│ Retry: 2 × API calls                │
│ Retry: 2 × Parse attempts           │
└────────────┬────────────────────────┘
             │ (If all fail)
             ↓
┌─────────────────────────────────────┐
│ Secondary Method (spaCy NER)        │
├─────────────────────────────────────┤
│ Named Entity Recognition            │
│ Rule-based classification           │
└────────────┬────────────────────────┘
             │ (If both fail)
             ↓
┌─────────────────────────────────────┐
│ Tertiary: Return Partial Data       │
├─────────────────────────────────────┤
│ Whatever was extracted (partial)    │
│ Mark as fallback in response        │
│ Never return null/empty             │
└─────────────────────────────────────┘
```

---

## 🔴 Error Categories & Handling

### **1. File Upload Errors**

```
┌─ Missing file
├─ Invalid file type (not PDF/JPEG/PNG)
├─ File too large (>20MB)
├─ Corrupted file data
└─ Permission denied
```

**Handling:**
```python
async def validate_and_read_upload(file: UploadFile) -> bytes:
    # Check MIME type
    if file.content_type not in ALLOWED_TYPES:
        raise HTTPException(400, "Invalid file type")
    
    # Check file size
    content = await file.read()
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(413, "File too large")
    
    # Verify not corrupted (try to read as bytes)
    try:
        _ = bytes(content)
    except:
        raise HTTPException(422, "Corrupted file")
    
    return content
```

**HTTP Response:**
```json
{
  "error": "Invalid file type. Allowed: PDF, JPEG, PNG",
  "status": 400
}
```

---

### **2. OCR Errors**

```
┌─ PDF conversion fails
├─ Tesseract not installed
├─ Image processing error
└─ Timeout (>60 seconds)
```

**Cascade:**
```
Try Tesseract OCR
  ↓ (Fail)
Try PyMuPDF embedded text extraction
  ↓ (Fail)
Return empty string + anomaly flag
```

**Code:**
```python
async def extract_text(file_bytes: bytes) -> str:
    try:
        # Primary: Tesseract OCR
        return extract_with_tesseract(pages)
    except TesseractNotFound:
        _terminal_log("[OCR] Tesseract not available, using fallback")
        try:
            # Secondary: PyMuPDF embedded text
            return extract_pdf_text(file_bytes)
        except:
            # Tertiary: Return empty
            _terminal_log("[OCR] All methods failed, returning empty")
            return ""
```

**Confidence Penalty:**
```python
ocr_confidence = 0.60  # Fallback confidence
```

---

### **3. LLM API Errors**

```
┌─ Missing or invalid API key
├─ Rate limit exceeded (429)
├─ API timeout (>30 seconds)
├─ Model not available
└─ Network error (ECONNREFUSED, etc.)
```

**Retry Logic:**
```python
async def _call_llm_with_parse_retry(
    self,
    prompt: str,
    chunk_index: int,
    max_api_retries: int = 2
) -> Optional[Dict]:
    """
    Retry strategy:
    - API Attempt 1 → Parse Retry 1,2
    - API Attempt 2 → Parse Retry 1,2
    - Then: Fall back to spaCy
    """
    
    for api_attempt in range(max_api_retries):
        try:
            # Try API call
            response = await self._call_provider(prompt)
            
            # Try parsing (up to 2 strategies before retrying API)
            for parse_attempt in range(2):
                parsed = safe_json_parse(response)
                if parsed:
                    return parsed  # Success!
            
            # Continue to next API attempt
            
        except asyncio.TimeoutError as e:
            _terminal_log(f"[LLM] Attempt {api_attempt+1}: Timeout ({str(e)})")
            if api_attempt < max_api_retries - 1:
                continue  # Retry API
        
        except Exception as e:
            _terminal_log(f"[LLM] Attempt {api_attempt+1}: Error ({str(e)})")
            if api_attempt < max_api_retries - 1:
                continue  # Retry API
    
    # All retries exhausted → Fall back to spaCy
    return None
```

**When Triggered:**
```python
if extracted_entities is None:  # LLM failed completely
    _terminal_log("[FALLBACK] Using spaCy NER")
    extracted_entities = spacy_ner_extract(text)
    confidence_score = 0.15  # Low confidence flag
```

---

### **4. JSON Parsing Errors**

```
┌─ Trailing commas: {"key": "val",}
├─ Markdown wrapping: ```json {...}```
├─ Truncation: {"key": "val
├─ Invalid escaping: "quote in text"
└─ Extra colons: {"key":: "value"}
```

**5-Strategy Recovery:**
```python
def safe_json_parse(response: str) -> Optional[Dict]:
    """Progressive JSON parsing strategies"""
    
    # Strategy 1: Direct (70% success)
    try:
        return json.loads(response)
    except json.JSONDecodeError:
        _terminal_log("[PARSE] Strategy 1 failed, trying strategy 2...")
    
    # Strategy 2: Remove trailing commas (15%)
    try:
        cleaned = re.sub(r',(\s*[}\]])', r'\1', response)
        return json.loads(cleaned)
    except:
        _terminal_log("[PARSE] Strategy 2 failed, trying strategy 3...")
    
    # Strategy 3: Unwrap markdown (8%)
    try:
        if '```' in response:
            response = response.split('```')[1]
        return json.loads(response)
    except:
        _terminal_log("[PARSE] Strategy 3 failed, trying strategy 4...")
    
    # Strategy 4: Regex + comma fix (5%)
    try:
        match = re.search(r'\{.*\}', response, re.DOTALL)
        if match:
            json_str = match.group()
            json_str = re.sub(r',(\s*[}\]])', r'\1', json_str)
            return json.loads(json_str)
    except:
        _terminal_log("[PARSE] Strategy 4 failed, trying strategy 5...")
    
    # Strategy 5: Character recovery (2%)
    try:
        recovered = _recover_json_chars(response)
        return json.loads(recovered)
    except:
        _terminal_log("[PARSE] All strategies failed")
        return None
```

---

### **5. Validation Errors**

```
┌─ Missing required fields
├─ Invalid data types
├─ Confidence not in range [0, 1]
└─ Invalid date format
```

**Handling:**
```python
def validate_extraction(extracted: Dict) -> bool:
    """Validate extracted entities meet requirements"""
    
    required_keys = {"document_type", "entities", "summary"}
    if not all(key in extracted for key in required_keys):
        _terminal_log("[VALIDATE] Missing required keys")
        return False
    
    # Validate entities
    for entity_name, entity_data in extracted.get("entities", {}).items():
        if "value" not in entity_data or "confidence" not in entity_data:
            _terminal_log(f"[VALIDATE] Entity {entity_name}: Missing value or confidence")
            return False
        
        # Validate confidence is in range
        conf = entity_data["confidence"]
        if not isinstance(conf, (int, float)) or not (0 <= conf <= 1):
            _terminal_log(f"[VALIDATE] Entity {entity_name}: Invalid confidence {conf}")
            return False
    
    return True
```

---

## 📝 Logging System

### **Terminal Logging (_terminal_log)**

```python
def _terminal_log(self, message: str):
    """Print to terminal with timestamp"""
    timestamp = datetime.now().isoformat()
    print(f"[{timestamp}] {message}")
```

**Output Examples:**
```
[2024-01-15T10:30:00.123456] [FILE] Validated PDF (102KB)
[2024-01-15T10:30:01.234567] [OCR] Extracted text from 3 pages (4,521 chars)
[2024-01-15T10:30:02.345678] [STRUCTURE] Created 2 chunks (2000 chars each)
[2024-01-15T10:30:03.456789] [LLM] Chunk 1/2: Calling OpenAI...
[2024-01-15T10:30:04.567890] [LLM] Chunk 1/2: API response (542 chars)
[2024-01-15T10:30:04.678901] [PARSE] Strategy 1 (direct): ✓ SUCCESS
[2024-01-15T10:30:05.789012] [VALIDATE] Extraction: ✓ VALID
[2024-01-15T10:30:06.890123] [INSIGHT] Timeline: 1 event, Highlights: 3
[2024-01-15T10:30:07.901234] Document processing completed (7.2 seconds)
```

### **Log Categories**

| Tag | Purpose |
|-----|---------|
| `[FILE]` | File upload/validation |
| `[OCR]` | Text extraction |
| `[STRUCTURE]` | Text preprocessing |
| `[LLM]` | LLM API calls |
| `[PARSE]` | JSON parsing |
| `[VALIDATE]` | Data validation |
| `[INSIGHT]` | Insight generation |
| `[CACHE]` | Cache operations |
| `[ERROR]` | Error conditions |
| `[FALLBACK]` | Fallback mechanisms |

---

### **Log File (Application Logs)**

```python
import logging

logger = logging.getLogger(__name__)
handler = logging.FileHandler('backend.log')
formatter = logging.Formatter(
    '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
handler.setFormatter(formatter)
logger.addHandler(handler)

# Usage
logger.info("Document processing started")
logger.warning("Fallback to spaCy NER")
logger.error("API timeout after 30 seconds")
```

**Log File Output:**
```
2024-01-15 10:30:00,123 - app.services.llm_service - INFO - Document processing started
2024-01-15 10:30:04,567 - app.services.llm_service - WARNING - Fallback to spaCy NER used
2024-01-15 10:30:07,890 - app.services.llm_service - ERROR - MongoDB connection failed
```

---

## 🔄 Error Recovery Flows

### **LLM Extraction Failure Flow**

```
Start LLM extraction
  ├─ API Call Attempt 1
  │  ├─ Success → Parse (Strategy 1)
  │  │  ├─ Valid → Return results
  │  │  └─ Invalid → Parse (Strategy 2-5)
  │  │     ├─ Valid → Return results
  │  │     └─ Invalid → Continue to Attempt 2
  │  └─ Fail (timeout/network) → Continue to Attempt 2
  │
  ├─ API Call Attempt 2
  │  ├─ Success → Parse (Strategy 1-5)
  │  │  ├─ Valid → Return results
  │  │  └─ Invalid → Continue to Fallback
  │  └─ Fail → Continue to Fallback
  │
  ├─ FALLBACK: spaCy NER
  │  ├─ Extract entities (basic)
  │  ├─ Set confidence = 0.15
  │  └─ Return results
  │
  └─ If spaCy also unavailable
     ├─ Return empty entities
     ├─ Mark anomaly: "No extraction method available"
     └─ Return minimal response
```

---

## 🚨 HTTP Error Responses

### **400 Bad Request**
```json
{
  "error": "Invalid file type",
  "detail": "Allowed types: PDF, JPEG, PNG",
  "status": 400
}
```

### **413 Payload Too Large**
```json
{
  "error": "File too large",
  "detail": "Maximum size: 20MB, received: 45MB",
  "status": 413
}
```

### **500 Internal Server Error** (with partial data)
```json
{
  "document_id": "550e8400-e29b-41d4-a716-446655440000",
  "error": "Partial processing completed",
  "extraction_method": "spacy",
  "fallback_used": true,
  "entities": {
    "vendor": {"value": "Acme Corp", "confidence": 0.15}
  },
  "summary": "Document processed via fallback method (LLM unavailable)",
  "anomalies": ["LLM extraction failed after 4 retries", "No API key configured"],
  "status": 500
}
```

---

## 💡 Best Practices for Error Handling

1. **Log Everything at Every Step**
   ```python
   _terminal_log(f"[STEP] Starting operation X")
   # ... do operation
   _terminal_log(f"[STEP] Operation X completed successfully")
   ```

2. **Always Provide Fallback**
   - Never return null
   - Always return valid response structure
   - Mark fallback use in response

3. **Set Appropriate Confidence**
   - Primary method: 0.85-0.99
   - Fallback method: 0.10-0.40
   - Failed method: 0.00

4. **Include Error Context in Anomalies**
   ```python
   if extraction_failed:
       result["anomalies"].append(
           f"Extraction failed: {error_reason}"
       )
   ```

5. **Implement Circuit Breaker Pattern**
   ```python
   if failed_api_calls > 3:
       use_local_model = True  # Stop hammering API
   ```

---

## 📊 Monitoring & Debugging

### **Health Check Endpoint**

```bash
curl http://localhost:8000/api/v1/health
```

**Response:**
```json
{
  "status": "ok",
  "timestamp": "2024-01-15T10:30:00Z",
  "version": "1.0.0",
  "services": {
    "openai": "ok",
    "gemini": "ok",
    "mongodb": "error",
    "redis": "ok"
  }
}
```

### **Reading Backend Logs**

```bash
# Terminal output (real-time)
python run_local.py

# Log file
tail -f backend.log

# Filter by category
grep "[LLM]" backend.log
grep "[ERROR]" backend.log
```

---

## 🔍 Common Issues & Debug Steps

| Symptom | Debug Steps |
|---------|------------|
| "JSON parsing failed" | Check response in terminal logs, verify LLM output |
| Slow processing | Look for API timeout (30s) or OCR latency (1-2s) |
| Missing entities | Check if spaCy fallback was used, verify test extraction |
| Low confidence | Multiple fallbacks triggered, check API key configuration |

---

## 📚 Related Documents

- [LLM Pipeline (JSON Parsing Details)](LLM_PIPELINE.md)
- [Backend Implementation](BACKEND.md)
- [Confidence Scoring](CONFIDENCE.md)
