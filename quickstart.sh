#!/bin/bash
# Quick start script - run this to get started

echo "🚀 IDP Pipeline Quick Start"
echo "============================"
echo ""

# Check if .env exists
if [ ! -f .env ]; then
    echo "📝 Creating .env from .env.example..."
    cp .env.example .env
    echo "⚠️  IMPORTANT: Edit .env and add your GEMINI_API_KEY"
    echo ""
fi

# Check if Docker is available
if command -v docker &> /dev/null; then
    echo "✅ Docker found!"
    echo ""
    echo "Starting with Docker:"
    echo "1. Edit .env - add your GEMINI_API_KEY"
    echo "2. Run: docker-compose up -d"
    echo "3. Visit: http://localhost:8000/docs"
else
    echo "📦 Docker not found - using local setup"
    echo ""
    echo "Local setup steps:"
    echo "1. python -m venv venv"
    echo "2. source venv/bin/activate  (or venv\Scripts\activate on Windows)"
    echo "3. pip install -r requirements.txt"
    echo "4. Edit .env - add your GEMINI_API_KEY"
    echo "5. Setup PostgreSQL with pgvector extension"
    echo "6. python -m uvicorn app.main:app --reload"
fi

echo ""
echo "📚 Documentation:"
echo "- README.md - Main documentation"
echo "- SETUP_GUIDE.md - Detailed setup instructions"
echo "- test_pdf_extraction.py - Test the extraction"
echo ""
echo "🎯 Quick test: python test_pdf_extraction.py"
echo ""
echo "✅ Ready to go!"
