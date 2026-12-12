from io import BytesIO

import fitz
import pytest
from fastapi.testclient import TestClient

from app.documents import MAX_FILE_SIZE
from app.main import app


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client


def make_pdf(text: str = "FormBridge test application") -> bytes:
    pdf = fitz.open()
    page = pdf.new_page()
    if text:
        page.insert_text((72, 72), text)
    output = pdf.tobytes()
    pdf.close()
    return output


def test_upload_extracts_text_and_text_endpoint_retrieves_it(client):
    response = client.post(
        "/api/documents/upload",
        files={"file": ("application.pdf", make_pdf(), "application/pdf")},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert body["data"]["document_type"] == "application"
    assert "FormBridge test application" in body["data"]["text"]
    assert body["data"]["page_count"] == 1

    document_id = body["data"]["document_id"]
    text_response = client.get(
        "/api/documents/application/{}/text".format(document_id)
    )
    assert text_response.status_code == 200
    assert text_response.json()["data"]["text"] == body["data"]["text"]


def test_instructions_upload_uses_its_own_document_type(client):
    response = client.post(
        "/api/documents/instructions",
        files={"file": ("instructions.pdf", make_pdf(), "application/pdf")},
    )

    assert response.status_code == 200
    assert response.json()["data"]["document_type"] == "instructions"


def test_rejects_non_pdf_filename(client):
    response = client.post(
        "/api/documents/upload",
        files={"file": ("application.txt", b"not a PDF", "text/plain")},
    )

    assert response.status_code == 415
    assert response.json()["error"]["code"] == "invalid_file_type"


def test_upload_requires_a_file(client):
    response = client.post("/api/documents/upload")

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "invalid_request"


def test_rejects_unreadable_pdf(client):
    response = client.post(
        "/api/documents/upload",
        files={"file": ("broken.pdf", b"not a PDF", "application/pdf")},
    )

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "unreadable_pdf"


def test_rejects_pdf_without_extractable_text(client):
    response = client.post(
        "/api/documents/upload",
        files={"file": ("blank.pdf", make_pdf(""), "application/pdf")},
    )

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "empty_pdf"


def test_rejects_files_over_10_mb(client):
    response = client.post(
        "/api/documents/upload",
        files={
            "file": (
                "oversized.pdf",
                b"x" * (MAX_FILE_SIZE + 1),
                "application/pdf",
            )
        },
    )

    assert response.status_code == 413
    assert response.json()["error"]["code"] == "file_too_large"
