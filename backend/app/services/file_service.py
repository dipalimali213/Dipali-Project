from io import BytesIO
from pathlib import Path
import tempfile
import uuid

from fastapi import HTTPException, UploadFile, status
from PIL import Image

from app.core.config import get_settings

ALLOWED_MIME_TYPES = {
    "application/pdf",
    "image/jpeg",
    "image/png",
}


async def validate_and_read_upload(file: UploadFile) -> bytes:
    settings = get_settings()
    if file.content_type not in ALLOWED_MIME_TYPES:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="Only PDF, JPG, and PNG files are supported.",
        )

    content = await file.read()
    max_bytes = settings.max_upload_size_mb * 1024 * 1024
    if len(content) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds size limit of {settings.max_upload_size_mb} MB.",
        )

    return content


async def save_upload_temporarily(file: UploadFile) -> tuple[bytes, str]:
    content = await validate_and_read_upload(file)

    suffix = Path(file.filename or "upload.bin").suffix or ".bin"
    temp_dir = Path(tempfile.gettempdir()) / "idp_uploads"
    temp_dir.mkdir(parents=True, exist_ok=True)

    temp_path = temp_dir / f"{uuid.uuid4().hex}{suffix}"
    temp_path.write_bytes(content)
    return content, str(temp_path)


def load_image_bytes(image_bytes: bytes) -> Image.Image:
    return Image.open(BytesIO(image_bytes)).convert("RGB")
