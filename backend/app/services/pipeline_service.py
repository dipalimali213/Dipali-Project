from datetime import datetime
from typing import Any
from uuid import uuid4

from bson import ObjectId

from app.db.cache import cache_manager
from app.db.mongo import mongo_manager
from app.models.schemas import (
    ConfidenceBreakdown,
    LLMExtraction,
    OCRResult,
    ProcessedDocumentResponse,
    StoredDocument,
)
from app.services.insight_service import insight_service
from app.services.llm_service import llm_service
from app.services.ocr_service import OCRService
from app.services.structure_service import StructureService
from app.utils.text_utils import stable_hash


class PipelineService:
    def __init__(self) -> None:
        self.ocr_service = OCRService()
        self.structure_service = StructureService()
        self.memory_store: dict[str, dict[str, Any]] = {}

    async def process_document(self, filename: str, mime_type: str, file_bytes: bytes) -> ProcessedDocumentResponse:
        cache_key = f"ocr:{stable_hash(filename + str(len(file_bytes)) + mime_type)}"
        cached_ocr = await cache_manager.get_json(cache_key)

        if cached_ocr:
            ocr_result = OCRResult.model_validate(cached_ocr)
        else:
            if mime_type == "application/pdf":
                ocr_result = await self.ocr_service.extract_from_pdf(file_bytes)
            else:
                ocr_result = await self.ocr_service.extract_from_image(file_bytes)
            await cache_manager.set_json(cache_key, ocr_result.model_dump(), ttl_seconds=24 * 3600)

        structured_pages = self.structure_service.structure_document(ocr_result)
        full_text = "\n\n".join(page.text for page in ocr_result.pages)

        if not full_text.strip():
            extraction = LLMExtraction(
                document_type="unknown",
                entities={"Name": [], "Date": [], "Amount": [], "Organization": [], "Location": [], "IDs": []},
                summary={"short": "No text could be extracted from this document.", "detailed": "OCR produced empty output."},
                highlights=[],
                anomalies=["Empty OCR text. Verify input quality or OCR dependencies."],
                confidence_score=0.0,
            )
        else:
            extraction = await llm_service.extract(full_text)

        insights = insight_service.build_insights(full_text, extraction)

        ocr_conf = round((ocr_result.average_confidence or 0.0) / 100, 3)
        llm_conf = insight_service.compute_llm_confidence(extraction)
        combined_conf = round(0.45 * ocr_conf + 0.55 * llm_conf, 3)

        confidence = ConfidenceBreakdown(
            ocr_confidence=ocr_conf,
            llm_confidence=llm_conf,
            combined_confidence=combined_conf,
        )

        record = StoredDocument(
            filename=filename,
            mime_type=mime_type,
            raw_ocr=ocr_result.model_dump(),
            structured_content=[page.model_dump() for page in structured_pages],
            extraction=extraction.model_dump(),
            insights=insights.model_dump(),
            confidence=confidence.model_dump(),
            created_at=datetime.utcnow(),
        )

        if mongo_manager.database is not None:
            result = await mongo_manager.database.documents.insert_one(record.model_dump())
            stored_id = str(result.inserted_id)
        else:
            stored_id = uuid4().hex
            self.memory_store[stored_id] = {
                "id": stored_id,
                **record.model_dump(),
            }

        return ProcessedDocumentResponse(
            id=stored_id,
            filename=filename,
            mime_type=mime_type,
            raw_ocr=ocr_result,
            structured_content=structured_pages,
            extraction=extraction,
            insights=insights,
            confidence=confidence,
            created_at=record.created_at,
        )

    async def get_document(self, document_id: str) -> dict[str, Any] | None:
        if mongo_manager.database is None:
            return self.memory_store.get(document_id)

        if not ObjectId.is_valid(document_id):
            return None
        doc = await mongo_manager.database.documents.find_one({"_id": ObjectId(document_id)})
        if not doc:
            return None
        doc["id"] = str(doc.pop("_id"))
        return doc

    async def apply_corrections(self, document_id: str, payload: dict[str, Any]) -> dict[str, Any] | None:
        if mongo_manager.database is None:
            existing = self.memory_store.get(document_id)
            if not existing:
                return None
            if payload.get("entities") is not None:
                existing.setdefault("extraction", {})["entities"] = payload["entities"]
            if payload.get("summary") is not None:
                existing.setdefault("extraction", {})["summary"] = payload["summary"]
            if payload.get("highlights") is not None:
                existing.setdefault("extraction", {})["highlights"] = payload["highlights"]
            if payload.get("anomalies") is not None:
                existing.setdefault("extraction", {})["anomalies"] = payload["anomalies"]
            return existing

        if not ObjectId.is_valid(document_id):
            return None

        update_fields = {}
        if payload.get("entities") is not None:
            update_fields["extraction.entities"] = payload["entities"]
        if payload.get("summary") is not None:
            update_fields["extraction.summary"] = payload["summary"]
        if payload.get("highlights") is not None:
            update_fields["extraction.highlights"] = payload["highlights"]
        if payload.get("anomalies") is not None:
            update_fields["extraction.anomalies"] = payload["anomalies"]

        if not update_fields:
            return await self.get_document(document_id)

        await mongo_manager.database.documents.update_one(
            {"_id": ObjectId(document_id)},
            {"$set": update_fields},
        )
        return await self.get_document(document_id)


pipeline_service = PipelineService()
