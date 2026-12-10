"""
Database layer for CoalIntel AI.

Uses SQLite (zero external setup, fine for a hackathon demo) via SQLAlchemy ORM.
Defines the Document table (every uploaded/processed file) and a minimal User
table for the login screen.
"""

import hashlib
import os
from datetime import datetime

from sqlalchemy import (
    create_engine, Column, Integer, String, Float, Text, DateTime, JSON, Boolean
)
from sqlalchemy.orm import declarative_base, sessionmaker

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "coalintel.db")
DATABASE_URL = f"sqlite:///{DB_PATH}"

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


class Document(Base):
    """One row per uploaded document, with extracted text/fields and the
    classifier's predicted category and confidence."""
    __tablename__ = "documents"

    id = Column(Integer, primary_key=True, index=True)
    filename = Column(String, nullable=False)
    file_type = Column(String, nullable=False)          # pdf / image / xlsx / csv / txt
    category = Column(String, nullable=False, index=True)
    confidence = Column(Float, nullable=False)

    extracted_text = Column(Text, default="")            # full extracted text (used for query search)
    extracted_fields = Column(JSON, default=dict)         # e.g. {"Mine": "...", "Year": "...", ...}
    source_page = Column(String, nullable=True)           # e.g. "Page 12" for citation in query answers

    upload_time = Column(DateTime, default=datetime.utcnow)


class User(Base):
    """Minimal user table for the login screen. Passwords are stored as
    SHA-256 hashes -- adequate for a hackathon demo, NOT production-grade auth."""
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, nullable=False)
    password_hash = Column(String, nullable=False)
    is_admin = Column(Boolean, default=True)


def hash_password(raw: str) -> str:
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def init_db():
    """Create tables and seed a default admin user (admin / admin123) if none exists."""
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()
    try:
        if db.query(User).count() == 0:
            db.add(User(
                username="admin",
                password_hash=hash_password("admin123"),
                is_admin=True,
            ))
            db.commit()
    finally:
        db.close()


def get_db():
    """FastAPI dependency: yields a DB session and ensures it's closed after the request."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
