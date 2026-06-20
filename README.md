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

- [Instructor](https://github.com/jxnl/instructor)
- [pgvector](https://github.com/pgvector/pgvector)
