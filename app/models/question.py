from sqlalchemy import Column, String, Text, Boolean, JSON, DateTime, Integer, Float, Index
from sqlalchemy.dialects.postgresql import UUID, ARRAY
from pgvector.sqlalchemy import Vector
from datetime import datetime
import uuid
from app.core.database import Base


class Question(Base):
    __tablename__ = "questions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Question metadata
    question_number = Column(Integer, nullable=False)
    question_text = Column(Text, nullable=False)
    
    # Question type
    is_mcq = Column(Boolean, default=True, nullable=False)
    
    # Options (for MCQ)
    options = Column(JSON, nullable=True)  # {"A": "...", "B": "...", "C": "...", "D": "..."}
    
    # Answers
    correct_option = Column(String(1), nullable=True)  # A, B, C, or D
    detailed_solution = Column(Text, nullable=True)
    
    # Source document
    pdf_filename = Column(String(255), nullable=False)
    page_number = Column(Integer, nullable=False)
    
    # Content categorization
    topic = Column(String(255), nullable=True)
    chapter = Column(String(255), nullable=True)
    difficulty = Column(String(50), nullable=True)  # easy, medium, hard
    
    # Vector embedding for semantic search
    embedding = Column(Vector(768), nullable=True)
    
    # Metadata
    raw_text = Column(Text, nullable=True)  # For debugging
    confidence_score = Column(Float, nullable=True)
    processing_status = Column(String(50), default="extracted", nullable=False)  # extracted, reviewed, rejected
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    
    # Indexes for fast queries
    __table_args__ = (
        Index("ix_questions_pdf_page", "pdf_filename", "page_number"),
        Index("ix_questions_topic", "topic"),
        Index("ix_questions_chapter", "chapter"),
        Index("ix_questions_status", "processing_status"),
    )


class ProcessedDocument(Base):
    __tablename__ = "processed_documents"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    filename = Column(String(255), nullable=False, unique=True)
    total_pages = Column(Integer, nullable=False)
    total_questions_extracted = Column(Integer, default=0, nullable=False)
    
    processing_status = Column(String(50), default="pending", nullable=False)  # pending, processing, completed, failed
    
    error_message = Column(Text, nullable=True)
    
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    completed_at = Column(DateTime, nullable=True)
    processing_time_seconds = Column(Float, nullable=True)
