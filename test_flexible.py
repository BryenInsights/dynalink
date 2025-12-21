#!/usr/bin/env python3
"""
Test script for Query Endpoint - Flexible API URL

This script tests the query functionality and supports:
- Local backend: http://localhost:8000
- Local backend (alt port): http://localhost:8001
- Scalingo backend: https://your-app.scalingo.io

Usage:
    # Test local backend (default)
    python test_query_flexible.py

    # Test local backend on port 8001
    API_URL=http://localhost:8001 python test_query_flexible.py

    # Test Scalingo backend
    API_URL=https://your-app.scalingo.io python test_query_flexible.py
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

# Configuration - Get from environment or use default
API_URL = os.getenv("API_URL", "http://localhost:8000")

print(f"🔧 Using API URL: {API_URL}")


def create_sample_pdf():
    """Create a sample PDF for testing"""
    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesize=letter)

    # Page 1
    c.drawString(100, 750, "Artificial Intelligence Overview")
    text_y = 700
    para = [
        "Artificial intelligence systems use machine learning algorithms to process data.",
        "Neural networks and deep learning have revolutionized computer vision and NLP.",
        "Large language models can understand and generate human-like text responses.",
    ]
    for line in para:
        c.drawString(100, text_y, line)
        text_y -= 20

    c.showPage()

    # Page 2
    c.drawString(100, 750, "Graph Database Technology")
    text_y = 700
    para2 = [
        "Graph databases like Neo4j store data as interconnected nodes and relationships.",
        "Knowledge graphs enable semantic search and complex query capabilities.",
        "Vector embeddings allow for similarity-based retrieval of information.",
    ]
    for line in para2:
        c.drawString(100, text_y, line)
        text_y -= 20

    c.save()
    buffer.seek(0)
    return buffer


def check_server():
    """Check if server is reachable"""
    print("\n" + "=" * 60)
    print("Checking server connection...")
    print("=" * 60)
    try:
        response = requests.get(f"{API_URL}/", timeout=5)
        if response.status_code == 200:
            print(f"✅ Server is ready at {API_URL}")
            return True
        else:
            print(f"⚠️  Server returned status {response.status_code}")
            return False
    except requests.exceptions.ConnectionError:
        print(f"❌ Could not connect to {API_URL}")
        print("\n💡 Troubleshooting:")
        if "localhost" in API_URL:
            print("   - Is your local server running?")
            print("   - Start it with: python main.py")
        else:
            print("   - Is the URL correct?")
            print("   - Is the server deployed and running?")
        return False
    except requests.exceptions.Timeout:
        print(f"⏱️  Connection to {API_URL} timed out")
        return False


def check_graph_exists():
    """Check if a graph already exists in Neo4j"""
    print("\n" + "=" * 60)
    print("Checking for existing graph data...")
    print("=" * 60)

    try:
        response = requests.get(f"{API_URL}/neo4j/status", timeout=5)
        if response.status_code == 200:
            data = response.json()
            if data.get("connected"):
                stats = data.get("statistics", {})
                chunks = stats.get("chunks", 0)

                if chunks > 0:
                    print(f"✅ Found existing graph with {chunks} chunks")
                    print(f"   - Documents: {stats.get('documents', 0)}")
                    print(f"   - Concepts: {stats.get('concepts', 0)}")
                    print(f"   - Chunks: {chunks}")
                    return True
                else:
                    print(f"⚠️  Graph is empty - need to run pipeline first")
                    return False
            else:
                print(f"⚠️  Neo4j not connected")
                return False
        else:
            print(f"⚠️  Could not check Neo4j status")
            return False
    except Exception as e:
        print(f"⚠️  Error checking graph: {e}")
        return False


def run_full_pipeline():
    """Run the complete pipeline"""
    print("\n" + "=" * 60)
    print("Running full pipeline...")
    print("=" * 60)
    print("⏳ This will take 2-3 minutes...")

    # Upload
    pdf_buffer = create_sample_pdf()
    files = {"file": ("ai_graph_demo.pdf", pdf_buffer, "application/pdf")}
    response = requests.post(f"{API_URL}/upload", files=files)

    if response.status_code != 200:
        print(f"❌ Upload failed")
        return False

    print("✅ Document uploaded")

    # Chunk
    time.sleep(0.5)
    response = requests.post(f"{API_URL}/chunk?chunk_size=250&chunk_overlap=25")

    if response.status_code != 200:
        print(f"❌ Chunking failed")
        return False

    print("✅ Document chunked")

    # Extract concepts
    time.sleep(0.5)
    print("⏳ Extracting concepts (30-60 seconds)...")
    response = requests.post(f"{API_URL}/extract-concepts")

    if response.status_code != 200:
        print(f"❌ Concept extraction failed")
        return False

    print("✅ Concepts extracted")

    # Generate embeddings
    time.sleep(0.5)
    print("⏳ Generating embeddings (30-60 seconds)...")
    response = requests.post(f"{API_URL}/generate-embeddings")

    if response.status_code != 200:
        print(f"❌ Embedding generation failed")
        return False

    print("✅ Embeddings generated")

    # Create graph
    time.sleep(0.5)
    print("⏳ Creating Neo4j graph...")
    response = requests.post(f"{API_URL}/create-neo4j-graph")

    if response.status_code != 200:
        print(f"❌ Graph creation failed")
        return False

    print("✅ Graph created")

    return True


def test_query(question: str, top_k: int = 5):
    """Test a query against the knowledge graph"""
    print("\n" + "=" * 60)
    print(f"Query: '{question}'")
    print("=" * 60)
    print("⏳ Searching...")

    try:
        response = requests.post(
            f"{API_URL}/query",
            params={"question": question, "top_k": top_k},
            timeout=30,
        )

        if response.status_code != 200:
            print(f"❌ Query failed: {response.json()}")
            return None

        data = response.json()

        print(f"\n✅ Query complete!")
        print(f"\n📊 Results:")
        print(f"   - Chunks found: {data['statistics']['total_results']}")
        print(f"   - Average similarity: {data['statistics']['avg_similarity']:.3f}")
        print(f"   - Concepts involved: {data['statistics']['concepts_found']}")

        print(f"\n🎯 Top Results:")
        for i, chunk in enumerate(data["results"]["chunks"][:3]):  # Show top 3
            print(f"\n   Result {i + 1}:")
            print(f"   ├─ Concept: {chunk['concept_name']}")
            print(f"   ├─ Similarity: {chunk['similarity_score']:.3f}")
            print(f"   ├─ Text: {chunk['chunk_text'][:100]}...")
            if chunk["related_chunks"]:
                print(f"   └─ Related chunks: {len(chunk['related_chunks'])} connected")

        print(f"\n🗺️  Traversal Paths:")
        for i, path in enumerate(data["results"]["traversal_paths"][:3]):
            print(f"\n   Path {i + 1} (score: {path['score']:.3f}):")
            for step in path["path"]:
                print(f"   → {step['type']}: {step['id']}")

        return data

    except requests.exceptions.Timeout:
        print("❌ Query timed out (>30 seconds)")
        return None
    except Exception as e:
        print(f"❌ Query error: {e}")
        return None


def main():
    print("=" * 60)
    print("GraphRAG Backend - Query Test Suite")
    print("Vector Similarity Search")
    print("=" * 60)

    # Check server
    if not check_server():
        print("\n❌ Cannot proceed without server connection")
        return

    # Check if graph exists
    has_graph = check_graph_exists()

    if not has_graph:
        print("\n📝 Graph data not found. Need to run pipeline.")
        response = input("\n⚠️  Run full pipeline? This takes 2-3 minutes (y/n): ")

        if response.lower() != "y":
            print("\n❌ Cannot test queries without graph data.")
            print("\n💡 Options:")
            print("   1. Run this script with 'y' to create graph")
            print("   2. Run test_step3c.py to create graph separately")
            print("   3. Use existing Scalingo backend with graph already created")
            return

        if not run_full_pipeline():
            print("\n❌ Pipeline failed. Cannot test queries.")
            return

        time.sleep(2)

    # Test different types of queries
    test_queries = [
        "What is artificial intelligence?",
        "Tell me about graph databases",
        "How do neural networks work?",
        "What are vector embeddings?",
    ]

    print("\n" + "=" * 60)
    print("Testing Queries")
    print("=" * 60)

    results = []
    for query in test_queries:
        time.sleep(1)
        result = test_query(query, top_k=3)
        results.append((query, result is not None))

    # Summary
    print("\n" + "=" * 60)
    print("TEST SUMMARY")
    print("=" * 60)

    for query, success in results:
        status = "✅" if success else "❌"
        print(f"{status} {query}")

    all_passed = all(success for _, success in results)
    if all_passed:
        print("\n🎉 All query tests passed!")
        print(f"\n✅ YOUR QUERY SYSTEM IS WORKING ON {API_URL}!")
        print("\n📝 How it works:")
        print("   1. User asks a question")
        print("   2. Question is embedded with Gemini")
        print("   3. Vector search finds similar chunks")
        print("   4. Returns chunks with traversal paths")
        print("   5. Frontend can animate the path!")

        print("\n💡 Next steps:")
        if "localhost" in API_URL:
            print("   - Deploy to Scalingo: git push scalingo main")
            print("   - Update frontend to use new /query endpoint")
        else:
            print("   - Update frontend to use /query endpoint")
            print("   - Test from frontend UI")
    else:
        print("\n⚠️  Some tests failed. Please check the errors above.")


if __name__ == "__main__":
    main()
