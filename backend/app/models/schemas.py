from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


class OCRPage(BaseModel):
    page_number: int
    text: str
    confidence: float = 0.0


class OCRResult(BaseModel):
    pages: list[OCRPage]
    average_confidence: float = 0.0


class StructuredPage(BaseModel):
    page_number: int
    title: str | None = None
    headings: list[str] = Field(default_factory=list)
    paragraphs: list[str] = Field(default_factory=list)
    tables: list[list[str]] = Field(default_factory=list)


class SummaryBlock(BaseModel):
    short: str = ""
    detailed: str = ""


class LLMExtraction(BaseModel):
    document_type: str = "unknown"
    entities: dict[str, Any] = Field(default_factory=dict)
    summary: SummaryBlock = Field(default_factory=SummaryBlock)
    highlights: list[str] = Field(default_factory=list)
    anomalies: list[str] = Field(default_factory=list)
    confidence_score: float = 0.0


class TimelineEvent(BaseModel):
    date: str
    label: str


class InsightResult(BaseModel):
    timeline: list[TimelineEvent] = Field(default_factory=list)
    key_insights: list[str] = Field(default_factory=list)
    risk_patterns: list[str] = Field(default_factory=list)


class ConfidenceBreakdown(BaseModel):
    ocr_confidence: float
    llm_confidence: float
    combined_confidence: float


class ProcessedDocumentResponse(BaseModel):
    id: str
    filename: str
    mime_type: str
    raw_ocr: OCRResult
    structured_content: list[StructuredPage]
    extraction: LLMExtraction
    insights: InsightResult
    confidence: ConfidenceBreakdown
    created_at: datetime


class UploadResponse(BaseModel):
    success: bool
    filename: str
    mime_type: str
    size_bytes: int
    temp_file_path: str
    message: str


class StoredDocument(BaseModel):
    filename: str
    mime_type: str
    raw_ocr: dict[str, Any]
    structured_content: list[dict[str, Any]]
    extraction: dict[str, Any]
    insights: dict[str, Any]
    confidence: dict[str, float]
    created_at: datetime = Field(default_factory=datetime.utcnow)


class CorrectionRequest(BaseModel):
    entities: dict[str, Any] | None = None
    summary: SummaryBlock | None = None
    highlights: list[str] | None = None
    anomalies: list[str] | None = None


DocumentType = Literal[
    "invoice",
    "medical_report",
    "research_paper",
    "receipt",
    "legal",
    "bank_statement",
    "unknown",
]
