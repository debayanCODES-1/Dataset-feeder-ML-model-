"""
Setup script to initialize the project.
Run this after cloning to set everything up.
"""

import os
import sys
from pathlib import Path

def main():
    print("🚀 Initializing IDP Pipeline Project...")
    print("=" * 60)
    
    # Create .env if it doesn't exist
    env_file = Path(".env")
    env_example = Path(".env.example")
    
    if not env_file.exists() and env_example.exists():
        print("📝 Creating .env file from .env.example...")
        env_file.write_text(env_example.read_text())
        print("✅ Created .env - please edit with your API key")
    
    # Create necessary directories
    dirs = ["uploads/pdfs", "logs"]
    for dir_name in dirs:
        Path(dir_name).mkdir(parents=True, exist_ok=True)
        print(f"✅ Created directory: {dir_name}")
    
    print("=" * 60)
    print("\n📋 Next steps:")
    print("1. Edit .env and add your GEMINI_API_KEY")
    print("2. Run: docker-compose up -d")
    print("3. Visit: http://localhost:8000/docs")
    print("\n💡 Tip: Use 'python test_pdf_extraction.py' to test with a PDF")
    print("=" * 60)

if __name__ == "__main__":
    main()
