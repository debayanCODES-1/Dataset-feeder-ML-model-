#!/usr/bin/env python
"""
Simple test script to validate the PDF processing pipeline.
This demonstrates processing a multi-page PDF end-to-end.
"""

import asyncio
import sys
from pathlib import Path
from app.services.pdf_processor import process_pdf_with_answers
import json

# Example usage
async def test_pdf_processing():
    """Test PDF processing with a sample PDF"""
    
    # Specify your PDF path here
    pdf_path = "sample.pdf"  # Replace with actual PDF path
    
    if not Path(pdf_path).exists():
        print(f"❌ PDF not found: {pdf_path}")
        print("To test, provide a PDF file named 'sample.pdf' in the root directory")
        return
    
    print(f"📄 Processing PDF: {pdf_path}")
    print("=" * 60)
    
    try:
        # Process the PDF
        questions, answers = await process_pdf_with_answers(
            pdf_path=pdf_path,
            answers_pdf_path=None,  # Set to another PDF if you have separate answer key
        )
        
        print(f"\n✅ Extraction Complete!")
        print(f"   Total Questions: {len(questions)}")
        print(f"   Answer Entries: {len(answers)}")
        print("=" * 60)
        
        # Display sample question
        if questions:
            print(f"\n📋 Sample Question:")
            sample = questions[0]
            print(json.dumps(sample, indent=2, default=str))
        
        # Save results to file
        output_file = "extraction_results.json"
        with open(output_file, 'w') as f:
            json.dump({
                "total_questions": len(questions),
                "total_answers": len(answers),
                "questions": questions[:5],  # Save first 5 for inspection
                "sample_answers": list(answers.items())[:3]
            }, f, indent=2, default=str)
        
        print(f"\n💾 Results saved to: {output_file}")
        
    except Exception as e:
        print(f"❌ Error processing PDF: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(test_pdf_processing())
