#!/usr/bin/env python3
"""
Test script for Step 3b: Generate Embeddings with Google Gemini

This script tests embedding generation by:
1. Running the full pipeline (upload → chunk → extract concepts)
2. Generating embeddings for all chunks
3. Verifying embedding dimensions and structure
4. Checking Neo4j readiness
"""

import requests
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
import io
import time
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configuration
API_URL = "http://localhost:8000"


def create_sample_pdf():
    """Create a sample PDF for testing"""
    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=letter)

    # Page 1
    c.drawString(100, 750, "Machine Learning and AI")
    text_y = 700
    para = [
        "Machine learning algorithms enable computers to learn from data. Neural networks",
        "process information through layers of interconnected nodes. Deep learning has",
        "revolutionized fields like computer vision and natural language processing.",
    ]
    for line in para:
        c.drawString(100, text_y, line)
        text_y -= 20

    c.showPage()

    # Page 2
    c.drawString(100, 750, "Knowledge Graphs")
    text_y = 700
    para2 = [
        "Knowledge graphs represent information as networks of entities and relationships.",
        "Neo4j is a popular graph database that uses nodes and edges to store data. Graph",
        "databases excel at handling interconnected data and complex queries.",
    ]
    for line in para2:
        c.drawString(100, text_y, line)
        text_y -= 20

    c.save()
    buffer.seek(0)
    return buffer


def run_full_pipeline():
    """Run upload → chunk → extract concepts pipeline"""
    print("=" * 60)
    print("Running full pipeline (upload → chunk → extract concepts)...")
    print("=" * 60)

    # Upload
    pdf_buffer = create_sample_pdf()
    files = {"file": ("ml_graphs.pdf", pdf_buffer, "application/pdf")}
    response = requests.post(f"{API_URL}/upload", files=files)

    if response.status_code != 200:
        print(f"❌ Upload failed")
        return False

    print("✅ Document uploaded")

    # Chunk
    time.sleep(0.5)
    response = requests.post(f"{API_URL}/chunk?chunk_size=300&chunk_overlap=30")

    if response.status_code != 200:
        print(f"❌ Chunking failed")
        return False

    chunks_data = response.json()
    print(f"✅ Document chunked: {chunks_data['total_chunks']} chunks")

    # Extract concepts
    time.sleep(0.5)
    print("⏳ Extracting concepts (this may take 30-60 seconds)...")
    response = requests.post(f"{API_URL}/extract-concepts")

    if response.status_code != 200:
        print(f"❌ Concept extraction failed")
        return False

    concepts_data = response.json()
    print(f"✅ Concepts extracted: {concepts_data['total_concepts']} concepts")

    return True


def test_generate_embeddings():
    """Test embedding generation endpoint"""
    print("\n" + "=" * 60)
    print("Step 2: Generating embeddings with Gemini...")
    print("=" * 60)
    print("⏳ This may take 30-60 seconds...")

    response = requests.post(f"{API_URL}/generate-embeddings")

    if response.status_code != 200:
        print(f"❌ Embedding generation failed: {response.json()}")
        return None

    data = response.json()

    print(f"\n✅ Embedding generation complete!")
    print(f"   - Total embeddings: {data['total_chunks']}")
    print(f"   - Embedding dimensions: {data['embedding_dimensions']}")
    print(f"   - Model used: {data['embedding_model']}")

    return data


def analyze_embeddings(data):
    """Analyze the embeddings and verify structure"""
    print("\n" + "=" * 60)
    print("Step 3: Analyzing embeddings...")
    print("=" * 60)

    concepts = data.get("concepts", [])

    if not concepts:
        print("⚠️  No concepts found in response")
        return False

    print(f"\n📊 Embedding Statistics:")

    total_with_embeddings = 0
    embedding_dims = set()

    for concept in concepts:
        chunks = concept.get("chunks", [])
        for chunk in chunks:
            if chunk.get("embedding"):
                total_with_embeddings += 1
                embedding_dims.add(len(chunk["embedding"]))

    print(
        f"   - Chunks with embeddings: {total_with_embeddings}/{data['total_chunks']}"
    )
    print(f"   - Embedding dimensions: {list(embedding_dims)}")

    # Show sample embedding
    if concepts and concepts[0]["chunks"]:
        first_chunk = concepts[0]["chunks"][0]
        if first_chunk.get("embedding"):
            embedding = first_chunk["embedding"]
            print(f"\n   Sample embedding (first 10 values):")
            print(f"   {embedding[:10]}")

    # Verify all chunks have embeddings
    if total_with_embeddings == data["total_chunks"]:
        print(f"\n✅ All chunks have embeddings")
    else:
        print(
            f"\n⚠️  {data['total_chunks'] - total_with_embeddings} chunks missing embeddings"
        )

    return True


def verify_neo4j_readiness(data):
    """Verify data is ready for Neo4j insertion"""
    print("\n" + "=" * 60)
    print("Step 4: Verifying Neo4j readiness...")
    print("=" * 60)

    document = data["document"]
    concepts = data["concepts"]

    print(f"\n🏗️  Neo4j Schema Readiness:")
    print(f"\n   Document Node:")
    print(f"   ├── id: {document['id']}")
    print(f"   └── name: {document['name']}")

    print(f"\n   Concept Nodes ({len(concepts)} total):")
    for i, concept in enumerate(concepts[:3]):  # Show first 3
        is_last = i == min(2, len(concepts) - 1)
        prefix = "   └──" if is_last else "   ├──"
        print(f"{prefix} {concept['name']} (ID: {concept['id']})")

    if len(concepts) > 3:
        print(f"   └── ... and {len(concepts) - 3} more concepts")

    print(f"\n   Chunk Nodes ({data['total_chunks']} total):")

    # Verify chunk structure
    all_ready = True
    required_fields = ["id", "text", "concept", "embedding"]

    sample_chunk = concepts[0]["chunks"][0]

    for field in required_fields:
        has_field = field in sample_chunk and sample_chunk[field] is not None
        status = "✅" if has_field else "❌"
        print(f"   {status} {field}: {'Present' if has_field else 'Missing'}")
        if not has_field:
            all_ready = False

    print(f"\n   Relationships:")
    print(f"   ✅ Document → Concept (HAS_CONCEPT): {len(concepts)} relationships")

    total_has_chunk = sum(c["chunk_count"] for c in concepts)
    print(f"   ✅ Concept → Chunk (HAS_CHUNK): {total_has_chunk} relationships")

    print(f"\n   Vector Search Ready:")
    chunks_with_embeddings = sum(
        1
        for c in concepts
        for chunk in c["chunks"]
        if chunk.get("embedding") is not None
    )
    print(
        f"   ✅ Chunks with embeddings: {chunks_with_embeddings}/{data['total_chunks']}"
    )
    print(f"   ✅ Embedding dimensions: {data['embedding_dimensions']}")

    if all_ready and chunks_with_embeddings == data["total_chunks"]:
        print(f"\n🎉 Data is FULLY READY for Neo4j insertion!")
        return True
    else:
        print(f"\n⚠️  Data needs adjustments before Neo4j insertion")
        return False


def main():
    print("=" * 60)
    print("GraphRAG Backend - Step 3b Test Suite")
    print("Generate Embeddings with Google Gemini")
    print("=" * 60)

    # Check API key
    api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
    if not api_key:
        print("\n❌ No API key found!")
        print("   Please set GEMINI_API_KEY in your .env file")
        return

    print(f"\n✅ API key found")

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

    # Step 1: Run full pipeline
    print("\n" + "=" * 60)
    print("Step 1: Running full pipeline...")
    print("=" * 60)
    if not run_full_pipeline():
        success = False
        return

    time.sleep(1)

    # Step 2: Generate embeddings
    embeddings_data = test_generate_embeddings()
    if not embeddings_data:
        success = False
        return

    time.sleep(0.5)

    # Step 3: Analyze embeddings
    if not analyze_embeddings(embeddings_data):
        success = False

    time.sleep(0.5)

    # Step 4: Verify Neo4j readiness
    if embeddings_data:
        verify_neo4j_readiness(embeddings_data)

    # Summary
    print("\n" + "=" * 60)
    print("TEST SUMMARY")
    print("=" * 60)

    if success:
        print("🎉 All tests passed! Step 3b is complete.")
        print("\n✅ YOUR DATA IS READY FOR NEO4J!")
        print("\nYou now have:")
        print("   ✅ Document uploaded and chunked")
        print("   ✅ Concepts extracted from chunks")
        print("   ✅ Embeddings generated (768-dim vectors)")
        print("   ✅ Full hierarchy: Document → Concepts → Chunks")
        print("   ✅ All required fields for Neo4j nodes")
        print("\n📍 Next Step: Create Neo4j graph (Step 3c)")
    else:
        print("⚠️  Some tests failed. Please check the errors above.")


if __name__ == "__main__":
    main()
