# ARCHITECTURE.md - System Design Deep Dive

## System Architecture Overview

```
┌─────────────────────────────────────────────────────────────────────┐
│                        CLIENT / TESTING WEBSITE                     │
│                      (JavaScript/React/Vue/etc)                     │
└──────────────────────────────┬──────────────────────────────────────┘
                               │
                               ▼
┌─────────────────────────────────────────────────────────────────────┐
│                         FASTAPI REST API                            │
│                    (http://localhost:8000)                          │
├─────────────────────────────────────────────────────────────────────┤
│  Endpoints:                                                         │
│  • POST /api/v1/upload-pdf          (File upload)                 │
│  • POST /api/v1/process-pdf         (Path processing)             │
│  • GET  /api/v1/documents/{id}      (Status check)                │
│  • GET  /api/v1/questions/by-topic  (Query by topic)              │
│  • POST /api/v1/questions/search    (Full-text search)            │
│  • GET  /api/v1/statistics          (Analytics)                   │
└──────────────┬──────────────────────────────────┬──────────────────┘
               │                                  │
               ▼                                  ▼
    ┌──────────────────────┐      ┌────────────────────────┐
    │  BACKGROUND TASKS    │      │  DATABASE SERVICE      │
    │  (Async Processing)  │      │  (Query & Analytics)   │
    │                      │      │                        │
    │  • PDF extraction    │      │  • Questions CRUD      │
    │  • Batch processing  │      │  • Document tracking   │
    │  • DB inserts        │      │  • Statistics          │
    └──────┬───────────────┘      └────────┬───────────────┘
           │                               │
           ▼                               ▼
    ┌──────────────────────────────────────────────────────┐
    │         PDF PROCESSOR SERVICE                        │
    │      (Multi-Page Batch Handler)                      │
    ├──────────────────────────────────────────────────────┤
    │                                                      │
    │  read_pdf_pages()                                   │
    │  └─ Async PDF reader (page by page)                │
    │     ├─ Page 1: Extract text                         │
    │     ├─ Page 2: Extract text                         │
    │     ├─ ...                                          │
    │     └─ Page N: Extract text                         │
    │                                                      │
    │  process_pdf_pages_batch()                          │
    │  └─ Batch processor (configurable chunk_size=10)   │
    │     ├─ Batch 1 (Pages 1-10): To Gemini API         │
    │     ├─ Batch 2 (Pages 11-20): To Gemini API        │
    │     ├─ ...                                          │
    │     └─ Batch N: To Gemini API                       │
    └──────────────────────┬─────────────────────────────┘
                           │
                           ▼
    ┌──────────────────────────────────────────────────────┐
    │         GEMINI EXTRACTOR (with Instructor)          │
    │              (AI Extraction Engine)                  │
    ├──────────────────────────────────────────────────────┤
    │                                                      │
    │  Pydantic Models (Type Safety):                     │
    │  ├─ ExtractedQuestion                               │
    │  ├─ Option                                          │
    │  └─ PageExtractionResult                            │
    │                                                      │
    │  Processing Flow:                                   │
    │  1. Receive: Page text                              │
    │  2. Prompt: "Extract questions from this..."        │
    │  3. API Call: Send to Gemini 1.5 Flash             │
    │  4. Response: JSON with questions, options, etc.    │
    │  5. Validate: Instructor ensures schema compliance  │
    │  6. Return: Structured ExtractedQuestion objects    │
    │                                                      │
    │  Handles:                                           │
    │  ├─ MCQ extraction (questions + A/B/C/D options)    │
    │  ├─ Solution matching (answers from answer key)     │
    │  ├─ Topic/Chapter identification                    │
    │  ├─ Difficulty assessment                           │
    │  ├─ Confidence scoring                              │
    │  └─ Error recovery (returns error message, not fail)│
    └──────────────────────┬──────────────────────────────┘
                           │
                           ▼
    ┌──────────────────────────────────────────────────────┐
    │              DATABASE LAYER                         │
    │         (PostgreSQL + pgvector)                     │
    ├──────────────────────────────────────────────────────┤
    │                                                      │
    │  Bulk Insert Pattern:                               │
    │  ├─ Collect all extracted questions                │
    │  ├─ Group by batch                                 │
    │  └─ Single bulk_save_objects() call                │
    │     (Much faster than individual inserts)           │
    │                                                      │
    │  Stored Data:                                       │
    │  • Questions (100,000+ supported)                   │
    │  • Document metadata                                │
    │  • Processing status tracking                       │
    │  • Vector embeddings (for semantic search)          │
    │                                                      │
    │  Indexes:                                           │
    │  ├─ (pdf_filename, page_number)                    │
    │  ├─ (topic)                                         │
    │  ├─ (chapter)                                       │
    │  └─ (processing_status)                             │
    └──────────────────────────────────────────────────────┘
```

## Data Flow for Multi-Page PDF Processing

### Example: 100-page Calculus Textbook

```
Input: calculus_textbook.pdf (100 pages)
Configuration: PDF_CHUNK_SIZE=10

Timeline:
─────────────────────────────────────────────

T=0s:  POST /api/v1/upload-pdf
       ├─ File saved: uploads/pdfs/calculus_textbook.pdf
       ├─ Document record created (status: "processing")
       └─ Return: document_id="xyz123", status="processing"

T=1s:  Background Task Starts
       └─ _process_pdf_background(doc_id, pdf_path)

T=5s:  Batch 1 (Pages 1-10)
       ├─ Extract text from pages 1-10
       ├─ Send to Gemini API (10 requests in parallel)
       │  ├─ Page 1 → extract_questions_from_page()
       │  ├─ Page 2 → extract_questions_from_page()
       │  └─ ... (10 pages)
       └─ Collect results: 15 questions found

T=10s: Batch 2 (Pages 11-20)
       └─ Same process: 12 questions found

...

T=50s: Batch 10 (Pages 91-100)
       └─ 18 questions found

T=52s: All Batches Complete
       ├─ Total questions extracted: 142
       ├─ Bulk insert to database
       ├─ Update document record (status: "completed")
       └─ Update: total_questions_extracted=142, processing_time=52s

Result: Questions now available via API
        GET /api/v1/questions/by-pdf?pdf_filename=calculus_textbook.pdf
```

## Database Schema

### Questions Table

```sql
CREATE TABLE questions (
    -- Identification
    id UUID PRIMARY KEY,
    question_number INTEGER,
    
    -- Content
    question_text TEXT,
    is_mcq BOOLEAN,
    options JSONB,              -- {"A": "text", "B": "text", ...}
    correct_option VARCHAR(1),  -- "A", "B", "C", or "D"
    detailed_solution TEXT,
    
    -- Source
    pdf_filename VARCHAR(255),
    page_number INTEGER,
    
    -- Metadata
    topic VARCHAR(255),
    chapter VARCHAR(255),
    difficulty VARCHAR(50),     -- "easy", "medium", "hard"
    
    -- AI & Search
    embedding vector(768),       -- For semantic search
    confidence_score FLOAT,
    
    -- Processing
    raw_text TEXT,              -- For debugging
    processing_status VARCHAR(50),  -- "extracted", "reviewed", "rejected"
    
    -- Timestamps
    created_at TIMESTAMP,
    updated_at TIMESTAMP,
    
    -- Indexes
    INDEX (pdf_filename, page_number),
    INDEX (topic),
    INDEX (chapter),
    INDEX (processing_status)
);
```

### Processed Documents Table

```sql
CREATE TABLE processed_documents (
    id UUID PRIMARY KEY,
    filename VARCHAR(255) UNIQUE,
    total_pages INTEGER,
    total_questions_extracted INTEGER,
    
    processing_status VARCHAR(50),  -- "pending", "processing", "completed", "failed"
    error_message TEXT,
    
    created_at TIMESTAMP,
    completed_at TIMESTAMP,
    processing_time_seconds FLOAT
);
```

## API Response Examples

### Upload PDF Response
```json
{
  "document_id": "550e8400-e29b-41d4-a716-446655440000",
  "filename": "calculus_textbook.pdf",
  "total_pages": 100,
  "total_questions_extracted": 0,
  "processing_status": "processing",
  "processing_time_seconds": null
}
```

### Check Status Response
```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "filename": "calculus_textbook.pdf",
  "total_pages": 100,
  "total_questions_extracted": 142,
  "processing_status": "completed",
  "created_at": "2024-01-15T10:30:00Z",
  "completed_at": "2024-01-15T10:31:52Z"
}
```

### Questions Response
```json
{
  "total": 142,
  "limit": 10,
  "offset": 0,
  "pdf_filename": "calculus_textbook.pdf",
  "questions": [
    {
      "id": "123e4567-e89b-12d3-a456-426614174000",
      "question_number": 1,
      "question_text": "Find the derivative of sin(x)",
      "is_mcq": true,
      "options": {
        "A": "cos(x)",
        "B": "-cos(x)",
        "C": "sin(x)",
        "D": "-sin(x)"
      },
      "correct_option": "A",
      "detailed_solution": "By the standard differentiation rules...",
      "topic": "Calculus",
      "chapter": "Chapter 3",
      "difficulty": "medium",
      "pdf_filename": "calculus_textbook.pdf",
      "page_number": 15,
      "created_at": "2024-01-15T10:31:45Z",
      "updated_at": "2024-01-15T10:31:45Z"
    }
  ]
}
```

## Error Handling Strategy

```
┌─ PDF Processing Fails
│  ├─ Invalid PDF → Error logged, document marked "failed"
│  └─ API error → Retry logic, then mark "failed"
│
├─ Gemini API Error
│  ├─ Rate limit → Wait and retry
│  ├─ Invalid API key → Mark document "failed" with error
│  └─ Timeout → Return what was processed, log error
│
└─ Database Error
   ├─ Connection lost → Queue for retry
   ├─ Constraint violation → Log and continue
   └─ Transaction fails → Rollback, retry batch
```

## Performance Characteristics

### Throughput

| PDF Size | Pages | Estimated Time | Questions |
|----------|-------|-----------------|-----------|
| Small | 10 | 5-10 sec | 20-50 |
| Medium | 50 | 20-30 sec | 100-200 |
| Large | 100 | 40-60 sec | 200-400 |
| XL | 500 | 3-5 min | 1000+ |

*Times assume 10-page batches with Gemini Flash API*

### Cost (Per PDF)

- **Gemini Flash**: ~$0.10-0.30 per 100-page PDF
- **Storage**: Minimal (PostgreSQL is cheap)
- **API calls**: One per page

## Scaling Considerations

### Horizontal Scaling
- Run multiple API instances behind load balancer
- Shared PostgreSQL database
- Message queue for background tasks (future: Redis/RabbitMQ)

### Vertical Scaling
- Increase `PDF_CHUNK_SIZE` for faster processing
- Increase `max_workers` for parallel extraction
- Use faster Gemini model if available

### Database Scaling
- Add read replicas for query heavy workloads
- Partition questions by topic or date
- Archive old documents

## Security Architecture

```
┌─────────────────────────────────────┐
│    API Request (User/Website)       │
└────────────────┬────────────────────┘
                 │
                 ▼
         ┌──────────────────┐
         │  CORS Middleware │ ← Validate origin
         └────────┬─────────┘
                  │
                  ▼
         ┌──────────────────┐
         │  Input Validation│ ← Pydantic schemas
         └────────┬─────────┘
                  │
                  ▼
         ┌──────────────────┐
         │  Database Layer  │ ← Parameterized queries
         └────────┬─────────┘
                  │
                  ▼
            Response
```

## Monitoring & Observability

```
Metrics to Track:
├─ API latency (response times)
├─ PDF processing time
├─ Questions extracted per PDF
├─ Database query times
├─ Error rates
└─ API key usage (Gemini)

Logs:
├─ Request/response logs
├─ Processing pipeline logs
├─ Database operation logs
├─ Error traces
└─ Performance metrics
```

---

This architecture supports processing any number of pages efficiently through intelligent batching, async processing, and optimized database operations.
