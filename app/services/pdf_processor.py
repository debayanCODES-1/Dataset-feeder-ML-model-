import pdfplumber
from pathlib import Path
from typing import List, AsyncGenerator, Tuple
import asyncio
from app.core.config import get_settings
from app.services.gemini_extractor import extract_questions_from_page, extract_answers_from_page, PageExtractionResult
import logging

logger = logging.getLogger(__name__)
settings = get_settings()


async def read_pdf_pages(pdf_path: str) -> AsyncGenerator[Tuple[int, str], None]:
    """
    Read PDF and yield pages one at a time.
    This enables streaming/async processing of large PDFs.
    """
    pdf_file = Path(pdf_path)
    
    if not pdf_file.exists():
        raise FileNotFoundError(f"PDF file not found: {pdf_path}")
    
    if not pdf_file.suffix.lower() == ".pdf":
        raise ValueError(f"File must be a PDF: {pdf_path}")
    
    try:
        with pdfplumber.open(pdf_file) as pdf:
            total_pages = len(pdf.pages)
            
            if total_pages > settings.pdf_max_pages:
                logger.warning(f"PDF has {total_pages} pages, max is {settings.pdf_max_pages}")
                total_pages = settings.pdf_max_pages
            
            for page_num in range(total_pages):
                page = pdf.pages[page_num]
                page_text = page.extract_text()
                
                if page_text and page_text.strip():
                    yield page_num + 1, page_text  # Page numbers are 1-indexed
                else:
                    logger.warning(f"Page {page_num + 1} has no text content")
                    yield page_num + 1, ""
    
    except Exception as e:
        logger.error(f"Error reading PDF {pdf_path}: {str(e)}")
        raise


async def process_pdf_pages_batch(
    pdf_path: str,
    chunk_size: int = None
) -> AsyncGenerator[List[PageExtractionResult], None]:
    """
    Process PDF pages in batches for better efficiency.
    This is crucial for handling multi-page PDFs without overwhelming the API.
    
    Args:
        pdf_path: Path to the PDF file
        chunk_size: Number of pages to process in parallel (default from settings)
    
    Yields:
        List of PageExtractionResult for each batch
    """
    if chunk_size is None:
        chunk_size = settings.pdf_chunk_size
    
    batch: List[Tuple[int, str]] = []
    
    async for page_num, page_text in read_pdf_pages(pdf_path):
        batch.append((page_num, page_text))
        
        if len(batch) >= chunk_size:
            # Process this batch
            results = await asyncio.gather(*[
                extract_questions_from_page(text, num)
                for num, text in batch
            ])
            yield results
            batch = []
    
    # Process remaining pages
    if batch:
        results = await asyncio.gather(*[
            extract_questions_from_page(text, num)
            for num, text in batch
        ])
        yield results


async def process_pdf_with_answers(
    pdf_path: str,
    answers_pdf_path: str = None
) -> Tuple[List[dict], dict]:
    """
    Process a PDF to extract questions, then optionally process an answer key PDF.
    
    Args:
        pdf_path: Path to the main PDF with questions
        answers_pdf_path: Optional path to separate PDF with answer key
    
    Returns:
        Tuple of (questions_list, answers_dict)
    """
    all_questions = []
    all_answers = {}
    
    # Process main PDF for questions
    logger.info(f"Processing PDF: {pdf_path}")
    page_count = 0
    
    async for batch_results in process_pdf_pages_batch(pdf_path):
        for page_result in batch_results:
            page_count += 1
            if page_result.extraction_error:
                logger.error(page_result.extraction_error)
            else:
                all_questions.extend([
                    {
                        "page_number": page_result.page_number,
                        "pdf_filename": Path(pdf_path).name,
                        **q.model_dump()
                    }
                    for q in page_result.questions
                ])
            
            if page_count % 10 == 0:
                logger.info(f"Processed {page_count} pages, extracted {len(all_questions)} questions so far")
    
    # Process answer key if provided
    if answers_pdf_path:
        logger.info(f"Processing answer key PDF: {answers_pdf_path}")
        async for batch_results in process_pdf_pages_batch(answers_pdf_path):
            for page_result in batch_results:
                page_answers = await extract_answers_from_page(
                    page_result,
                    page_result.page_number
                )
                all_answers.update(page_answers)
    
    logger.info(f"Total extraction complete: {len(all_questions)} questions, {len(all_answers)} answer entries")
    return all_questions, all_answers


def convert_options_to_dict(options_list: List) -> dict:
    """Convert list of options to dict with A, B, C, D keys"""
    if not options_list:
        return None
    
    option_dict = {}
    for i, option in enumerate(options_list):
        key = chr(65 + i)  # A, B, C, D
        if isinstance(option, dict) and "text" in option:
            option_dict[key] = option["text"]
        else:
            option_dict[key] = str(option)
    
    return option_dict if len(option_dict) == 4 else None
