# 📚 Intelligent Document Processing (IDP) Pipeline

A production-ready full-stack system for extracting structured questions from multi-page PDFs using Google's Gemini AI, with PostgreSQL storage and FastAPI backend.

## 🎯 Features

- ✅ **Multi-page PDF Support**: Efficiently processes PDFs with any number of pages
- ✅ **Gemini AI Extraction**: Uses Google Gemini with `Instructor` for structured JSON outputs
- ✅ **Async Processing**: Non-blocking background task processing for large PDFs
- ✅ **Smart Batching**: Processes pages in configurable chunks for optimal API usage
- ✅ **Full Database Integration**: PostgreSQL with pgvector for semantic search
- ✅ **RESTful API**: FastAPI with automatic documentation (Swagger/OpenAPI)
- ✅ **Docker Ready**: Complete Docker & Docker Compose setup for easy deployment
- ✅ **Vector Embeddings**: Built-in pgvector support for semantic similarity search
- ✅ **Error Handling**: Robust error recovery and logging

## 🚀 Quick Start

### Get Gemini API Key
1. Go to [Google AI Studio](https://aistudio.google.com/app/apikeys)
2. Click "Create API Key" and copy it

### Setup with Docker (Recommended)

```bash
cd Dataset-feeder-ML-model-
cp .env.example .env
# Edit .env and add: GEMINI_API_KEY=your_key_here
docker-compose up -d
curl http://localhost:8000/health
```

Visit [http://localhost:8000/docs](http://localhost:8000/docs) for API docs.

### Setup Locally

```bash
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Add your GEMINI_API_KEY to .env
python -m uvicorn app.main:app --reload
```

## 📖 Key API Endpoints

**Upload & Process PDF:**
```bash
curl -X POST http://localhost:8000/api/v1/upload-pdf -F "file=@textbook.pdf"
```

**Check Status:**
```bash
curl http://localhost:8000/api/v1/documents/{doc_id}
```

**Get Questions by Topic:**
```bash
curl http://localhost:8000/api/v1/questions/by-topic?topic=Calculus
```

**Search Questions:**
```bash
curl -X POST http://localhost:8000/api/v1/questions/search \
  -H "Content-Type: application/json" \
  -d '{"query": "derivative"}'
```

**Get Statistics:**
```bash
curl http://localhost:8000/api/v1/statistics
```

## 🧪 Test with Your PDF

```bash
cp /path/to/your/textbook.pdf sample.pdf
python test_pdf_extraction.py
```

## 📊 Database Schema

**Questions Table:**
- `id`: UUID primary key
- `question_text`: Full question
- `options`: JSON {A, B, C, D}
- `correct_option`: String (A/B/C/D)
- `detailed_solution`: Answer explanation
- `pdf_filename`, `page_number`: Source location
- `topic`, `chapter`, `difficulty`: Metadata
- `embedding`: Vector for semantic search

**Processed Documents:**
- `filename`: PDF name
- `total_pages`: Page count
- `total_questions_extracted`: Count
- `processing_status`: pending/processing/completed/failed

## 🏗️ Project Structure

```
app/
├── core/           # Config & database setup
├── models/         # SQLAlchemy ORM models
├── schemas/        # Pydantic request/response schemas
├── services/       # Business logic
│   ├── gemini_extractor.py    # Gemini API + Instructor
│   ├── pdf_processor.py       # Multi-page PDF handling
│   └── db_service.py          # Database operations
├── api/           # FastAPI routes
└── main.py        # FastAPI app entry point

tests/             # Test suite
migrations/        # Alembic database migrations
```

## 🔧 Configuration

Edit `.env`:

```env
GEMINI_API_KEY=your_key_here
DATABASE_URL=postgresql://postgres:postgres@localhost:5432/pdf_processor
PDF_MAX_PAGES=500
PDF_CHUNK_SIZE=10
DEBUG=False
```

## 📈 How It Works

1. **PDF Upload** → Stored locally
2. **Async Processing** → Pages batched (10 at a time)
3. **Gemini Extraction** → Structured JSON with Instructor
4. **Database Insert** → Bulk save to PostgreSQL
5. **Query & Serve** → REST API endpoints

Multi-page PDFs are processed **page-by-page** in batches to avoid overwhelming the API. Each page's questions are extracted in parallel for efficiency.

## 🐛 Troubleshooting

| Issue | Solution |
|-------|----------|
| No questions extracted | Ensure PDF has readable text (not image) |
| API key error | Check GEMINI_API_KEY in .env |
| Database error | Ensure PostgreSQL running: `docker ps` |
| Port 8000 in use | Change API_PORT in .env |

## 💡 Tips

- **Large PDFs**: Adjust `PDF_CHUNK_SIZE` in .env (higher = faster/costlier)
- **Vector Search**: Already indexed with pgvector
- **Custom Logic**: Edit `app/services/gemini_extractor.py`
- **Monitoring**: `docker-compose logs -f api`

## 📚 Learn More

- [FastAPI Docs](https://fastapi.tiangolo.com/)
- [Gemini API](https://ai.google.dev/)
- [Instructor](https://github.com/jxnl/instructor)
- [pgvector](https://github.com/pgvector/pgvector)

---

**Happy extracting! 🎉**