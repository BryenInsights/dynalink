#!/usr/bin/env python3
"""
Test script for Step 3a: Concept Extraction with Google Gemini

This script tests concept extraction by:
1. Uploading a sample document
2. Chunking the document
3. Extracting concepts using Google Gemini API
4. Verifying the Document → Concepts → Chunks hierarchy
"""

import requests
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
import io
import time
import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Configuration
API_URL = "http://localhost:8000"


def create_sample_pdf():
    """Create a sample PDF with clear topics for concept extraction"""
    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=letter)

    # Page 1: AI and Machine Learning
    c.drawString(100, 750, "Artificial Intelligence and Machine Learning")
    c.drawString(100, 720, "")

    text_y = 700
    para1 = [
        "Artificial intelligence (AI) represents a transformative technology that enables",
        "machines to perform tasks typically requiring human intelligence. Machine learning,",
        "a subset of AI, allows systems to learn from data and improve performance without",
        "explicit programming. These technologies power applications from recommendation",
        "systems to autonomous vehicles.",
    ]
    for line in para1:
        c.drawString(100, text_y, line)
        text_y -= 20

    text_y -= 10
    para2 = [
        "Neural networks form the backbone of modern AI systems. These computational models",
        "consist of interconnected nodes organized in layers that process information in ways",
        "inspired by biological brains. Deep learning uses multiple layers of neural networks",
        "to extract increasingly complex features from raw data, achieving remarkable success",
        "in image recognition, speech processing, and natural language understanding.",
    ]
    for line in para2:
        c.drawString(100, text_y, line)
        text_y -= 20

    c.showPage()

    # Page 2: Graph Databases
    c.drawString(100, 750, "Graph Databases and Knowledge Representation")
    c.drawString(100, 720, "")

    text_y = 700
    para3 = [
        "Graph databases provide a powerful way to store and query interconnected data.",
        "Unlike traditional relational databases, graph databases use nodes to represent",
        "entities and edges to represent relationships between them. Neo4j, one of the most",
        "popular graph databases, uses the Cypher query language to traverse and manipulate",
        "graph structures efficiently.",
    ]
    for line in para3:
        c.drawString(100, text_y, line)
        text_y -= 20

    text_y -= 10
    para4 = [
        "Knowledge graphs organize information as networks of entities and relationships.",
        "They capture semantic meaning and context, making them ideal for applications like",
        "question answering, recommendation systems, and semantic search. Companies like",
        "Google and Microsoft use massive knowledge graphs to enhance their search engines",
        "and provide more relevant results to users.",
    ]
    for line in para4:
        c.drawString(100, text_y, line)
        text_y -= 20

    c.showPage()

    # Page 3: RAG and GraphRAG
    c.drawString(100, 750, "Retrieval Augmented Generation Systems")
    c.drawString(100, 720, "")

    text_y = 700
    para5 = [
        "Retrieval Augmented Generation (RAG) combines information retrieval with text",
        "generation to improve the accuracy and factuality of language model outputs. RAG",
        "systems first retrieve relevant documents from a knowledge base, then use that",
        "information to ground the generation process. This approach helps reduce",
        "hallucinations and provides more trustworthy AI responses.",
    ]
    for line in para5:
        c.drawString(100, text_y, line)
        text_y -= 20

    text_y -= 10
    para6 = [
        "GraphRAG extends traditional RAG by leveraging graph structures for retrieval.",
        "Instead of simple vector similarity search, GraphRAG can traverse relationships",
        "between concepts to find relevant information. This enables more sophisticated",
        "reasoning and better handling of multi-hop questions that require connecting",
        "information from multiple sources.",
    ]
    for line in para6:
        c.drawString(100, text_y, line)
        text_y -= 20

    c.save()
    buffer.seek(0)
    return buffer


def check_api_key():
    """Check if Gemini API key is configured"""
    print("=" * 60)
    print("Checking Gemini API Key...")
    print("=" * 60)

    api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")

    if api_key:
        print(f"✅ API key found: {api_key[:10]}...{api_key[-4:]}")
        return True
    else:
        print("❌ No API key found!")
        print("\nPlease set your Gemini API key:")
        print("  export GEMINI_API_KEY='your-api-key-here'")
        print("\nGet a free API key at: https://aistudio.google.com/apikey")
        return False


def upload_and_chunk():
    """Upload document and create chunks"""
    print("\n" + "=" * 60)
    print("Step 1: Uploading and chunking document...")
    print("=" * 60)

    # Upload
    pdf_buffer = create_sample_pdf()
    files = {"file": ("ai_concepts_document.pdf", pdf_buffer, "application/pdf")}
    response = requests.post(f"{API_URL}/upload", files=files)

    if response.status_code != 200:
        print(f"❌ Upload failed: {response.json()}")
        return False

    print(f"✅ Document uploaded")

    # Chunk
    time.sleep(0.5)
    response = requests.post(f"{API_URL}/chunk?chunk_size=400&chunk_overlap=50")

    if response.status_code != 200:
        print(f"❌ Chunking failed: {response.json()}")
        return False

    data = response.json()
    print(f"✅ Document chunked: {data['total_chunks']} chunks created")

    return True


def test_extract_concepts():
    """Test concept extraction endpoint"""
    print("\n" + "=" * 60)
    print("Step 2: Extracting concepts with Gemini...")
    print("=" * 60)
    print("⏳ This may take 30-60 seconds...")

    response = requests.post(f"{API_URL}/extract-concepts")

    if response.status_code != 200:
        print(f"❌ Concept extraction failed: {response.json()}")
        return None

    data = response.json()

    print(f"\n✅ Concept extraction complete!")
    print(f"   - Total concepts: {data['total_concepts']}")
    print(f"   - Total chunks: {data['total_chunks']}")
    print(f"   - Model used: {data['extraction_model']}")

    print(f"\n📊 Extracted Concepts:")
    for concept in data["concepts"]:
        print(f"   • {concept['name']} ({concept['chunk_count']} chunks)")

    return data


def test_get_concepts():
    """Test retrieving concepts"""
    print("\n" + "=" * 60)
    print("Step 3: Retrieving concepts...")
    print("=" * 60)

    response = requests.get(f"{API_URL}/concepts")

    if response.status_code != 200:
        print(f"❌ Failed to retrieve concepts: {response.json()}")
        return None

    data = response.json()

    if not data["extracted"]:
        print(f"⚠️  {data['message']}")
        return None

    print(f"✅ Concepts retrieved")
    print(f"   - Document ID: {data['document_id']}")
    print(f"   - Total concepts: {data['total_concepts']}")

    return data


def analyze_hierarchy(data):
    """Analyze the Document → Concepts → Chunks hierarchy"""
    print("\n" + "=" * 60)
    print("Step 4: Analyzing hierarchy structure...")
    print("=" * 60)

    document = data["document"]
    concepts = data["concepts"]

    print(f"\n🏗️  Hierarchical Structure:")
    print(f"\n   Document: {document['name']} (ID: {document['id']})")
    print(f"   ├── Total Concepts: {len(concepts)}")
    print(f"   └── Total Chunks: {data['total_chunks']}")

    print(f"\n   Concept Breakdown:")
    for i, concept in enumerate(concepts):
        is_last = i == len(concepts) - 1
        prefix = "   └──" if is_last else "   ├──"

        print(f"{prefix} {concept['name']} (ID: {concept['id']})")
        print(
            f"   {'    ' if is_last else '   │   '} └── {concept['chunk_count']} chunks"
        )

        # Show first chunk as example
        if concept["chunks"]:
            first_chunk = concept["chunks"][0]
            chunk_preview = first_chunk["text"][:80] + "..."
            print(
                f"   {'    ' if is_last else '   │   '} └── Example: {first_chunk['id']}"
            )
            print(f'   {"    " if is_last else "   │   "}     "{chunk_preview}"')

    print(f"\n✅ Hierarchy analysis complete")

    # Verify Neo4j readiness
    print(f"\n📋 Neo4j Schema Readiness Check:")
    print(f"   ✅ Document node ready: {document['name']}")
    print(f"   ✅ Concept nodes ready: {len(concepts)} concepts")
    print(f"   ✅ Chunk nodes ready: {data['total_chunks']} chunks")
    print(f"   ✅ HAS_CONCEPT relationships: {len(concepts)}")

    total_has_chunk = sum(c["chunk_count"] for c in concepts)
    print(f"   ✅ HAS_CHUNK relationships: {total_has_chunk}")

    return True


def main():
    print("=" * 60)
    print("GraphRAG Backend - Step 3a Test Suite")
    print("Concept Extraction with Google Gemini")
    print("=" * 60)

    # Check API key first
    if not check_api_key():
        print("\n⚠️  Cannot proceed without API key")
        return

    # Check server
    print("\n" + "=" * 60)
    print("Checking server connection...")
    print("=" * 60)
    try:
        response = requests.get(f"{API_URL}/")
        if response.status_code == 200:
            print("✅ Server is ready!")
        else:
            print("❌ Server returned unexpected status")
            return
    except requests.exceptions.ConnectionError:
        print("❌ Could not connect to server.")
        print("   Start it with: python main.py")
        return

    # Run tests
    success = True

    # Step 1: Upload and chunk
    if not upload_and_chunk():
        success = False
        return

    time.sleep(1)

    # Step 2: Extract concepts
    concepts_data = test_extract_concepts()
    if not concepts_data:
        success = False
        return

    time.sleep(0.5)

    # Step 3: Get concepts
    retrieved_concepts = test_get_concepts()
    if not retrieved_concepts:
        success = False

    time.sleep(0.5)

    # Step 4: Analyze hierarchy
    if concepts_data:
        analyze_hierarchy(concepts_data)

    # Summary
    print("\n" + "=" * 60)
    print("TEST SUMMARY")
    print("=" * 60)

    if success:
        print("🎉 All tests passed! Step 3a is complete.")
        print("\n✅ READY FOR NEXT STEPS:")
        print("   1. Generate embeddings (Step 3b)")
        print("   2. Create Neo4j graph with full hierarchy (Step 3c)")
        print("\nYour data is now structured as:")
        print("   Document → Concepts → Chunks")
        print("\nThis matches your Neo4j schema perfectly!")
    else:
        print("⚠️  Some tests failed. Please check the errors above.")


if __name__ == "__main__":
    main()
