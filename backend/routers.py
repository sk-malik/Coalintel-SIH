"""
All API routes for CoalIntel AI, mounted onto the FastAPI app in backend/main.py.
"""

import json
import os
import uuid
from datetime import datetime, timezone
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import Response
from sqlalchemy.orm import Session

from backend.database import Document, User, get_db, hash_password
from backend.extraction import extract_document, SUPPORTED_EXTENSIONS
from backend.schemas import (
    HealthResponse, LoginRequest, LoginResponse,
    DocumentUploadResponse, DocumentOut, DocumentListResponse, ExtractedFields,
    QueryRequest, QueryResponse,
    AnalyticsResponse,
    ReportGenerateRequest,
    TrainingStatusResponse,
)
from ml.classify import classify_text, ModelNotTrainedError
from ml.query_engine import answer_query
from ml.preprocessing import TRAINING_INFO_PATH
from analytics.analytics import (
    dashboard_summary, production_trend,
)
from reports.report_generator import generate_pdf_report, generate_docx_report

router = APIRouter(prefix="/api")

PROJECT_ROOT = Path(__file__).resolve().parent.parent
UPLOAD_DIR = PROJECT_ROOT / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)


# --- helpers ---

def _document_to_dict(doc: Document) -> dict:
    """Flatten a SQLAlchemy Document row into the plain dict shape that
    ml/query_engine.py and analytics/analytics.py both expect."""
    return {
        "id": doc.id,
        "filename": doc.filename,
        "file_type": doc.file_type,
        "category": doc.category,
        "confidence": doc.confidence,
        "text": doc.extracted_text or "",
        "source_page": doc.source_page,
        "extracted_fields": doc.extracted_fields or {},
    }


def _report_insights(trend: list) -> list:
    if len(trend) < 2:
        return []
    first, last = trend[0], trend[1] if len(trend) == 2 else trend[-1]
    change_pct = ((trend[-1]["production"] - trend[0]["production"]) / trend[0]["production"] * 100
                  if trend[0]["production"] else 0)
    direction = "increased" if change_pct >= 0 else "decreased"
    peak = max(trend, key=lambda p: p["production"])
    return [
        f"Production {direction} by {abs(change_pct):.1f} percent from "
        f"{trend[0]['year']} to {trend[-1]['year']}.",
        f"Peak recorded production was in {peak['year']}.",
    ]


# --- health ---

@router.get("/health", response_model=HealthResponse)
def health():
    return HealthResponse(status="ok", timestamp=datetime.now(timezone.utc).isoformat())


# --- auth ---

@router.post("/auth/login", response_model=LoginResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == payload.username).first()
    if not user or user.password_hash != hash_password(payload.password):
        raise HTTPException(status_code=401, detail="Invalid username or password")

    return LoginResponse(
        success=True,
        username=user.username,
        message="Login successful",
        token=uuid.uuid4().hex,  # opaque demo token; not validated on subsequent requests
    )


# --- documents ---

@router.post("/documents/upload", response_model=DocumentUploadResponse)
async def upload_document(file: UploadFile = File(...), db: Session = Depends(get_db)):
    ext = file.filename.rsplit(".", 1)[-1].lower() if "." in file.filename else ""
    if ext not in SUPPORTED_EXTENSIONS:
        raise HTTPException(
            status_code=422,
            detail=f"Unsupported file type '.{ext}'. Supported: {', '.join(sorted(SUPPORTED_EXTENSIONS))}",
        )

    # Save with a unique name on disk to avoid collisions, but keep the
    # original filename for display/citations.
    stored_name = f"{uuid.uuid4().hex}_{file.filename}"
    dest_path = UPLOAD_DIR / stored_name
    contents = await file.read()
    dest_path.write_bytes(contents)

    try:
        extracted = extract_document(str(dest_path), file.filename)
    except Exception as e:
        raise HTTPException(status_code=422, detail=f"Failed to extract document: {e}")

    try:
        classification = classify_text(extracted["text"])
    except ModelNotTrainedError as e:
        raise HTTPException(status_code=503, detail=str(e))

    doc = Document(
        filename=file.filename,
        file_type=ext,
        category=classification["category"],
        confidence=classification["confidence"],
        extracted_text=extracted["text"],
        extracted_fields=extracted["fields"],
        source_page=extracted["source_page"],
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)

    return DocumentUploadResponse(
        id=doc.id,
        filename=doc.filename,
        file_type=doc.file_type,
        category=doc.category,
        confidence=doc.confidence,
        source_page=doc.source_page,
        extracted_fields=ExtractedFields(**doc.extracted_fields),
    )


@router.get("/documents", response_model=DocumentListResponse)
def list_documents(db: Session = Depends(get_db)):
    docs = db.query(Document).order_by(Document.upload_time.desc()).all()
    out = [
        DocumentOut(
            id=d.id, filename=d.filename, file_type=d.file_type, category=d.category,
            confidence=d.confidence, source_page=d.source_page,
            extracted_fields=ExtractedFields(**(d.extracted_fields or {})),
            upload_time=d.upload_time,
            extracted_text=d.extracted_text,
        )
        for d in docs
    ]
    return DocumentListResponse(documents=out, total=len(out))


# --- query ---

@router.post("/query", response_model=QueryResponse)
def query_documents(payload: QueryRequest, db: Session = Depends(get_db)):
    docs = [_document_to_dict(d) for d in db.query(Document).all()]
    result = answer_query(payload.question, docs)
    return QueryResponse(**result)


# --- analytics ---

@router.get("/analytics", response_model=AnalyticsResponse)
def analytics(db: Session = Depends(get_db)):
    docs = [_document_to_dict(d) for d in db.query(Document).all()]
    summary = dashboard_summary(docs)
    return AnalyticsResponse(
        total_documents=summary["total_documents"],
        avg_extraction_confidence=summary["avg_extraction_confidence"],
        category_distribution=summary["category_distribution"],
        file_type_distribution=summary["file_type_distribution"],
        production_trend=summary["production_trend"],
    )


# --- reports ---

@router.post("/reports/generate")
def generate_report(payload: ReportGenerateRequest, db: Session = Depends(get_db)):
    docs = [_document_to_dict(d) for d in db.query(Document).all()]

    if payload.mine:
        docs = [d for d in docs if d["extracted_fields"].get("Mine") == payload.mine]

    if payload.period_from or payload.period_to:
        def in_range(d):
            year = d["extracted_fields"].get("Year")
            if not year:
                return False
            year = int(year)
            lo = payload.period_from or year
            hi = payload.period_to or year
            return lo <= year <= hi
        docs = [d for d in docs if in_range(d)]

    trend = production_trend(docs)
    insights = _report_insights(trend)
    sources = [{"filename": d["filename"], "page": d["source_page"]} for d in docs][:10]

    scope = payload.mine or "all mines"
    period_text = (f" covering {payload.period_from}-{payload.period_to}"
                   if payload.period_from or payload.period_to else "")
    summary = f"This {payload.report_type.lower()} summarizes data for {scope}{period_text}, based on {len(docs)} document(s)."

    report_data = {
        "report_type": payload.report_type,
        "mine": payload.mine,
        "period": {"from": payload.period_from, "to": payload.period_to}
                  if (payload.period_from or payload.period_to) else None,
        "summary": summary,
        "trend": trend,
        "insights": insights,
        "sources": sources,
    }

    sections = payload.sections.model_dump()
    safe_scope = (payload.mine or "all_mines").replace(" ", "_")

    if payload.format == "pdf":
        content = generate_pdf_report(report_data, sections)
        media_type = "application/pdf"
        filename = f"{safe_scope}_report.pdf"
    else:
        content = generate_docx_report(report_data, sections)
        media_type = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        filename = f"{safe_scope}_report.docx"

    return Response(
        content=content,
        media_type=media_type,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


# --- training status ---

@router.get("/training/status", response_model=TrainingStatusResponse)
def training_status():
    if not TRAINING_INFO_PATH.exists():
        return TrainingStatusResponse(trained=False)

    info = json.loads(TRAINING_INFO_PATH.read_text())
    return TrainingStatusResponse(
        trained=True,
        trained_at=info.get("trained_at"),
        train_samples=info.get("train_samples"),
        test_samples=info.get("test_samples"),
        classes=info.get("classes"),
        test_accuracy=info.get("test_accuracy"),
        per_class_f1=info.get("per_class_f1"),
    )
