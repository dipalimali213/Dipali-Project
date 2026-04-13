from fastapi import APIRouter, File, HTTPException, UploadFile, status

from app.models.schemas import CorrectionRequest, UploadResponse
from app.services.file_service import save_upload_temporarily, validate_and_read_upload
from app.services.pipeline_service import pipeline_service

router = APIRouter()


@router.get("/health")
async def health_check() -> dict[str, str]:
    return {"status": "ok"}


@router.post("/documents/upload", response_model=UploadResponse)
async def upload_document(file: UploadFile = File(...)):
    content, temp_path = await save_upload_temporarily(file)
    return UploadResponse(
        success=True,
        filename=file.filename or "uploaded_document",
        mime_type=file.content_type or "application/octet-stream",
        size_bytes=len(content),
        temp_file_path=temp_path,
        message="File uploaded and saved temporarily.",
    )


@router.post("/documents/process")
async def process_document(file: UploadFile = File(...)):
    content = await validate_and_read_upload(file)
    result = await pipeline_service.process_document(
        filename=file.filename or "uploaded_document",
        mime_type=file.content_type or "application/octet-stream",
        file_bytes=content,
    )
    return result.model_dump()


@router.get("/documents/{document_id}")
async def get_document(document_id: str):
    result = await pipeline_service.get_document(document_id)
    if result is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")
    return result


@router.put("/documents/{document_id}/corrections")
async def update_document_corrections(document_id: str, request: CorrectionRequest):
    result = await pipeline_service.apply_corrections(document_id, request.model_dump())
    if result is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")
    return result
