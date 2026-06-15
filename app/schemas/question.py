from pydantic import BaseModel, Field
from typing import Optional, Dict, List
from datetime import datetime


class OptionModel(BaseModel):
    A: str
    B: str
    C: str
    D: str


class QuestionSchema(BaseModel):
    question_number: int
    question_text: str
    is_mcq: bool = True
    options: Optional[Dict[str, str]] = None
    correct_option: Optional[str] = None
    detailed_solution: Optional[str] = None
    topic: Optional[str] = None
    chapter: Optional[str] = None
    difficulty: Optional[str] = None
    confidence_score: Optional[float] = None

    class Config:
        from_attributes = True


class QuestionCreateSchema(QuestionSchema):
    pdf_filename: str
    page_number: int
    raw_text: Optional[str] = None


class QuestionResponseSchema(QuestionSchema):
    id: str
    pdf_filename: str
    page_number: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class PDFProcessingRequest(BaseModel):
    pdf_filename: str = Field(..., description="Path to the PDF file or filename")
    extract_answers: bool = Field(default=True, description="Whether to extract answers from the PDF")


class PDFProcessingResponse(BaseModel):
    document_id: str
    filename: str
    total_pages: int
    total_questions_extracted: int
    processing_status: str
    processing_time_seconds: Optional[float]


class DocumentStatusSchema(BaseModel):
    id: str
    filename: str
    total_pages: int
    total_questions_extracted: int
    processing_status: str
    created_at: datetime
    completed_at: Optional[datetime]

    class Config:
        from_attributes = True


class SearchQuestionsRequest(BaseModel):
    query: str = Field(..., description="Search query")
    topic: Optional[str] = None
    chapter: Optional[str] = None
    limit: int = Field(default=10, le=100)
    offset: int = Field(default=0, ge=0)
