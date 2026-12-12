from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Dict, Optional
import uuid

import fitz
from fastapi import UploadFile


MAX_FILE_SIZE = 10 * 1024 * 1024
CHUNK_SIZE = 64 * 1024
ALLOWED_CONTENT_TYPES = {"application/pdf", "application/octet-stream"}


class DocumentError(Exception):
    def __init__(self, status_code: int, code: str, message: str):
        self.status_code = status_code
        self.code = code
        self.message = message
        super().__init__(message)


@dataclass(frozen=True)
class Document:
    document_id: str
    document_type: str
    filename: str
    text: str
    page_count: int

    def as_response(self) -> dict:
        return {
            "document_id": self.document_id,
            "document_type": self.document_type,
            "filename": self.filename,
            "text": self.text,
            "page_count": self.page_count,
            "character_count": len(self.text),
        }


def safe_original_filename(filename: Optional[str]) -> str:
    normalized = (filename or "").replace("\\", "/").rsplit("/", 1)[-1].strip()
    return normalized or "document.pdf"


def extract_pdf_text(path: Path) -> tuple[str, int]:
    try:
        with fitz.open(path) as pdf:
            if not pdf.is_pdf or pdf.needs_pass:
                raise DocumentError(
                    422,
                    "unreadable_pdf",
                    "The PDF is invalid or password-protected and cannot be read.",
                )
            page_count = pdf.page_count
            text = "\n".join(page.get_text("text") for page in pdf)
    except DocumentError:
        raise
    except (fitz.FileDataError, fitz.EmptyFileError, RuntimeError, ValueError) as exc:
        raise DocumentError(
            422, "unreadable_pdf", "The uploaded file is not a readable PDF."
        ) from exc

    if page_count == 0 or not text.strip():
        raise DocumentError(
            422,
            "empty_pdf",
            "The PDF contains no extractable text.",
        )
    return text, page_count


class DocumentStore:
    def __init__(self) -> None:
        self._temporary_directory = TemporaryDirectory(prefix="formbridge-")
        self._directory = Path(self._temporary_directory.name)
        self._documents: Dict[str, Document] = {}

    async def save_upload(self, upload: UploadFile, document_type: str) -> Document:
        filename = safe_original_filename(upload.filename)
        if not filename.lower().endswith(".pdf") or (
            upload.content_type
            and upload.content_type.lower() not in ALLOWED_CONTENT_TYPES
        ):
            raise DocumentError(
                415,
                "invalid_file_type",
                "Upload a PDF file with a .pdf filename.",
            )

        document_id = str(uuid.uuid4())
        path = self._directory / (document_id + ".pdf")
        size = 0
        try:
            with path.open("wb") as saved_file:
                while True:
                    chunk = await upload.read(CHUNK_SIZE)
                    if not chunk:
                        break
                    size += len(chunk)
                    if size > MAX_FILE_SIZE:
                        raise DocumentError(
                            413,
                            "file_too_large",
                            "The PDF must be 10 MB or smaller.",
                        )
                    saved_file.write(chunk)

            if size == 0:
                raise DocumentError(
                    422, "empty_pdf", "The uploaded PDF file is empty."
                )

            text, page_count = extract_pdf_text(path)
            document = Document(
                document_id=document_id,
                document_type=document_type,
                filename=filename,
                text=text,
                page_count=page_count,
            )
            self._documents[document_id] = document
            return document
        except Exception:
            path.unlink(missing_ok=True)
            raise

    def get(self, document_id: str, document_type: str) -> Document:
        document = self._documents.get(document_id)
        if document is None or document.document_type != document_type:
            raise DocumentError(404, "document_not_found", "Document not found.")
        return document

    def close(self) -> None:
        self._temporary_directory.cleanup()
