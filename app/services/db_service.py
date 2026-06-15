from sqlalchemy.orm import Session
from sqlalchemy import desc, func
from typing import List, Optional
from datetime import datetime
import uuid
from app.models.question import Question, ProcessedDocument
from app.schemas.question import QuestionCreateSchema
import logging

logger = logging.getLogger(__name__)


class QuestionService:
    @staticmethod
    def create_question(db: Session, question_data: dict) -> Question:
        """Create a new question in the database"""
        db_question = Question(
            id=uuid.uuid4(),
            **question_data
        )
        db.add(db_question)
        db.commit()
        db.refresh(db_question)
        return db_question

    @staticmethod
    def bulk_create_questions(db: Session, questions_data: List[dict]) -> List[Question]:
        """Bulk insert questions for efficiency"""
        db_questions = [
            Question(id=uuid.uuid4(), **q_data)
            for q_data in questions_data
        ]
        db.bulk_save_objects(db_questions)
        db.commit()
        logger.info(f"Bulk inserted {len(db_questions)} questions")
        return db_questions

    @staticmethod
    def get_questions_by_pdf(db: Session, pdf_filename: str) -> List[Question]:
        """Get all questions extracted from a specific PDF"""
        return db.query(Question).filter(
            Question.pdf_filename == pdf_filename
        ).order_by(Question.page_number, Question.question_number).all()

    @staticmethod
    def get_questions_by_topic(
        db: Session,
        topic: str,
        limit: int = 50,
        offset: int = 0
    ) -> tuple[List[Question], int]:
        """Get questions by topic with pagination"""
        query = db.query(Question).filter(Question.topic == topic)
        total = query.count()
        questions = query.order_by(
            desc(Question.created_at)
        ).offset(offset).limit(limit).all()
        return questions, total

    @staticmethod
    def get_questions_by_chapter(
        db: Session,
        chapter: str,
        limit: int = 50,
        offset: int = 0
    ) -> tuple[List[Question], int]:
        """Get questions by chapter"""
        query = db.query(Question).filter(Question.chapter == chapter)
        total = query.count()
        questions = query.order_by(
            Question.question_number
        ).offset(offset).limit(limit).all()
        return questions, total

    @staticmethod
    def search_questions(
        db: Session,
        search_term: str,
        topic: Optional[str] = None,
        limit: int = 50
    ) -> List[Question]:
        """Full-text search questions by text"""
        query = db.query(Question).filter(
            Question.question_text.ilike(f"%{search_term}%")
        )
        
        if topic:
            query = query.filter(Question.topic == topic)
        
        return query.limit(limit).all()

    @staticmethod
    def get_question_statistics(db: Session) -> dict:
        """Get statistics about extracted questions"""
        return {
            "total_questions": db.query(func.count(Question.id)).scalar(),
            "total_pdfs": db.query(func.count(func.distinct(Question.pdf_filename))).scalar(),
            "questions_with_solutions": db.query(func.count(Question.id)).filter(
                Question.detailed_solution.isnot(None)
            ).scalar(),
            "by_topic": db.query(
                Question.topic, func.count(Question.id)
            ).group_by(Question.topic).all(),
        }

    @staticmethod
    def update_question(db: Session, question_id: str, update_data: dict) -> Question:
        """Update a question"""
        db_question = db.query(Question).filter(Question.id == question_id).first()
        if db_question:
            for key, value in update_data.items():
                setattr(db_question, key, value)
            db_question.updated_at = datetime.utcnow()
            db.commit()
            db.refresh(db_question)
        return db_question


class DocumentService:
    @staticmethod
    def create_document_record(
        db: Session,
        filename: str,
        total_pages: int
    ) -> ProcessedDocument:
        """Create a record for a PDF being processed"""
        doc = ProcessedDocument(
            id=uuid.uuid4(),
            filename=filename,
            total_pages=total_pages,
            processing_status="processing"
        )
        db.add(doc)
        db.commit()
        db.refresh(doc)
        return doc

    @staticmethod
    def update_document_status(
        db: Session,
        doc_id: str,
        status: str,
        total_questions: int = 0,
        error_message: str = None,
        processing_time: float = None
    ) -> ProcessedDocument:
        """Update document processing status"""
        doc = db.query(ProcessedDocument).filter(ProcessedDocument.id == doc_id).first()
        if doc:
            doc.processing_status = status
            doc.total_questions_extracted = total_questions
            doc.error_message = error_message
            doc.processing_time_seconds = processing_time
            if status == "completed":
                doc.completed_at = datetime.utcnow()
            db.commit()
            db.refresh(doc)
        return doc

    @staticmethod
    def get_document_by_filename(db: Session, filename: str) -> ProcessedDocument:
        """Get document record by filename"""
        return db.query(ProcessedDocument).filter(
            ProcessedDocument.filename == filename
        ).first()

    @staticmethod
    def get_all_documents(
        db: Session,
        limit: int = 50,
        offset: int = 0
    ) -> tuple[List[ProcessedDocument], int]:
        """Get all processed documents with pagination"""
        query = db.query(ProcessedDocument)
        total = query.count()
        documents = query.order_by(
            desc(ProcessedDocument.created_at)
        ).offset(offset).limit(limit).all()
        return documents, total
