from typing import Any

from app.models.schemas import InsightResult, LLMExtraction, TimelineEvent
from app.utils.text_utils import extract_dates, normalize_date


class InsightService:
    risk_keywords = {
        "urgent": "Urgency indicator detected",
        "overdue": "Potential overdue obligation",
        "penalty": "Penalty-related language found",
        "fraud": "Fraud risk keyword detected",
        "critical": "Critical severity marker present",
        "dispute": "Dispute/legal contention language present",
    }

    def generate_timeline(self, text: str, extraction: LLMExtraction) -> list[TimelineEvent]:
        date_candidates = []
        entity_dates = extraction.entities.get("Date", []) if extraction.entities else []
        date_candidates.extend([str(d) for d in entity_dates])
        date_candidates.extend(extract_dates(text))

        timeline = []
        for date in list(dict.fromkeys(date_candidates))[:20]:
            timeline.append(TimelineEvent(date=normalize_date(date), label=f"Document event around {date}"))

        timeline.sort(key=lambda item: item.date)
        return timeline

    def generate_key_insights(self, extraction: LLMExtraction) -> list[str]:
        insights = []
        if extraction.document_type and extraction.document_type != "unknown":
            insights.append(f"Document classified as {extraction.document_type}.")

        total_entities = sum(len(v) for v in extraction.entities.values() if isinstance(v, list))
        insights.append(f"Extracted approximately {total_entities} entities.")

        if extraction.anomalies:
            insights.append(f"Detected {len(extraction.anomalies)} anomaly indicators.")

        if extraction.highlights:
            insights.append("High-value highlights were identified for quick review.")

        return insights

    def detect_risk_patterns(self, text: str) -> list[str]:
        lowered = text.lower()
        findings = [message for keyword, message in self.risk_keywords.items() if keyword in lowered]
        return findings

    def build_insights(self, full_text: str, extraction: LLMExtraction) -> InsightResult:
        return InsightResult(
            timeline=self.generate_timeline(full_text, extraction),
            key_insights=self.generate_key_insights(extraction),
            risk_patterns=self.detect_risk_patterns(full_text),
        )

    def compute_llm_confidence(self, extraction: LLMExtraction) -> float:
        required_entity_groups = ["Name", "Date", "Amount", "Organization", "Location", "IDs"]
        non_empty_groups = 0
        total_entities = 0

        for group in required_entity_groups:
            values = extraction.entities.get(group, []) if extraction.entities else []
            if isinstance(values, list) and values:
                non_empty_groups += 1
                total_entities += len(values)

        completeness_score = non_empty_groups / len(required_entity_groups)
        entity_density_score = min(total_entities / 25, 1.0)
        json_quality_score = 1.0 if extraction.summary.short or extraction.summary.detailed else 0.2

        computed = 0.45 * completeness_score + 0.35 * entity_density_score + 0.20 * json_quality_score
        model_score = max(0.0, min(1.0, extraction.confidence_score))

        return round(0.7 * computed + 0.3 * model_score, 3)


insight_service = InsightService()
