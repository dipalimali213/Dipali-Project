from fastapi.testclient import TestClient

from app.main import create_application


client = TestClient(create_application())


def test_upload_document_success() -> None:
    files = {
        "file": ("sample.png", b"fake-image-bytes", "image/png"),
    }
    response = client.post("/api/v1/documents/upload", files=files)

    assert response.status_code == 200
    payload = response.json()
    assert payload["success"] is True
    assert payload["filename"] == "sample.png"
    assert payload["mime_type"] == "image/png"
    assert payload["size_bytes"] == len(b"fake-image-bytes")
    assert "temp_file_path" in payload
