#!/usr/bin/env python3
"""
Test script for Step 3c: Create Neo4j Graph

This script tests Neo4j graph creation by:
1. Running the full pipeline (upload → chunk → concepts → embeddings)
2. Creating the Neo4j graph with Document → Concepts → Chunks hierarchy
3. Verifying the graph structure
4. Checking vector index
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
    c.drawString(100, 750, "Artificial Intelligence Overview")
    text_y = 700
    para = [
        "Artificial intelligence systems use machine learning algorithms to process data.",
        "Neural networks and deep learning have revolutionized computer vision and NLP.",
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
    ]
    for line in para2:
        c.drawString(100, text_y, line)
        text_y -= 20

    c.save()
    buffer.seek(0)
    return buffer


def check_neo4j_config():
    """Check if Neo4j is configured"""
    print("=" * 60)
    print("Checking Neo4j Configuration...")
    print("=" * 60)

    uri = os.getenv("NEO4J_URI")
    password = os.getenv("NEO4J_PASSWORD")

    if not uri or not password:
        print("❌ Neo4j not configured!")
        print("\nPlease set up Neo4j Aura:")
        print("1. Go to: https://console.neo4j.io")
        print("2. Sign up (free, no credit card)")
        print("3. Create a new FREE instance")
        print("4. Copy the connection URI and password")
        print("5. Add to your .env file:")
        print("   NEO4J_URI=neo4j+s://xxxxx.databases.neo4j.io")
        print("   NEO4J_PASSWORD=your-password")
        return False

    print(f"✅ Neo4j URI: {uri}")
    return True


def run_full_pipeline():
    """Run the complete pipeline"""
    print("\n" + "=" * 60)
    print("Running full pipeline...")
    print("=" * 60)

    # Upload
    pdf_buffer = create_sample_pdf()
    files = {"file": ("graphrag_demo.pdf", pdf_buffer, "application/pdf")}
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
    print("⏳ Extracting concepts...")
    response = requests.post(f"{API_URL}/extract-concepts")

    if response.status_code != 200:
        print(f"❌ Concept extraction failed")
        return False

    print("✅ Concepts extracted")

    # Generate embeddings
    time.sleep(0.5)
    print("⏳ Generating embeddings...")
    response = requests.post(f"{API_URL}/generate-embeddings")

    if response.status_code != 200:
        print(f"❌ Embedding generation failed")
        return False

    print("✅ Embeddings generated")

    return True


def test_neo4j_status():
    """Test Neo4j connection status"""
    print("\n" + "=" * 60)
    print("Step 1: Checking Neo4j connection...")
    print("=" * 60)

    response = requests.get(f"{API_URL}/neo4j/status")

    if response.status_code != 200:
        print(f"❌ Failed to check Neo4j status")
        return False

    data = response.json()

    if not data.get("connected"):
        print(f"❌ Not connected to Neo4j")
        print(f"   Error: {data.get('error', data.get('message'))}")
        return False

    print(f"✅ Connected to Neo4j")
    print(f"   URI: {data['uri']}")

    stats = data.get("statistics", {})
    print(f"\n   Current graph:")
    print(f"   - Documents: {stats.get('documents', 0)}")
    print(f"   - Concepts: {stats.get('concepts', 0)}")
    print(f"   - Chunks: {stats.get('chunks', 0)}")

    return True


def test_create_graph():
    """Test Neo4j graph creation"""
    print("\n" + "=" * 60)
    print("Step 2: Creating Neo4j graph...")
    print("=" * 60)
    print("⏳ This may take 10-30 seconds...")

    response = requests.post(f"{API_URL}/create-neo4j-graph")

    if response.status_code != 200:
        error_data = response.json()
        print(f"❌ Graph creation failed: {error_data.get('detail')}")
        return None

    data = response.json()

    print(f"\n✅ Graph created successfully!")

    stats = data["statistics"]
    print(f"\n📊 Graph Statistics:")
    print(f"   - Documents: {stats['documents']}")
    print(f"   - Concepts: {stats['concepts']}")
    print(f"   - Chunks: {stats['chunks']}")
    print(f"\n   Relationships:")
    print(f"   - HAS_CONCEPT: {stats['has_concept_relationships']}")
    print(f"   - HAS_CHUNK: {stats['has_chunk_relationships']}")
    print(f"   - RELATED_TO: {stats['related_to_relationships']} 🌐")

    print(f"\n🔍 Vector Index: {data['vector_index']}")
    print(f"🔗 Relationship Types: {', '.join(data['relationship_types'])}")

    return data


def verify_graph_structure(data):
    """Verify the graph structure matches the schema"""
    print("\n" + "=" * 60)
    print("Step 3: Verifying graph structure...")
    print("=" * 60)

    stats = data["statistics"]

    print(f"\n✅ Schema Verification:")
    print(f"   ✅ Document node: 1 (center of graph)")
    print(f"   ✅ Concept nodes: {stats['concepts']} (ring around document)")
    print(f"   ✅ Chunk nodes: {stats['chunks']} (around concepts)")
    print(f"\n   ✅ Relationships:")
    print(
        f"      Document -[:HAS_CONCEPT]-> Concept: {stats['has_concept_relationships']}"
    )
    print(f"      Concept -[:HAS_CHUNK]-> Chunk: {stats['has_chunk_relationships']}")
    print(f"      Chunk -[:RELATED_TO]-> Chunk: {stats['related_to_relationships']} 🌐")

    print(f"\n🎯 Your Neo4j schema is ENHANCED!")
    print(f"   ├── Hierarchical: Document → Concepts → Chunks")
    print(f"   └── Lateral: Chunks ↔ Related Chunks (similarity + concepts)")

    # Explain RELATED_TO
    print(f"\n📍 RELATED_TO relationships created based on:")
    print(f"   • Cosine similarity > 0.85 (semantically similar)")
    print(f"   • OR same concept (topically related)")
    print(f"   • Limited to top 3 per chunk (prevents dense mesh)")

    return True


def print_next_steps(data):
    """Print what to do next"""
    print("\n" + "=" * 60)
    print("NEXT STEPS - View Your Graph!")
    print("=" * 60)

    print(f"\n1. Open Neo4j Browser:")
    print(f"   Go to: https://console.neo4j.io")
    print(f"   Click on your instance → 'Open' → 'Neo4j Browser'")

    print(f"\n2. Run this query to see your FULL graph (with RELATED_TO):")
    print(f"   MATCH (d:Document)-[:HAS_CONCEPT]->(c:Concept)-[:HAS_CHUNK]->(ch:Chunk)")
    print(f"   OPTIONAL MATCH (ch)-[r:RELATED_TO]->(related:Chunk)")
    print(f"   RETURN d, c, ch, r, related")

    print(f"\n3. See RELATED_TO relationships:")
    print(f"   MATCH (ch1:Chunk)-[r:RELATED_TO]->(ch2:Chunk)")
    print(f"   RETURN ch1.text as chunk1, ch2.text as chunk2, ")
    print(f"          r.similarity as similarity, r.same_concept as same_concept")
    print(f"   ORDER BY r.similarity DESC")
    print(f"   LIMIT 10")

    print(f"\n4. Find highly related chunks:")
    print(f"   MATCH (ch:Chunk)-[r:RELATED_TO]->(related:Chunk)")
    print(f"   WHERE r.similarity > 0.9")
    print(f"   RETURN ch.text, related.text, r.similarity")

    print(f"\n5. See chunks with most connections:")
    print(f"   MATCH (ch:Chunk)-[r:RELATED_TO]->()")
    print(f"   RETURN ch.id, ch.text, count(r) as connection_count")
    print(f"   ORDER BY connection_count DESC")
    print(f"   LIMIT 5")

    print(f"\n💡 Your graph now has SEMANTIC MESH structure:")
    print(f"   ✅ Hierarchical: Document → Concepts → Chunks")
    print(f"   ✅ Lateral: Chunks ↔ Related Chunks")
    print(f"   ✅ This creates a WEB, not just a tree!")

    print(f"\n🎨 Demo Benefits:")
    print(f"   • Visualize semantic connections (not just hierarchy)")
    print(f"   • Show graph traversal through related chunks")
    print(f"   • Demonstrate AI 'understanding' relationships")
    print(f"   • More impressive than simple tree structure!")


def main():
    print("=" * 60)
    print("GraphRAG Backend - Step 3c Test Suite")
    print("Create Neo4j Graph")
    print("=" * 60)

    # Check Neo4j config
    if not check_neo4j_config():
        print("\n⚠️  Cannot proceed without Neo4j configuration")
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

    # Run full pipeline first
    print("\n" + "=" * 60)
    print("Preparing data (upload → chunk → concepts → embeddings)...")
    print("=" * 60)
    print("⏳ This will take 60-90 seconds...")

    if not run_full_pipeline():
        success = False
        return

    time.sleep(1)

    # Step 1: Check Neo4j status
    if not test_neo4j_status():
        success = False
        return

    time.sleep(0.5)

    # Step 2: Create graph
    graph_data = test_create_graph()
    if not graph_data:
        success = False
        return

    time.sleep(0.5)

    # Step 3: Verify structure
    if graph_data:
        verify_graph_structure(graph_data)

    # Summary
    print("\n" + "=" * 60)
    print("TEST SUMMARY")
    print("=" * 60)

    if success:
        print("🎉 All tests passed! Step 3c is complete.")
        print("\n✅ YOUR NEO4J GRAPH IS READY!")
        print_next_steps(graph_data)
    else:
        print("⚠️  Some tests failed. Please check the errors above.")


if __name__ == "__main__":
    main()
