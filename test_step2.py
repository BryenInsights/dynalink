#!/usr/bin/env python3
"""
Test script for Step 2: Text Chunking with LangChain

This script tests the chunking functionality by:
1. Uploading a sample document (from Step 1)
2. Chunking the document using LangChain
3. Verifying chunk quality and metadata
4. Testing chunk retrieval endpoints
"""

import requests
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
import io
import time

# Configuration
API_URL = "http://localhost:8000"


def create_sample_pdf():
    """Create a sample PDF with multiple paragraphs for testing chunking"""
    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=letter)

    # Page 1: Introduction to AI
    c.drawString(100, 750, "Introduction to Artificial Intelligence")
    c.drawString(100, 720, "")

    # Paragraph 1
    text_y = 700
    para1 = [
        "Artificial intelligence (AI) is transforming how we interact with technology.",
        "Machine learning algorithms enable computers to learn from data without explicit",
        "programming. These systems can recognize patterns, make predictions, and improve",
        "their performance over time through experience.",
    ]
    for line in para1:
        c.drawString(100, text_y, line)
        text_y -= 20

    text_y -= 10
    # Paragraph 2
    para2 = [
        "Neural networks are a key component of modern AI systems. Inspired by the human",
        "brain, these networks consist of interconnected nodes that process information in",
        "layers. Deep learning, which uses multiple layers of neural networks, has achieved",
        "remarkable success in tasks like image recognition and natural language processing.",
    ]
    for line in para2:
        c.drawString(100, text_y, line)
        text_y -= 20

    text_y -= 10
    # Paragraph 3
    para3 = [
        "Natural language processing (NLP) enables computers to understand and generate",
        "human language. Applications include chatbots, translation services, and sentiment",
        "analysis. Large language models like GPT have demonstrated impressive capabilities",
        "in generating coherent and contextually relevant text.",
    ]
    for line in para3:
        c.drawString(100, text_y, line)
        text_y -= 20

    c.showPage()

    # Page 2: Graph Databases and RAG
    c.drawString(100, 750, "Graph Databases and Retrieval Augmented Generation")
    c.drawString(100, 720, "")

    text_y = 700
    para4 = [
        "Graph databases store data as nodes and relationships, making them ideal for",
        "representing complex interconnected information. Neo4j is a popular graph database",
        "that uses the Cypher query language. Knowledge graphs built with graph databases",
        "can capture semantic relationships between entities in a domain.",
    ]
    for line in para4:
        c.drawString(100, text_y, line)
        text_y -= 20

    text_y -= 10
    para5 = [
        "Retrieval Augmented Generation (RAG) combines information retrieval with text",
        "generation. This approach helps language models provide more accurate and factual",
        "responses by grounding them in retrieved documents. RAG systems typically use",
        "vector embeddings to find relevant information from a knowledge base.",
    ]
    for line in para5:
        c.drawString(100, text_y, line)
        text_y -= 20

    text_y -= 10
    para6 = [
        "GraphRAG extends RAG by using graph structures to represent and traverse",
        "knowledge. This enables more sophisticated retrieval strategies that consider",
        "relationships between concepts. The combination of graph databases and embeddings",
        "creates a powerful system for question answering over complex documents.",
    ]
    for line in para6:
        c.drawString(100, text_y, line)
        text_y -= 20

    c.save()
    buffer.seek(0)
    return buffer


def upload_document():
    """Upload the sample document"""
    print("=" * 60)
    print("Step 1: Uploading sample document...")
    print("=" * 60)

    pdf_buffer = create_sample_pdf()
    files = {"file": ("ai_graphrag_document.pdf", pdf_buffer, "application/pdf")}
    response = requests.post(f"{API_URL}/upload", files=files)

    if response.status_code == 200:
        data = response.json()
        print(f"✅ Document uploaded successfully")
        print(f"   - Filename: {data['filename']}")
        print(f"   - Pages: {data['page_count']}")
        print(f"   - Words: {data['total_words']}")
        print(f"   - Characters: {data['total_characters']}")
        return True
    else:
        print(f"❌ Upload failed: {response.json()}")
        return False


def test_chunking(chunk_size=500, chunk_overlap=50):
    """Test the document chunking endpoint"""
    print("\n" + "=" * 60)
    print(f"Step 2: Chunking document (size={chunk_size}, overlap={chunk_overlap})...")
    print("=" * 60)

    response = requests.post(
        f"{API_URL}/chunk",
        params={"chunk_size": chunk_size, "chunk_overlap": chunk_overlap},
    )

    if response.status_code == 200:
        data = response.json()
        print(f"✅ Document chunked successfully!")
        print(f"   - Document ID: {data['document_id']}")
        print(f"   - Total chunks: {data['total_chunks']}")
        print(f"   - Chunk size: {data['chunk_size']} chars")
        print(f"   - Chunk overlap: {data['chunk_overlap']} chars")

        # Display first 3 chunks
        print(f"\n📄 First 3 chunks preview:")
        for i, chunk in enumerate(data["chunks"][:3]):
            print(f"\n   Chunk {i + 1} ({chunk['id']}):")
            print(f"   - Position: {chunk['position']}")
            print(f"   - Words: {chunk['word_count']}")
            print(f"   - Characters: {chunk['char_count']}")
            print(f"   - Text preview: {chunk['text'][:100]}...")

        return data
    else:
        print(f"❌ Chunking failed: {response.json()}")
        return None


def test_chunks_status():
    """Test the chunks status endpoint"""
    print("\n" + "=" * 60)
    print("Step 3: Checking chunks status...")
    print("=" * 60)

    response = requests.get(f"{API_URL}/chunks/status")

    if response.status_code == 200:
        data = response.json()
        print(f"✅ Chunks status retrieved")
        print(f"   - Chunked: {data['chunked']}")
        if data["chunked"]:
            print(f"   - Document ID: {data['document_id']}")
            print(f"   - Total chunks: {data['total_chunks']}")
        return True
    else:
        print(f"❌ Status check failed: {response.json()}")
        return False


def test_get_all_chunks():
    """Test retrieving all chunks"""
    print("\n" + "=" * 60)
    print("Step 4: Retrieving all chunks...")
    print("=" * 60)

    response = requests.get(f"{API_URL}/chunks")

    if response.status_code == 200:
        data = response.json()
        print(f"✅ All chunks retrieved")
        print(f"   - Document ID: {data['document_id']}")
        print(f"   - Total chunks: {data['total_chunks']}")

        # Analyze chunk quality
        chunks = data["chunks"]
        avg_words = sum(c["word_count"] for c in chunks) / len(chunks)
        avg_chars = sum(c["char_count"] for c in chunks) / len(chunks)

        print(f"\n📊 Chunk Statistics:")
        print(f"   - Average words per chunk: {avg_words:.1f}")
        print(f"   - Average chars per chunk: {avg_chars:.1f}")
        print(f"   - Smallest chunk: {min(c['char_count'] for c in chunks)} chars")
        print(f"   - Largest chunk: {max(c['char_count'] for c in chunks)} chars")

        return data
    else:
        print(f"❌ Failed to retrieve chunks: {response.json()}")
        return None


def test_get_chunk_by_id(chunk_id="chunk_1"):
    """Test retrieving a specific chunk"""
    print("\n" + "=" * 60)
    print(f"Step 5: Retrieving specific chunk ({chunk_id})...")
    print("=" * 60)

    response = requests.get(f"{API_URL}/chunks/{chunk_id}")

    if response.status_code == 200:
        chunk = response.json()
        print(f"✅ Chunk retrieved successfully")
        print(f"   - ID: {chunk['id']}")
        print(f"   - Position: {chunk['position']}")
        print(f"   - Words: {chunk['word_count']}")
        print(f"   - Characters: {chunk['char_count']}")
        print(f"\n   Full text:")
        print(f"   {chunk['text']}")
        return chunk
    else:
        print(f"❌ Failed to retrieve chunk: {response.json()}")
        return None


def test_chunk_quality(chunks_data):
    """Analyze the quality of chunks"""
    print("\n" + "=" * 60)
    print("Step 6: Analyzing chunk quality...")
    print("=" * 60)

    chunks = chunks_data["chunks"]

    # Check for mid-sentence splits (heuristic: doesn't end with punctuation)
    bad_splits = []
    for chunk in chunks[:-1]:  # Exclude last chunk
        text = chunk["text"].strip()
        if not text[-1] in ".!?":
            bad_splits.append(chunk["id"])

    if bad_splits:
        print(f"⚠️  Found {len(bad_splits)} chunks with potential mid-sentence splits")
        print(f"   Chunk IDs: {', '.join(bad_splits[:5])}")
    else:
        print(f"✅ All chunks end at sentence boundaries")

    # Check for empty or very small chunks
    small_chunks = [c for c in chunks if c["word_count"] < 10]
    if small_chunks:
        print(f"⚠️  Found {len(small_chunks)} very small chunks (< 10 words)")
    else:
        print(f"✅ No unusually small chunks detected")

    # Check overlap (compare last words of chunk N with first words of chunk N+1)
    print(f"\n📋 Checking chunk overlap...")
    has_overlap = False
    for i in range(len(chunks) - 1):
        current_end = chunks[i]["text"][-50:]
        next_start = chunks[i + 1]["text"][:50]

        # Simple overlap check
        overlap_words = set(current_end.split()) & set(next_start.split())
        if len(overlap_words) > 2:
            has_overlap = True
            break

    if has_overlap:
        print(f"✅ Chunks have overlap for context preservation")
    else:
        print(f"⚠️  No overlap detected between chunks")

    return True


def main():
    print("=" * 60)
    print("GraphRAG Backend - Step 2 Test Suite")
    print("Text Chunking with LangChain")
    print("=" * 60)

    # Check server
    print("\nChecking server connection...")
    try:
        response = requests.get(f"{API_URL}/")
        if response.status_code == 200:
            print("✅ Server is ready!\n")
        else:
            print("❌ Server returned unexpected status")
            return
    except requests.exceptions.ConnectionError:
        print("❌ Could not connect to server.")
        print("   Start it with: python main.py")
        return

    # Run tests
    success = True

    # Step 1: Upload document
    if not upload_document():
        success = False
        return

    time.sleep(0.5)

    # Step 2: Chunk document
    chunks_data = test_chunking(chunk_size=500, chunk_overlap=50)
    if not chunks_data:
        success = False
        return

    time.sleep(0.5)

    # Step 3: Check status
    if not test_chunks_status():
        success = False

    time.sleep(0.5)

    # Step 4: Get all chunks
    all_chunks_data = test_get_all_chunks()
    if not all_chunks_data:
        success = False

    time.sleep(0.5)

    # Step 5: Get specific chunk
    if not test_get_chunk_by_id("chunk_1"):
        success = False

    time.sleep(0.5)

    # Step 6: Analyze quality
    if all_chunks_data:
        test_chunk_quality(all_chunks_data)

    # Summary
    print("\n" + "=" * 60)
    print("TEST SUMMARY")
    print("=" * 60)

    if success:
        print("🎉 All tests passed! Step 2 is complete.")
        print("\n✅ READY TO PROCEED TO STEP 3")
        print("\nNext steps:")
        print("1. Extract concepts from chunks using Google Gemini")
        print("2. Generate embeddings using Google Embeddings API")
        print("3. Create Neo4j graph with Document → Concept → Chunk hierarchy")
    else:
        print("⚠️  Some tests failed. Please check the errors above.")


if __name__ == "__main__":
    main()
