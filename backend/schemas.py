"""
Pydantic models for request/response validation across all API endpoints.
Keeping these separate from routers.py keeps the route handlers thin.
"""

from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, Field


# --- Health ---

class HealthResponse(BaseModel):
    status: str
    timestamp: str


# --- Auth ---

class LoginRequest(BaseModel):
    username: str
    password: str


class LoginResponse(BaseModel):
    success: bool
    username: str
    message: str
    token: Optional[str] = None  # simple opaque token for the demo, not a real JWT session


# --- Documents ---

class ExtractedFields(BaseModel):
    Mine: Optional[str] = None
    Year: Optional[str] = None
    Production: Optional[str] = None
    Area: Optional[str] = None


class DocumentUploadResponse(BaseModel):
    id: int
    filename: str
    file_type: str
    category: str
    confidence: float
    source_page: Optional[str] = None
    extracted_fields: ExtractedFields


class DocumentOut(BaseModel):
    id: int
    filename: str
    file_type: str
    category: str
    confidence: float
    source_page: Optional[str] = None
    extracted_fields: ExtractedFields
    upload_time: datetime
    extracted_text: Optional[str] = None  # full text, used by the document detail modal

    class Config:
        from_attributes = True  # lets this be built directly from a SQLAlchemy Document row


class DocumentListResponse(BaseModel):
    documents: list[DocumentOut]
    total: int


# --- Query ---

class QueryRequest(BaseModel):
    question: str = Field(..., min_length=1)


class SourceRef(BaseModel):
    filename: str
    page: Optional[str] = None


class TrendPoint(BaseModel):
    year: int
    production: float


class QueryResponse(BaseModel):
    answer: str
    confidence: float
    sources: list[SourceRef] = []
    trend: Optional[list[TrendPoint]] = None
    insights: list[str] = []


# --- Analytics ---

class AnalyticsResponse(BaseModel):
    total_documents: int
    avg_extraction_confidence: float
    category_distribution: dict[str, int]
    file_type_distribution: dict[str, int]
    production_trend: list[TrendPoint]


# --- Reports ---

class ReportSections(BaseModel):
    summary: bool = True
    tables: bool = True
    insights: bool = True
    sources: bool = True


class ReportGenerateRequest(BaseModel):
    report_type: str = "Production Analysis Report"
    mine: Optional[str] = None
    period_from: Optional[int] = None
    period_to: Optional[int] = None
    format: Literal["pdf", "docx"] = "pdf"
    sections: ReportSections = ReportSections()


# --- Training status ---

class TrainingStatusResponse(BaseModel):
    trained: bool
    trained_at: Optional[str] = None
    train_samples: Optional[int] = None
    test_samples: Optional[int] = None
    classes: Optional[list[str]] = None
    test_accuracy: Optional[float] = None
    per_class_f1: Optional[dict[str, float]] = None
