#!/usr/bin/env python3
"""
Test script for Step 1: Document Upload & Text Extraction

This script tests the /upload endpoint by:
1. Creating a sample PDF file
2. Uploading it to the FastAPI backend
3. Verifying the response
"""

import requests
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
import io
import time

# Configuration
API_URL = "http://localhost:8000"


def create_sample_pdf():
    """Create a simple sample PDF for testing"""
    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=letter)
    
    # Add content to the PDF
    c.drawString(100, 750, "Sample Document for GraphRAG Testing")
    c.drawString(100, 700, "")
    c.drawString(100, 680, "This is a test document about artificial intelligence.")
    c.drawString(100, 660, "AI systems use neural networks to process information.")
    c.drawString(100, 640, "Machine learning allows computers to learn from data.")
    c.drawString(100, 620, "Natural language processing enables text understanding.")
    c.drawString(100, 600, "")
    c.drawString(100, 580, "GraphRAG combines graph databases with retrieval.")
    c.drawString(100, 560, "This creates a knowledge graph from documents.")
    
    c.showPage()
    
    # Add a second page
    c.drawString(100, 750, "Page 2: More Information")
    c.drawString(100, 700, "")
    c.drawString(100, 680, "Knowledge graphs represent entities and relationships.")
    c.drawString(100, 660, "Neo4j is a popular graph database system.")
    c.drawString(100, 640, "Vector embeddings capture semantic meaning.")
    
    c.save()
    
    buffer.seek(0)
    return buffer


def test_health_check():
    """Test the health check endpoint"""
    print("Testing health check endpoint...")
    response = requests.get(f"{API_URL}/")
    print(f"Status: {response.status_code}")
    print(f"Response: {response.json()}")
    print()
    return response.status_code == 200


def test_upload():
    """Test the document upload endpoint"""
    print("Creating sample PDF...")
    pdf_buffer = create_sample_pdf()
    
    print("Uploading document...")
    files = {"file": ("test_document.pdf", pdf_buffer, "application/pdf")}
    response = requests.post(f"{API_URL}/upload", files=files)
    
    print(f"Status: {response.status_code}")
    if response.status_code == 200:
        data = response.json()
        print(f"✅ Success!")
        print(f"  - Filename: {data['filename']}")
        print(f"  - Page count: {data['page_count']}")
        print(f"  - Total words: {data['total_words']}")
        print(f"  - Total characters: {data['total_characters']}")
        print(f"\n📄 Preview:")
        print(f"  {data['preview']}")
        return True
    else:
        print(f"❌ Error: {response.json()}")
        return False


def test_document_status():
    """Test the document status endpoint"""
    print("\n" + "="*50)
    print("Testing document status endpoint...")
    response = requests.get(f"{API_URL}/document/status")
    print(f"Status: {response.status_code}")
    print(f"Response: {response.json()}")
    return response.status_code == 200


def test_get_text():
    """Test retrieving the full document text"""
    print("\n" + "="*50)
    print("Testing document text retrieval...")
    response = requests.get(f"{API_URL}/document/text")
    
    if response.status_code == 200:
        data = response.json()
        text = data['text']
        print(f"✅ Retrieved full text!")
        print(f"  - Length: {len(text)} characters")
        print(f"  - First 200 chars: {text[:200]}...")
        return True
    else:
        print(f"❌ Error: {response.json()}")
        return False


def main():
    print("="*50)
    print("GraphRAG Backend - Step 1 Test Suite")
    print("="*50)
    print()
    
    # Wait for server to be ready
    print("Waiting for server to be ready...")
    max_retries = 5
    for i in range(max_retries):
        try:
            response = requests.get(f"{API_URL}/")
            if response.status_code == 200:
                print("✅ Server is ready!\n")
                break
        except requests.exceptions.ConnectionError:
            if i == max_retries - 1:
                print("❌ Could not connect to server. Is it running?")
                print("   Start it with: python main.py")
                return
            time.sleep(1)
    
    # Run tests
    tests = [
        ("Health Check", test_health_check),
        ("Document Upload", test_upload),
        ("Document Status", test_document_status),
        ("Get Full Text", test_get_text)
    ]
    
    results = []
    for test_name, test_func in tests:
        print("\n" + "="*50)
        print(f"Running: {test_name}")
        print("="*50)
        success = test_func()
        results.append((test_name, success))
    
    # Print summary
    print("\n" + "="*50)
    print("TEST SUMMARY")
    print("="*50)
    for test_name, success in results:
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{status}: {test_name}")
    
    all_passed = all(success for _, success in results)
    if all_passed:
        print("\n🎉 All tests passed! Step 1 is complete.")
        print("\n✅ READY TO PROCEED TO STEP 2")
    else:
        print("\n⚠️  Some tests failed. Please check the errors above.")


if __name__ == "__main__":
    main()
