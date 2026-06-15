import instructor
import google.generativeai as genai
from pydantic import BaseModel, Field
from typing import List, Optional
from app.core.config import get_settings

settings = get_settings()

# Configure Gemini API
genai.configure(api_key=settings.gemini_api_key)

# Create instructor-enabled Gemini client
client = instructor.from_gemini(
    client=genai.GenerativeModel(settings.gemini_model),
    mode=instructor.Mode.GEMINI_JSON,
)


class Option(BaseModel):
    key: str = Field(description="Option key (A, B, C, D)")
    text: str = Field(description="Option text")


class ExtractedQuestion(BaseModel):
    question_number: int = Field(description="The question number")
    question_text: str = Field(description="The complete question text")
    is_mcq: bool = Field(default=True, description="Whether this is a multiple choice question")
    options: Optional[List[Option]] = Field(
        default=None, description="List of options for MCQ (A, B, C, D)"
    )
    correct_option: Optional[str] = Field(default=None, description="The correct option (A, B, C, or D)")
    detailed_solution: Optional[str] = Field(default=None, description="Detailed solution explanation")
    topic: Optional[str] = Field(default=None, description="Topic or subject of the question")
    chapter: Optional[str] = Field(default=None, description="Chapter number or name")
    difficulty: Optional[str] = Field(default=None, description="Difficulty level: easy, medium, hard")
    confidence_score: float = Field(
        default=0.85, description="Confidence score of the extraction (0-1)"
    )


class PageExtractionResult(BaseModel):
    page_number: int = Field(description="Page number being processed")
    questions: List[ExtractedQuestion] = Field(
        default_factory=list, description="List of questions extracted from this page"
    )
    extraction_error: Optional[str] = Field(default=None, description="Error message if extraction failed")


async def extract_questions_from_page(page_text: str, page_number: int) -> PageExtractionResult:
    """
    Extract questions from a single page using Gemini API with structured output.
    Handles multi-page PDFs by processing one page at a time.
    """
    prompt = f"""
    You are an expert document parser specializing in extracting educational questions from textbooks and exam papers.
    
    From the following text from page {page_number}, extract ALL questions. For each question:
    1. Identify the question number
    2. Extract the complete question text
    3. If it's MCQ, extract all options (A, B, C, D)
    4. If the answer/solution is present, extract it
    5. Try to identify the topic and chapter if mentioned
    6. Assess the difficulty level
    7. Rate your confidence in this extraction (0-1 scale)
    
    IMPORTANT:
    - Only extract questions that are actually in the text
    - If you cannot find a complete question, skip it
    - Preserve all mathematical notation and formatting
    - For options, use the exact wording from the text
    - If answer is not in this page (e.g., "see page 342"), mark it as None
    
    Text to parse:
    ---
    {page_text}
    ---
    
    Return the extracted questions as a JSON structure.
    """
    
    try:
        response = client.messages.create(
            messages=[{"role": "user", "content": prompt}],
            response_model=PageExtractionResult,
        )
        response.page_number = page_number
        return response
    except Exception as e:
        return PageExtractionResult(
            page_number=page_number,
            questions=[],
            extraction_error=f"Failed to extract from page {page_number}: {str(e)}"
        )


async def extract_answers_from_page(page_text: str, page_number: int) -> dict:
    """
    Extract answer key information from a page (usually from appendix/answer key section).
    Returns a mapping of question identifiers to their answers.
    """
    prompt = f"""
    You are parsing an answer key or solutions section from a textbook.
    
    From the following text (page {page_number}), extract ALL answer information.
    For each answer entry, identify:
    - The question number or identifier (e.g., "Q14", "Question 14", "14.")
    - The correct answer (A, B, C, D for MCQ, or the answer text)
    - Any additional notes or explanation
    
    Return as a structured mapping.
    
    Text:
    ---
    {page_text}
    ---
    """
    
    try:
        class AnswerEntry(BaseModel):
            question_identifier: str
            correct_answer: str
            notes: Optional[str] = None
        
        class AnswerPageResult(BaseModel):
            answers: List[AnswerEntry] = Field(default_factory=list)
        
        response = client.messages.create(
            messages=[{"role": "user", "content": prompt}],
            response_model=AnswerPageResult,
        )
        
        # Convert to dict for easier lookup
        return {
            entry.question_identifier: {
                "correct_answer": entry.correct_answer,
                "notes": entry.notes
            }
            for entry in response.answers
        }
    except Exception as e:
        print(f"Error extracting answers from page {page_number}: {str(e)}")
        return {}
