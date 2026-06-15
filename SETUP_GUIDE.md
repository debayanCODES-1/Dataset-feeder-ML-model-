# SETUP_GUIDE.md - Complete Setup Instructions

## Complete Setup for IDP Pipeline

### System Requirements
- Python 3.11+
- PostgreSQL 14+ (with pgvector)
- Docker & Docker Compose (optional)
- Google Gemini API key
- 2GB RAM minimum, 4GB recommended for large PDFs

---

## Option 1: Docker Setup (Recommended - 5 minutes)

### Step 1: Clone & Navigate
```bash
cd /workspaces/Dataset-feeder-ML-model-
```

### Step 2: Get Gemini API Key
1. Visit: https://aistudio.google.com/app/apikeys
2. Click "Create API Key"
3. Copy the key

### Step 3: Configure Environment
```bash
cp .env.example .env
```

Edit `.env` and replace:
```env
GEMINI_API_KEY=YOUR_API_KEY_HERE
```

Other defaults should work fine.

### Step 4: Start Services
```bash
docker-compose up -d
```

This starts:
- PostgreSQL database on port 5432
- FastAPI server on port 8000

### Step 5: Verify Installation
```bash
curl http://localhost:8000/health
# Should return: {"status": "healthy"}

# Visit API docs:
# http://localhost:8000/docs
```

✅ **Done!** Your API is running.

---

## Option 2: Local Setup (Advanced)

### Step 1: Python Virtual Environment
```bash
python -m venv venv

# On Linux/Mac:
source venv/bin/activate

# On Windows:
venv\Scripts\activate
```

### Step 2: Install Dependencies
```bash
pip install -r requirements.txt
```

### Step 3: Setup PostgreSQL

**On Mac (via Homebrew):**
```bash
brew install postgresql@14
brew services start postgresql@14
```

**On Ubuntu/Debian:**
```bash
sudo apt-get install postgresql postgresql-contrib
sudo service postgresql start
```

**On Windows:**
- Download installer from https://www.postgresql.org/download/windows/
- Run installer
- Remember the password you set

### Step 4: Create Database
```bash
psql -U postgres

# In psql console:
CREATE DATABASE pdf_processor;
CREATE EXTENSION IF NOT EXISTS vector;
\q
```

### Step 5: Configure Environment
```bash
cp .env.example .env
```

Edit `.env`:
```env
GEMINI_API_KEY=YOUR_API_KEY_HERE
DATABASE_URL=postgresql://postgres:YOUR_PASSWORD@localhost:5432/pdf_processor
```

Replace `YOUR_PASSWORD` with your PostgreSQL password.

### Step 6: Initialize Database
```bash
alembic upgrade head
```

### Step 7: Start API Server
```bash
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Step 8: Verify
```bash
# In another terminal:
curl http://localhost:8000/health
```

✅ **Done!** API is running on http://localhost:8000

---

## Testing the System

### Quick Test with Sample PDF

1. **Get a test PDF** (or create one):
```bash
# Copy your PDF
cp /path/to/any/textbook.pdf sample.pdf
```

2. **Run extraction test:**
```bash
python test_pdf_extraction.py
```

Expected output:
```
📄 Processing PDF: sample.pdf
...
✅ Extraction Complete!
   Total Questions: 45
   Answer Entries: 20
💾 Results saved to: extraction_results.json
```

3. **Check results:**
```bash
cat extraction_results.json
```

### Test via API

```bash
# 1. Upload a PDF
curl -X POST http://localhost:8000/api/v1/upload-pdf \
  -F "file=@sample.pdf"

# Returns:
# {
#   "document_id": "abc123",
#   "filename": "sample.pdf",
#   "processing_status": "processing"
# }

# 2. Check status
curl http://localhost:8000/api/v1/documents/abc123

# 3. Get extracted questions
curl http://localhost:8000/api/v1/questions/by-pdf?pdf_filename=sample.pdf

# 4. Search
curl -X POST http://localhost:8000/api/v1/questions/search \
  -H "Content-Type: application/json" \
  -d '{"query": "example", "limit": 5}'
```

---

## API Documentation

Visit **http://localhost:8000/docs** for interactive Swagger UI

Common endpoints:

| Method | Endpoint | Purpose |
|--------|----------|---------|
| POST | `/api/v1/upload-pdf` | Upload & process PDF |
| POST | `/api/v1/process-pdf` | Process existing PDF file |
| GET | `/api/v1/documents/{id}` | Check processing status |
| GET | `/api/v1/documents` | List all processed PDFs |
| GET | `/api/v1/questions/by-pdf?pdf_filename=X` | Get questions from PDF |
| GET | `/api/v1/questions/by-topic?topic=X` | Get questions by topic |
| POST | `/api/v1/questions/search` | Search questions |
| GET | `/api/v1/statistics` | Overall statistics |

---

## Directory Structure

```
Dataset-feeder-ML-model-/
├── app/
│   ├── core/
│   │   ├── config.py          # Settings management
│   │   └── database.py        # SQLAlchemy setup
│   ├── models/
│   │   └── question.py        # Database models
│   ├── schemas/
│   │   └── question.py        # Pydantic schemas
│   ├── services/
│   │   ├── gemini_extractor.py    # Gemini API integration
│   │   ├── pdf_processor.py       # PDF page processing
│   │   └── db_service.py          # Database operations
│   ├── api/
│   │   └── questions.py       # API endpoints
│   └── main.py               # FastAPI app
├── tests/
├── migrations/               # Database migrations
├── uploads/pdfs/            # Uploaded PDFs (auto-created)
├── logs/                    # Log files (auto-created)
├── docker-compose.yml       # Docker services
├── Dockerfile              # API container
├── requirements.txt        # Python dependencies
├── .env.example            # Environment template
├── .gitignore             # Git ignore rules
├── setup.py               # Setup script
├── test_pdf_extraction.py # Test script
└── README.md              # Main documentation
```

---

## Troubleshooting

### Problem: "Connection refused" when starting API

**Solution:**
```bash
# Make sure PostgreSQL is running
# Docker:
docker-compose ps

# Local:
sudo service postgresql status
psql -U postgres -c "SELECT 1"
```

### Problem: "GEMINI_API_KEY not provided"

**Solution:**
1. Ensure `.env` file exists
2. Check key is set: `echo $GEMINI_API_KEY`
3. Test API key validity at https://aistudio.google.com/app/apikeys

### Problem: "PDF has no text content"

**Solutions:**
- PDF is a scanned image (needs OCR - not supported yet)
- Try a different PDF with text
- Extract text first: use Ghostscript or similar tools

### Problem: Database migration fails

**Solution:**
```bash
# Reset database (caution: deletes all data)
dropdb pdf_processor
createdb pdf_processor
psql -U postgres -d pdf_processor -c "CREATE EXTENSION IF NOT EXISTS vector"
alembic upgrade head
```

### Problem: "Port 8000 already in use"

**Solution:**
```bash
# Change in .env:
API_PORT=8001

# Or kill the process:
lsof -i :8000
kill -9 <PID>
```

---

## Performance Tuning

### For Large PDFs (100+ pages)

1. **Increase batch size** in `.env`:
```env
PDF_CHUNK_SIZE=20  # Process 20 pages in parallel
```

2. **Increase workers**:
```env
max_workers=8
```

**Trade-off:** Faster processing but higher API costs & memory usage

### For Cost Optimization

1. **Decrease batch size**:
```env
PDF_CHUNK_SIZE=5
```

2. **Use cheaper model** (if available):
```env
GEMINI_MODEL=gemini-1.5-flash  # (current setting)
```

### Database Performance

Add vector search index:
```sql
CREATE INDEX ON questions USING ivfflat (embedding vector_cosine_ops) WITH (lists = 100);
```

---

## Using in Production

### Pre-deployment Checklist

- [ ] Set `DEBUG=False` in `.env`
- [ ] Use strong PostgreSQL password
- [ ] Enable HTTPS in reverse proxy (nginx/Apache)
- [ ] Set environment-specific API keys
- [ ] Configure backup strategy for database
- [ ] Set up monitoring/logging

### Deploy with Docker

```bash
# Build image
docker build -t pdf-processor:latest .

# Run container
docker run -d \
  --name pdf-processor \
  -p 8000:8000 \
  -e GEMINI_API_KEY=$GEMINI_API_KEY \
  -e DATABASE_URL=postgresql://user:pass@postgres-host:5432/pdf_processor \
  pdf-processor:latest
```

### Deploy with Docker Compose (Full Stack)

```bash
docker-compose -f docker-compose.yml up -d
```

---

## Integration with Your Testing Website

### Example: Fetch Random Questions for a Test

```javascript
// JavaScript example
async function getRandomQuestions(topic, count = 10) {
  const response = await fetch(
    `http://localhost:8000/api/v1/questions/by-topic?topic=${topic}&limit=${count}`
  );
  
  const data = await response.json();
  
  // Randomize
  return data.questions.sort(() => Math.random() - 0.5);
}

// Usage
const calcQuestions = await getRandomQuestions('Calculus', 10);
console.log(calcQuestions);
```

### Example: Search Functionality

```javascript
async function searchQuestions(query) {
  const response = await fetch(
    'http://localhost:8000/api/v1/questions/search',
    {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ query, limit: 20 })
    }
  );
  
  const data = await response.json();
  return data.questions;
}
```

---

## Support & Debugging

### Enable Detailed Logging

```bash
# Set in .env
DEBUG=True
```

Check logs:
```bash
# Docker
docker-compose logs -f api

# Local
# Logs appear in console
```

### Test Database Connection

```bash
psql -U postgres -d pdf_processor -c "SELECT version();"
```

### Test Gemini API

```bash
python -c "
import os
import google.generativeai as genai

genai.configure(api_key=os.getenv('GEMINI_API_KEY'))
model = genai.GenerativeModel('gemini-1.5-flash')
response = model.generate_content('Hello')
print('✅ Gemini API working!')
"
```

---

## Next Steps

1. ✅ Complete setup (Docker or Local)
2. ✅ Test with sample PDF
3. ✅ Explore API at /docs
4. ✅ Integration with your testing website
5. 📊 Monitor statistics and performance

For detailed API documentation, see **README.md**

**Happy extracting! 🎉**
