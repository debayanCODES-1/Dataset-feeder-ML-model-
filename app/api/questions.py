from fastapi import APIRouter, Depends, UploadFile, File, BackgroundTasks, HTTPException
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.schemas.question import (
    PDFProcessingRequest,
    PDFProcessingResponse,
    QuestionResponseSchema,
    DocumentStatusSchema,
    SearchQuestionsRequest,
)
from app.services.db_service import QuestionService, DocumentService
from app.services.pdf_processor import process_pdf_with_answers
import logging
import asyncio
import time
from pathlib import Path
import shutil

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1", tags=["questions"])

# Directory to store uploaded PDFs
PDF_UPLOAD_DIR = Path("uploads/pdfs")
PDF_UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


@router.post("/process-pdf", response_model=PDFProcessingResponse)
async def process_pdf(
    request: PDFProcessingRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    """
    Process a PDF and extract questions.
    This endpoint:
    1. Creates a document record
    2. Starts async processing in background
    3. Returns immediately with document ID
    
    The actual processing happens asynchronously.
    Check the /documents/{doc_id} endpoint to monitor progress.
    """
    
    # Create document record
    pdf_path = Path(request.pdf_filename)
    if not pdf_path.exists():
        raise HTTPException(status_code=404, detail="PDF file not found")
    
    doc = DocumentService.create_document_record(
        db=db,
        filename=pdf_path.name,
        total_pages=0  # Will be updated after processing
    )
    
    # Start background processing
    background_tasks.add_task(
        _process_pdf_background,
        doc_id=str(doc.id),
        pdf_path=str(pdf_path),
        extract_answers=request.extract_answers,
    )
    
    return PDFProcessingResponse(
        document_id=str(doc.id),
        filename=doc.filename,
        total_pages=doc.total_pages,
        total_questions_extracted=doc.total_questions_extracted,
        processing_status="pending",
        processing_time_seconds=None,
    )


@router.upload("/upload-pdf", response_model=PDFProcessingResponse)
async def upload_and_process_pdf(
    file: UploadFile = File(...),
    background_tasks: BackgroundTasks = None,
    db: Session = Depends(get_db),
):
    """
    Upload and process a PDF file.
    The file is saved and then processed in the background.
    """
    
    # Validate file
    if not file.filename.lower().endswith('.pdf'):
        raise HTTPException(status_code=400, detail="File must be a PDF")
    
    # Save uploaded file
    pdf_path = PDF_UPLOAD_DIR / file.filename
    with open(pdf_path, 'wb') as f:
        content = await file.read()
        f.write(content)
    
    # Create document record
    doc = DocumentService.create_document_record(
        db=db,
        filename=file.filename,
        total_pages=0,
    )
    
    # Start background processing
    if background_tasks:
        background_tasks.add_task(
            _process_pdf_background,
            doc_id=str(doc.id),
            pdf_path=str(pdf_path),
            extract_answers=True,
        )
    
    return PDFProcessingResponse(
        document_id=str(doc.id),
        filename=doc.filename,
        total_pages=doc.total_pages,
        total_questions_extracted=doc.total_questions_extracted,
        processing_status="processing",
        processing_time_seconds=None,
    )


@router.get("/documents/{doc_id}", response_model=DocumentStatusSchema)
async def get_document_status(
    doc_id: str,
    db: Session = Depends(get_db),
):
    """Get the processing status of a document"""
    from sqlalchemy import select
    from app.models.question import ProcessedDocument
    
    doc = db.query(ProcessedDocument).filter(
        ProcessedDocument.id == doc_id
    ).first()
    
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    
    return DocumentStatusSchema.from_orm(doc)


@router.get("/documents", response_model=dict)
async def list_documents(
    limit: int = 50,
    offset: int = 0,
    db: Session = Depends(get_db),
):
    """List all processed documents"""
    documents, total = DocumentService.get_all_documents(db, limit, offset)
    return {
        "total": total,
        "limit": limit,
        "offset": offset,
        "documents": [DocumentStatusSchema.from_orm(d) for d in documents],
    }


@router.get("/questions/by-pdf", response_model=list[QuestionResponseSchema])
async def get_questions_by_pdf(
    pdf_filename: str,
    db: Session = Depends(get_db),
):
    """Get all questions from a specific PDF"""
    questions = QuestionService.get_questions_by_pdf(db, pdf_filename)
    return [QuestionResponseSchema.from_orm(q) for q in questions]


@router.get("/questions/by-topic", response_model=dict)
async def get_questions_by_topic(
    topic: str,
    limit: int = 50,
    offset: int = 0,
    db: Session = Depends(get_db),
):
    """Get questions by topic"""
    questions, total = QuestionService.get_questions_by_topic(db, topic, limit, offset)
    return {
        "total": total,
        "limit": limit,
        "offset": offset,
        "topic": topic,
        "questions": [QuestionResponseSchema.from_orm(q) for q in questions],
    }


@router.post("/questions/search", response_model=dict)
async def search_questions(
    request: SearchQuestionsRequest,
    db: Session = Depends(get_db),
):
    """Search questions by text"""
    questions = QuestionService.search_questions(
        db=db,
        search_term=request.query,
        topic=request.topic,
        limit=request.limit,
    )
    return {
        "query": request.query,
        "total": len(questions),
        "questions": [QuestionResponseSchema.from_orm(q) for q in questions],
    }


@router.get("/statistics", response_model=dict)
async def get_statistics(db: Session = Depends(get_db)):
    """Get overall statistics about extracted questions"""
    stats = QuestionService.get_question_statistics(db)
    return stats


# Background task for PDF processing
async def _process_pdf_background(doc_id: str, pdf_path: str, extract_answers: bool):
    """
    Background task to process PDF.
    This runs independently and updates the database.
    """
    start_time = time.time()
    db = next(get_db())
    
    try:
        logger.info(f"Starting PDF processing: {pdf_path}")
        
        # Extract questions from PDF
        questions_data, answers_data = await process_pdf_with_answers(
            pdf_path=pdf_path,
            answers_pdf_path=None if not extract_answers else pdf_path,
        )
        
        # Prepare data for insertion
        questions_to_insert = []
        for q in questions_data:
            # Convert options list to dict if needed
            if q.get('options') and isinstance(q['options'][0], dict):
                q['options'] = {
                    opt['key']: opt['text']
                    for opt in q['options']
                }
            questions_to_insert.append(q)
        
        # Bulk insert into database
        if questions_to_insert:
            QuestionService.bulk_create_questions(db, questions_to_insert)
        
        # Update document record
        processing_time = time.time() - start_time
        DocumentService.update_document_status(
            db=db,
            doc_id=doc_id,
            status="completed",
            total_questions=len(questions_to_insert),
            processing_time=processing_time,
        )
        
        logger.info(
            f"PDF processing complete: {len(questions_to_insert)} questions in {processing_time:.2f}s"
        )
        
    except Exception as e:
        logger.error(f"Error processing PDF: {str(e)}", exc_info=True)
        DocumentService.update_document_status(
            db=db,
            doc_id=doc_id,
            status="failed",
            error_message=str(e),
        )
    finally:
        db.close()
