import json
import os
import uuid
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, HTTPException, UploadFile, status
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import CurrentUser
from app.models.application import Document, LoanApplication
from app.services.ai.document_extractor import extract_document

router = APIRouter()

UPLOAD_DIR = Path("uploads")
ALLOWED_MIME_TYPES = {
    "application/pdf",
    "image/jpeg",
    "image/png",
    "image/webp",
}
MAX_FILE_SIZE_MB = 10


class DocumentResponse(BaseModel):
    id: uuid.UUID
    application_id: uuid.UUID
    document_type: str
    filename: str
    status: str
    extracted_fields: Optional[dict]
    confidence_score: Optional[float]
    discrepancies: Optional[list]
    created_at: str

    model_config = {"from_attributes": False}


def _doc_to_response(doc: Document) -> DocumentResponse:
    extracted = None
    discrepancies = None
    try:
        if doc.extracted_fields:
            extracted = json.loads(doc.extracted_fields)
        if doc.discrepancies:
            discrepancies = json.loads(doc.discrepancies)
    except (json.JSONDecodeError, TypeError):
        pass

    return DocumentResponse(
        id=doc.id,
        application_id=doc.application_id,
        document_type=doc.document_type,
        filename=doc.filename,
        status=doc.status,
        extracted_fields=extracted,
        confidence_score=doc.confidence_score,
        discrepancies=discrepancies or [],
        created_at=doc.created_at.isoformat() if doc.created_at else "",
    )


async def _run_extraction(doc_id: uuid.UUID, file_bytes: bytes, mime_type: str, doc_type: str):
    """Background task: run extraction and update the document record."""
    from app.core.database import AsyncSessionLocal

    async with AsyncSessionLocal() as session:
        result = await session.execute(select(Document).where(Document.id == doc_id))
        doc = result.scalar_one_or_none()
        if not doc:
            return

        extraction = await extract_document(
            file_bytes=file_bytes,
            document_type=doc_type,
            mime_type=mime_type,
        )

        doc.status = "failed" if extraction.error else "extracted"
        doc.extracted_fields = json.dumps(extraction.extracted_fields)
        doc.confidence_score = extraction.confidence_score
        doc.discrepancies = json.dumps(extraction.discrepancies)
        await session.commit()


@router.post(
    "/upload",
    response_model=DocumentResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Upload a lending document for AI extraction",
)
async def upload_document(
    background_tasks: BackgroundTasks,
    current_user: CurrentUser,
    file: UploadFile = File(...),
    application_id: uuid.UUID = Form(...),
    document_type: str = Form(...),
    db: AsyncSession = Depends(get_db),
) -> DocumentResponse:
    # Validate document type
    allowed_types = {"pay_stub", "tax_return", "bank_statement", "id_document", "other"}
    if document_type not in allowed_types:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"document_type must be one of {allowed_types}",
        )

    # Validate MIME type
    if file.content_type not in ALLOWED_MIME_TYPES:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail=f"File type '{file.content_type}' is not supported. Allowed: PDF, JPEG, PNG, WebP.",
        )

    # Verify the application belongs to this user (or user is officer/admin)
    app_result = await db.execute(
        select(LoanApplication).where(LoanApplication.id == application_id)
    )
    app = app_result.scalar_one_or_none()
    if not app:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Application not found.")

    role = current_user.get("role", "applicant")
    if role not in ("officer", "admin") and str(app.applicant_id) != current_user["sub"]:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied.")

    # Read file bytes and enforce size limit
    file_bytes = await file.read()
    if len(file_bytes) > MAX_FILE_SIZE_MB * 1024 * 1024:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds {MAX_FILE_SIZE_MB}MB limit.",
        )

    # Save to disk
    UPLOAD_DIR.mkdir(exist_ok=True)
    safe_name = f"{uuid.uuid4()}_{file.filename}"
    file_path = UPLOAD_DIR / safe_name
    file_path.write_bytes(file_bytes)

    # Create document record
    doc = Document(
        application_id=application_id,
        document_type=document_type,
        filename=file.filename or "document",
        file_path=str(file_path),
        status="processing",
    )
    db.add(doc)
    await db.flush()
    await db.refresh(doc)

    # Schedule background extraction
    background_tasks.add_task(
        _run_extraction,
        doc_id=doc.id,
        file_bytes=file_bytes,
        mime_type=file.content_type,
        doc_type=document_type,
    )

    return _doc_to_response(doc)


@router.get(
    "/{document_id}",
    response_model=DocumentResponse,
    summary="Get document extraction result",
)
async def get_document(
    document_id: uuid.UUID,
    current_user: CurrentUser,
    db: AsyncSession = Depends(get_db),
) -> DocumentResponse:
    result = await db.execute(select(Document).where(Document.id == document_id))
    doc = result.scalar_one_or_none()

    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")

    # Fetch associated application to verify ownership
    app_result = await db.execute(
        select(LoanApplication).where(LoanApplication.id == doc.application_id)
    )
    app = app_result.scalar_one_or_none()

    role = current_user.get("role", "applicant")
    if app and role not in ("officer", "admin") and str(app.applicant_id) != current_user["sub"]:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied.")

    return _doc_to_response(doc)
