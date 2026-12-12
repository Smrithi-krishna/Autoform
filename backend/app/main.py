from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError

from app.documents import DocumentError, DocumentStore


@asynccontextmanager
async def lifespan(application: FastAPI):
    application.state.document_store = DocumentStore()
    try:
        yield
    finally:
        application.state.document_store.close()


app = FastAPI(title="FormBridge Document API", version="1.0.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:5174",
        "http://127.0.0.1:5174",
    ],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)


@app.exception_handler(DocumentError)
async def document_error_handler(
    request: Request, error: DocumentError
) -> JSONResponse:
    return JSONResponse(
        status_code=error.status_code,
        content={
            "success": False,
            "error": {"code": error.code, "message": error.message},
        },
    )


@app.exception_handler(RequestValidationError)
async def request_validation_error_handler(
    request: Request, error: RequestValidationError
) -> JSONResponse:
    return JSONResponse(
        status_code=422,
        content={
            "success": False,
            "error": {
                "code": "invalid_request",
                "message": "A PDF file is required.",
            },
        },
    )


@app.get("/health")
async def health() -> dict:
    return {"success": True, "status": "ok"}


async def upload_document(
    upload: UploadFile, document_type: str, request: Request
) -> dict:
    document = await request.app.state.document_store.save_upload(
        upload, document_type
    )
    return {"success": True, "data": document.as_response()}


@app.post("/api/documents/upload")
async def upload_application_pdf(request: Request, file: UploadFile) -> dict:
    return await upload_document(file, "application", request)


@app.post("/api/documents/instructions")
async def upload_instructions_pdf(request: Request, file: UploadFile) -> dict:
    return await upload_document(file, "instructions", request)


@app.get("/api/documents/application/{document_id}/text")
async def get_application_text(document_id: str, request: Request) -> dict:
    document = request.app.state.document_store.get(document_id, "application")
    return {"success": True, "data": document.as_response()}


@app.get("/api/documents/instructions/{document_id}/text")
async def get_instructions_text(document_id: str, request: Request) -> dict:
    document = request.app.state.document_store.get(document_id, "instructions")
    return {"success": True, "data": document.as_response()}
