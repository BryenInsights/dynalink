from fastapi import (
    FastAPI,
    File,
    UploadFile,
    HTTPException,
    WebSocket,
    WebSocketDisconnect,
)
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import PyPDF2
import io
import os
import time
from datetime import datetime
from typing import Dict, Any, List, Optional
from langchain_text_splitters import RecursiveCharacterTextSplitter
from google import genai
from dotenv import load_dotenv
from neo4j import GraphDatabase
import asyncio

# Load environment variables from .env file
load_dotenv()

app = FastAPI(title="GraphRAG Document Q&A Backend")

# Initialize Google GenAI client (API key from environment or .env file)
gemini_api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
gemini_client = None

if gemini_api_key:
    try:
        gemini_client = genai.Client(api_key=gemini_api_key)
        print("Ã¢Å“â€¦ Google Gemini API client initialized successfully")
    except Exception as e:
        print(f"Ã¢Å¡Â Ã¯Â¸Â  Warning: Could not initialize Gemini client: {e}")
else:
    print("Ã¢Å¡Â Ã¯Â¸Â  Warning: GEMINI_API_KEY not set in environment or .env file.")
    print("    Concept extraction will not work.")

# Initialize Neo4j driver
neo4j_uri = os.getenv("NEO4J_URI")
neo4j_username = os.getenv("NEO4J_USERNAME", "neo4j")
neo4j_password = os.getenv("NEO4J_PASSWORD")
neo4j_driver = None

if neo4j_uri and neo4j_password:
    try:
        neo4j_driver = GraphDatabase.driver(
            neo4j_uri, auth=(neo4j_username, neo4j_password)
        )
        # Test connection
        neo4j_driver.verify_connectivity()
        print("Ã¢Å“â€¦ Neo4j driver initialized successfully")
        print(f"   Connected to: {neo4j_uri}")
    except Exception as e:
        print(f"Ã¢Å¡Â Ã¯Â¸Â  Warning: Could not initialize Neo4j driver: {e}")
        print("    Graph creation will not work.")
else:
    print("Ã¢Å¡Â Ã¯Â¸Â  Warning: NEO4J_URI or NEO4J_PASSWORD not set.")
    print("    Set these in your .env file to enable Neo4j graph creation.")

# CORS middleware for frontend communication
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Hackathon mode - allow all origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Store the last uploaded document in memory (hackathon simplification)
document_store = {
    "text": None,
    "filename": None,
    "upload_time": None,
    "page_count": None,
}

# Store chunks in memory
chunks_store = {
    "document_id": None,
    "chunks": [],
    "chunk_time": None,
    "total_chunks": 0,
}

# Store WebSocket connections
websocket_connections: Dict[str, WebSocket] = {}


@app.get("/")
async def root():
    """Health check endpoint"""
    return {
        "status": "online",
        "service": "GraphRAG Backend",
        "document_loaded": document_store["filename"] is not None,
    }


@app.post("/upload")
async def upload_document(file: UploadFile = File(...)) -> Dict[str, Any]:
    """
    Upload a PDF document and extract its text.

    Args:
        file: PDF file upload

    Returns:
        JSON with extracted text and metadata
    """
    # Validate file type
    if not file.filename.endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported")

    try:
        # Read the uploaded file
        contents = await file.read()
        pdf_file = io.BytesIO(contents)

        # Extract text from PDF
        pdf_reader = PyPDF2.PdfReader(pdf_file)
        page_count = len(pdf_reader.pages)

        # Extract text from all pages
        extracted_text = []
        for page_num, page in enumerate(pdf_reader.pages):
            text = page.extract_text()
            if text.strip():  # Only add non-empty pages
                extracted_text.append({"page": page_num + 1, "text": text.strip()})

        # Combine all text
        full_text = "\n\n".join([page["text"] for page in extracted_text])

        # Generate document ID from filename
        document_id = file.filename.replace(".pdf", "").replace(" ", "_").lower()

        # Store in memory
        document_store["text"] = full_text
        document_store["filename"] = file.filename
        document_store["upload_time"] = datetime.now().isoformat()
        document_store["page_count"] = page_count

        # Return response
        return {
            "success": True,
            "document_id": document_id,
            "filename": file.filename,
            "page_count": page_count,
            "total_characters": len(full_text),
            "total_words": len(full_text.split()),
            "upload_time": document_store["upload_time"],
            "preview": full_text[:500] + "..." if len(full_text) > 500 else full_text,
            "message": "Document uploaded and text extracted successfully",
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing PDF: {str(e)}")


@app.get("/document/status")
async def document_status():
    """Get the status of the currently loaded document"""
    if document_store["filename"] is None:
        return {"loaded": False, "message": "No document loaded"}

    return {
        "loaded": True,
        "filename": document_store["filename"],
        "upload_time": document_store["upload_time"],
        "page_count": document_store["page_count"],
        "character_count": len(document_store["text"]) if document_store["text"] else 0,
    }


@app.get("/document/text")
async def get_document_text():
    """Get the full extracted text of the loaded document"""
    if document_store["text"] is None:
        raise HTTPException(status_code=404, detail="No document loaded")

    return {"filename": document_store["filename"], "text": document_store["text"]}


@app.post("/chunk")
async def chunk_document(
    chunk_size: int = 500, chunk_overlap: int = 50
) -> Dict[str, Any]:
    """
    Chunk the loaded document using LangChain's RecursiveCharacterTextSplitter.

    Args:
        chunk_size: Target size for each chunk (in characters, ~125 tokens)
        chunk_overlap: Overlap between chunks to preserve context

    Returns:
        JSON with chunks and metadata
    """
    if document_store["text"] is None:
        raise HTTPException(
            status_code=404,
            detail="No document loaded. Please upload a document first.",
        )

    try:
        # Initialize the text splitter
        text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            length_function=len,
            separators=["\n\n", "\n", ". ", " ", ""],  # Hierarchical splitting
            is_separator_regex=False,
        )

        # Split the text
        text_chunks = text_splitter.split_text(document_store["text"])

        # Create structured chunks with metadata
        chunks = []
        for idx, chunk_text in enumerate(text_chunks):
            chunk = {
                "id": f"chunk_{idx + 1}",
                "text": chunk_text,
                "position": idx,
                "word_count": len(chunk_text.split()),
                "char_count": len(chunk_text),
                # Concept will be added in next step
                "concept": None,
                # Embedding will be added in next step
                "embedding": None,
            }
            chunks.append(chunk)

        # Generate document ID from filename
        document_id = (
            document_store["filename"].replace(".pdf", "").replace(" ", "_").lower()
        )

        # Store chunks in memory
        chunks_store["document_id"] = document_id
        chunks_store["chunks"] = chunks
        chunks_store["chunk_time"] = datetime.now().isoformat()
        chunks_store["total_chunks"] = len(chunks)

        return {
            "success": True,
            "document_id": document_id,
            "document_name": document_store["filename"],
            "total_chunks": len(chunks),
            "chunk_size": chunk_size,
            "chunk_overlap": chunk_overlap,
            "chunk_time": chunks_store["chunk_time"],
            "chunks": chunks,
            "message": f"Document split into {len(chunks)} chunks successfully",
        }

    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Error chunking document: {str(e)}"
        )


@app.get("/chunks/status")
async def chunks_status():
    """Get the status of chunks for the loaded document"""
    if chunks_store["document_id"] is None:
        return {
            "chunked": False,
            "message": "No chunks available. Please chunk the document first.",
        }

    return {
        "chunked": True,
        "document_id": chunks_store["document_id"],
        "total_chunks": chunks_store["total_chunks"],
        "chunk_time": chunks_store["chunk_time"],
    }


@app.get("/chunks")
async def get_chunks():
    """Get all chunks for the loaded document"""
    if chunks_store["document_id"] is None:
        raise HTTPException(
            status_code=404,
            detail="No chunks available. Please chunk the document first.",
        )

    return {
        "document_id": chunks_store["document_id"],
        "total_chunks": chunks_store["total_chunks"],
        "chunks": chunks_store["chunks"],
    }


@app.get("/chunks/{chunk_id}")
async def get_chunk_by_id(chunk_id: str):
    """Get a specific chunk by ID"""
    if chunks_store["document_id"] is None:
        raise HTTPException(status_code=404, detail="No chunks available")

    # Find the chunk
    chunk = next((c for c in chunks_store["chunks"] if c["id"] == chunk_id), None)

    if chunk is None:
        raise HTTPException(status_code=404, detail=f"Chunk {chunk_id} not found")

    return chunk


@app.post("/extract-concepts")
async def extract_concepts_from_chunks(
    model: str = "gemini-2.0-flash-exp",
) -> Dict[str, Any]:
    """
    Extract concepts from all chunks using Google Gemini API.

    This will:
    1. Send each chunk to Gemini
    2. Ask it to extract 1-2 main concepts/topics
    3. Update chunks with their concepts
    4. Return grouped data ready for Neo4j

    Args:
        model: Gemini model to use (default: gemini-2.0-flash-exp)

    Returns:
        JSON with Document Ã¢â€ â€™ Concepts Ã¢â€ â€™ Chunks hierarchy
    """
    if chunks_store["document_id"] is None:
        raise HTTPException(
            status_code=404,
            detail="No chunks available. Please chunk the document first.",
        )

    if gemini_client is None:
        raise HTTPException(
            status_code=503,
            detail="Gemini API not configured. Please set GEMINI_API_KEY environment variable.",
        )

    try:
        print(f"\nÃ°Å¸Â¤â€“ Starting concept extraction with {model}...")

        chunks = chunks_store["chunks"]
        concepts_map = {}  # concept_name -> [chunk_ids]

        # Extract concepts for each chunk
        for idx, chunk in enumerate(chunks):
            chunk_text = chunk["text"]

            # Prompt Gemini to extract concepts
            prompt = f"""Extract 1-2 main concepts or topics from this text chunk. 
Return ONLY the concept names as a comma-separated list, nothing else.
Be concise - use 2-4 word labels maximum per concept.

Examples:
- "Artificial Intelligence, Machine Learning"
- "Graph Databases"
- "Natural Language Processing"

Text chunk:
{chunk_text}

Concepts:"""

            try:
                response = gemini_client.models.generate_content(
                    model=model, contents=prompt
                )

                # Parse the response
                concept_text = response.text.strip()

                # Split into individual concepts
                concepts = [c.strip() for c in concept_text.split(",")]

                # Use the first concept as primary
                primary_concept = concepts[0] if concepts else "General"

                # Update chunk with concept
                chunk["concept"] = primary_concept

                # Group chunks by concept
                if primary_concept not in concepts_map:
                    concepts_map[primary_concept] = []
                concepts_map[primary_concept].append(chunk["id"])

                print(f"  Ã¢Å“â€œ Chunk {idx + 1}/{len(chunks)}: '{primary_concept}'")

                # Add delay to avoid rate limits (10 requests/min = 6 seconds between requests)
                if idx < len(chunks) - 1:  # Don't delay after last chunk
                    time.sleep(6)

            except Exception as e:
                print(
                    f"  Ã¢Å¡Â Ã¯Â¸Â  Error extracting concept for chunk {idx + 1}: {e}"
                )
                # Fallback to "General" if API call fails
                chunk["concept"] = "General"
                if "General" not in concepts_map:
                    concepts_map["General"] = []
                concepts_map["General"].append(chunk["id"])

        # Build hierarchical structure: Document Ã¢â€ â€™ Concepts Ã¢â€ â€™ Chunks
        concept_list = []
        concept_id = 1

        for concept_name, chunk_ids in concepts_map.items():
            concept_chunks = [c for c in chunks if c["id"] in chunk_ids]

            concept_list.append(
                {
                    "id": f"concept_{concept_id}",
                    "name": concept_name,
                    "chunk_count": len(concept_chunks),
                    "chunks": concept_chunks,
                }
            )
            concept_id += 1

        # Update chunks store with concepts
        chunks_store["chunks"] = chunks

        # Build final hierarchical structure
        result = {
            "success": True,
            "document": {
                "id": chunks_store["document_id"],
                "name": document_store["filename"],
            },
            "total_concepts": len(concept_list),
            "total_chunks": len(chunks),
            "concepts": concept_list,
            "extraction_model": model,
            "message": f"Extracted {len(concept_list)} concepts from {len(chunks)} chunks",
        }

        print(f"\nÃ¢Å“â€¦ Concept extraction complete!")
        print(f"   - Total concepts: {len(concept_list)}")
        print(f"   - Concepts: {', '.join([c['name'] for c in concept_list])}")

        return result

    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Error extracting concepts: {str(e)}"
        )


@app.get("/concepts")
async def get_concepts():
    """Get all extracted concepts with their associated chunks"""
    if chunks_store["document_id"] is None:
        raise HTTPException(status_code=404, detail="No chunks available")

    # Check if concepts have been extracted
    chunks_with_concepts = [
        c for c in chunks_store["chunks"] if c.get("concept") is not None
    ]

    if not chunks_with_concepts:
        return {
            "extracted": False,
            "message": "Concepts not yet extracted. Use POST /extract-concepts first.",
        }

    # Group chunks by concept
    concepts_map = {}
    for chunk in chunks_with_concepts:
        concept = chunk["concept"]
        if concept not in concepts_map:
            concepts_map[concept] = []
        concepts_map[concept].append(chunk)

    # Build concept list
    concept_list = []
    concept_id = 1
    for concept_name, chunks in concepts_map.items():
        concept_list.append(
            {
                "id": f"concept_{concept_id}",
                "name": concept_name,
                "chunk_count": len(chunks),
                "chunks": chunks,
            }
        )
        concept_id += 1

    return {
        "extracted": True,
        "document_id": chunks_store["document_id"],
        "total_concepts": len(concept_list),
        "concepts": concept_list,
    }


@app.post("/generate-embeddings")
async def generate_embeddings(model: str = "gemini-embedding-001") -> Dict[str, Any]:
    """
    Generate embeddings for all chunks using Google Gemini Embedding API.

    This will:
    1. Send each chunk text to Gemini Embedding model
    2. Get back a 768-dimensional vector for each chunk
    3. Update chunks with their embeddings
    4. Return updated hierarchy with embeddings

    Args:
        model: Embedding model to use (default: gemini-embedding-001)

    Returns:
        JSON with Document Ã¢â€ â€™ Concepts Ã¢â€ â€™ Chunks hierarchy including embeddings
    """
    if chunks_store["document_id"] is None:
        raise HTTPException(
            status_code=404,
            detail="No chunks available. Please chunk the document first.",
        )

    if gemini_client is None:
        raise HTTPException(
            status_code=503,
            detail="Gemini API not configured. Please set GEMINI_API_KEY environment variable.",
        )

    try:
        print(f"\nÃ°Å¸â€œÂ¢ Starting embedding generation with {model}...")

        chunks = chunks_store["chunks"]

        # Generate embeddings for each chunk
        for idx, chunk in enumerate(chunks):
            chunk_text = chunk["text"]

            try:
                # Call Gemini Embedding API
                result = gemini_client.models.embed_content(
                    model=model, contents=chunk_text
                )

                # Extract embedding vector
                embedding = result.embeddings[0].values

                # Store embedding in chunk
                chunk["embedding"] = embedding

                print(
                    f"  Ã¢Å“â€œ Chunk {idx + 1}/{len(chunks)}: Generated {len(embedding)}-dim embedding"
                )

            except Exception as e:
                print(
                    f"  Ã¢Å¡Â Ã¯Â¸Â  Error generating embedding for chunk {idx + 1}: {e}"
                )
                # Leave embedding as None if API call fails
                chunk["embedding"] = None

        # Update chunks store
        chunks_store["chunks"] = chunks

        # Build response with full hierarchy
        # Group chunks by concept if concepts have been extracted
        chunks_with_concepts = [c for c in chunks if c.get("concept") is not None]

        if chunks_with_concepts:
            # Group by concept
            concepts_map = {}
            for chunk in chunks:
                concept = chunk.get("concept", "General")
                if concept not in concepts_map:
                    concepts_map[concept] = []
                concepts_map[concept].append(chunk)

            concept_list = []
            concept_id = 1
            for concept_name, concept_chunks in concepts_map.items():
                concept_list.append(
                    {
                        "id": f"concept_{concept_id}",
                        "name": concept_name,
                        "chunk_count": len(concept_chunks),
                        "chunks": concept_chunks,
                    }
                )
                concept_id += 1

            result = {
                "success": True,
                "document": {
                    "id": chunks_store["document_id"],
                    "name": document_store["filename"],
                },
                "total_concepts": len(concept_list),
                "total_chunks": len(chunks),
                "concepts": concept_list,
                "embedding_model": model,
                "embedding_dimensions": len(chunks[0]["embedding"])
                if chunks and chunks[0]["embedding"]
                else None,
                "message": f"Generated embeddings for {len(chunks)} chunks using {model}",
            }
        else:
            # No concepts yet, return flat structure
            result = {
                "success": True,
                "document_id": chunks_store["document_id"],
                "total_chunks": len(chunks),
                "chunks": chunks,
                "embedding_model": model,
                "embedding_dimensions": len(chunks[0]["embedding"])
                if chunks and chunks[0]["embedding"]
                else None,
                "message": f"Generated embeddings for {len(chunks)} chunks using {model}",
            }

        print(f"\nÃ¢Å“â€¦ Embedding generation complete!")
        print(f"   - Total embeddings: {len(chunks)}")
        if chunks and chunks[0]["embedding"]:
            print(f"   - Dimensions: {len(chunks[0]['embedding'])}")

        return result

    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Error generating embeddings: {str(e)}"
        )


@app.post("/create-neo4j-graph")
async def create_neo4j_graph() -> Dict[str, Any]:
    """
    Create Neo4j graph with Document Ã¢â€ â€™ Concepts Ã¢â€ â€™ Chunks hierarchy.

    This will:
    1. Clear existing graph data
    2. Create Document node (center of graph)
    3. Create Concept nodes (ring around document)
    4. Create Chunk nodes (around their concepts)
    5. Create relationships: Document-[:HAS_CONCEPT]->Concept-[:HAS_CHUNK]->Chunk
    6. Add vector index for similarity search

    Returns:
        JSON with graph creation statistics
    """
    if chunks_store["document_id"] is None:
        raise HTTPException(
            status_code=404,
            detail="No chunks available. Please run the full pipeline first.",
        )

    if neo4j_driver is None:
        raise HTTPException(
            status_code=503,
            detail="Neo4j not configured. Please set NEO4J_URI and NEO4J_PASSWORD in .env file.",
        )

    # Verify concepts and embeddings are present
    chunks = chunks_store["chunks"]
    chunks_with_concepts = [c for c in chunks if c.get("concept") is not None]
    chunks_with_embeddings = [c for c in chunks if c.get("embedding") is not None]

    if not chunks_with_concepts:
        raise HTTPException(
            status_code=400,
            detail="Concepts not extracted. Please run POST /extract-concepts first.",
        )

    if not chunks_with_embeddings:
        raise HTTPException(
            status_code=400,
            detail="Embeddings not generated. Please run POST /generate-embeddings first.",
        )

    try:
        print("\nÃ°Å¸â€”Æ’Ã¯Â¸Â  Creating Neo4j graph...")

        with neo4j_driver.session() as session:
            # Step 1: Clear existing data (for hackathon demo)
            print("  Clearing existing graph data...")
            session.run("MATCH (n) DETACH DELETE n")

            # Step 2: Create Document node (center)
            print(f"  Creating Document node...")
            session.run(
                """
                CREATE (d:Document {
                    id: $id,
                    name: $name
                })
            """,
                id=chunks_store["document_id"],
                name=document_store["filename"],
            )

            # Step 3: Group chunks by concept
            concepts_map = {}
            for chunk in chunks:
                concept = chunk.get("concept", "General")
                if concept not in concepts_map:
                    concepts_map[concept] = []
                concepts_map[concept].append(chunk)

            # Step 4: Create Concept nodes and HAS_CONCEPT relationships
            print(f"  Creating {len(concepts_map)} Concept nodes...")
            concept_id_counter = 1
            concept_id_map = {}

            for concept_name, concept_chunks in concepts_map.items():
                concept_id = f"concept_{concept_id_counter}"
                concept_id_map[concept_name] = concept_id

                session.run(
                    """
                    MATCH (d:Document {id: $doc_id})
                    CREATE (c:Concept {
                        id: $concept_id,
                        name: $concept_name
                    })
                    CREATE (d)-[:HAS_CONCEPT]->(c)
                """,
                    doc_id=chunks_store["document_id"],
                    concept_id=concept_id,
                    concept_name=concept_name,
                )

                concept_id_counter += 1

            # Step 5: Create Chunk nodes and HAS_CHUNK relationships
            print(f"  Creating {len(chunks)} Chunk nodes...")
            for chunk in chunks:
                concept_name = chunk.get("concept", "General")
                concept_id = concept_id_map.get(concept_name)

                session.run(
                    """
                    MATCH (c:Concept {id: $concept_id})
                    CREATE (ch:Chunk {
                        id: $chunk_id,
                        text: $text,
                        position: $position,
                        word_count: $word_count,
                        char_count: $char_count,
                        embedding: $embedding
                    })
                    CREATE (c)-[:HAS_CHUNK]->(ch)
                """,
                    concept_id=concept_id,
                    chunk_id=chunk["id"],
                    text=chunk["text"],
                    position=chunk["position"],
                    word_count=chunk["word_count"],
                    char_count=chunk["char_count"],
                    embedding=chunk["embedding"],
                )

            # Step 6: Create vector index for similarity search
            print("  Creating vector index...")
            try:
                # Drop index if exists
                session.run("DROP INDEX chunk_embedding_index IF EXISTS")

                # Create new vector index
                embedding_dim = (
                    len(chunks[0]["embedding"]) if chunks[0]["embedding"] else 768
                )
                session.run(f"""
                    CREATE VECTOR INDEX chunk_embedding_index IF NOT EXISTS
                    FOR (c:Chunk)
                    ON c.embedding
                    OPTIONS {{
                        indexConfig: {{
                            `vector.dimensions`: {embedding_dim},
                            `vector.similarity_function`: 'cosine'
                        }}
                    }}
                """)
                print(f"    Ã¢Å“â€œ Vector index created ({embedding_dim} dimensions)")
            except Exception as e:
                print(f"    Ã¢Å¡Â Ã¯Â¸Â  Could not create vector index: {e}")

            # Step 7: Create RELATED_TO relationships (Smart Hybrid approach)
            print("  Creating RELATED_TO relationships...")
            related_count = 0

            # Calculate similarity between all chunk pairs
            import math

            def cosine_similarity(vec1, vec2):
                """Calculate cosine similarity between two vectors"""
                dot_product = sum(a * b for a, b in zip(vec1, vec2))
                magnitude1 = math.sqrt(sum(a * a for a in vec1))
                magnitude2 = math.sqrt(sum(b * b for b in vec2))
                if magnitude1 == 0 or magnitude2 == 0:
                    return 0
                return dot_product / (magnitude1 * magnitude2)

            # For each chunk, find related chunks
            for i, chunk in enumerate(chunks):
                if not chunk.get("embedding"):
                    continue

                # Calculate similarities with all other chunks
                similarities = []
                for j, other_chunk in enumerate(chunks):
                    if i == j or not other_chunk.get("embedding"):
                        continue

                    similarity = cosine_similarity(
                        chunk["embedding"], other_chunk["embedding"]
                    )

                    # Include if: high similarity (>0.85) OR same concept
                    same_concept = chunk.get("concept") == other_chunk.get("concept")

                    if similarity > 0.85 or same_concept:
                        similarities.append(
                            (other_chunk["id"], similarity, same_concept)
                        )

                # Sort by similarity and take top 3
                similarities.sort(key=lambda x: x[1], reverse=True)
                top_related = similarities[:3]

                # Create relationships
                for related_id, similarity, same_concept in top_related:
                    session.run(
                        """
                        MATCH (ch1:Chunk {id: $chunk_id})
                        MATCH (ch2:Chunk {id: $related_id})
                        CREATE (ch1)-[:RELATED_TO {
                            similarity: $similarity,
                            same_concept: $same_concept
                        }]->(ch2)
                    """,
                        chunk_id=chunk["id"],
                        related_id=related_id,
                        similarity=float(similarity),
                        same_concept=same_concept,
                    )

                    related_count += 1

            print(f"    Ã¢Å“â€œ Created {related_count} RELATED_TO relationships")

            # Get graph statistics
            result = session.run("""
                MATCH (d:Document)
                OPTIONAL MATCH (d)-[:HAS_CONCEPT]->(c:Concept)
                OPTIONAL MATCH (c)-[:HAS_CHUNK]->(ch:Chunk)
                OPTIONAL MATCH ()-[r:RELATED_TO]->()
                RETURN 
                    count(DISTINCT d) as documents,
                    count(DISTINCT c) as concepts,
                    count(DISTINCT ch) as chunks,
                    count(DISTINCT r) as related_relationships
            """)
            stats = result.single()

        print("\nÃ¢Å“â€¦ Neo4j graph created successfully!")
        print(f"   - Documents: {stats['documents']}")
        print(f"   - Concepts: {stats['concepts']}")
        print(f"   - Chunks: {stats['chunks']}")
        print(f"   - RELATED_TO relationships: {stats['related_relationships']}")

        return {
            "success": True,
            "message": "Neo4j graph created successfully with RELATED_TO relationships",
            "statistics": {
                "documents": stats["documents"],
                "concepts": stats["concepts"],
                "chunks": stats["chunks"],
                "has_concept_relationships": stats["concepts"],
                "has_chunk_relationships": stats["chunks"],
                "related_to_relationships": stats["related_relationships"],
            },
            "neo4j_uri": neo4j_uri,
            "vector_index": "chunk_embedding_index",
            "relationship_types": ["HAS_CONCEPT", "HAS_CHUNK", "RELATED_TO"],
        }

    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Error creating Neo4j graph: {str(e)}"
        )


@app.get("/graph")
async def get_graph() -> Dict[str, Any]:
    """
    Get the complete Neo4j graph in D3.js-compatible format.

    Returns:
        JSON with nodes and links in D3 force-directed graph format:
        {
            "nodes": [
                {"id": "doc_1", "nodeType": "document", "name": "file.pdf", "size": 50},
                {"id": "concept_1", "nodeType": "concept", "name": "AI", "size": 40},
                {"id": "chunk_1", "nodeType": "chunk", "text": "...", "conceptId": "concept_1", "size": 30}
            ],
            "links": [
                {"source": "doc_1", "target": "concept_1", "type": "HAS_CONCEPT", "strength": 0.9},
                {"source": "concept_1", "target": "chunk_1", "type": "HAS_CHUNK", "strength": 0.8},
                {"source": "chunk_1", "target": "chunk_2", "type": "RELATED_TO", "strength": 0.85}
            ]
        }
    """
    if neo4j_driver is None:
        raise HTTPException(
            status_code=503,
            detail="Neo4j not configured. Please set NEO4J_URI and NEO4J_PASSWORD in .env file.",
        )

    try:
        with neo4j_driver.session() as session:
            # Query to get all nodes and relationships
            result = session.run("""
                MATCH (d:Document)
                OPTIONAL MATCH (d)-[:HAS_CONCEPT]->(c:Concept)
                OPTIONAL MATCH (c)-[:HAS_CHUNK]->(ch:Chunk)
                OPTIONAL MATCH (ch)-[r:RELATED_TO]->(related:Chunk)
                RETURN d, c, ch, r, related
            """)

            nodes = []
            links = []
            node_ids = set()
            link_set = set()  # To avoid duplicate links

            # Track concept -> chunk relationships for conceptId
            chunk_to_concept = {}

            for record in result:
                # Document node
                if record["d"] is not None:
                    doc = record["d"]
                    doc_id = doc["id"]
                    if doc_id not in node_ids:
                        nodes.append(
                            {
                                "id": doc_id,
                                "nodeType": "document",
                                "name": doc["name"],
                                "size": 50,
                            }
                        )
                        node_ids.add(doc_id)

                # Concept node
                if record["c"] is not None:
                    concept = record["c"]
                    concept_id = concept["id"]
                    if concept_id not in node_ids:
                        nodes.append(
                            {
                                "id": concept_id,
                                "nodeType": "concept",
                                "name": concept["name"],
                                "size": 40,
                            }
                        )
                        node_ids.add(concept_id)

                    # HAS_CONCEPT relationship
                    if record["d"] is not None:
                        doc_id = record["d"]["id"]
                        link_key = (doc_id, concept_id, "HAS_CONCEPT")
                        if link_key not in link_set:
                            links.append(
                                {
                                    "source": doc_id,
                                    "target": concept_id,
                                    "type": "HAS_CONCEPT",
                                    "strength": 0.9,
                                }
                            )
                            link_set.add(link_key)

                # Chunk node
                if record["ch"] is not None:
                    chunk = record["ch"]
                    chunk_id = chunk["id"]

                    # Track chunk's parent concept
                    if record["c"] is not None:
                        chunk_to_concept[chunk_id] = record["c"]["id"]

                    if chunk_id not in node_ids:
                        nodes.append(
                            {
                                "id": chunk_id,
                                "nodeType": "chunk",
                                "text": chunk["text"],
                                "conceptId": chunk_to_concept.get(chunk_id),
                                "embedding": chunk.get("embedding"),
                                "size": 30,
                            }
                        )
                        node_ids.add(chunk_id)

                    # HAS_CHUNK relationship
                    if record["c"] is not None:
                        concept_id = record["c"]["id"]
                        link_key = (concept_id, chunk_id, "HAS_CHUNK")
                        if link_key not in link_set:
                            links.append(
                                {
                                    "source": concept_id,
                                    "target": chunk_id,
                                    "type": "HAS_CHUNK",
                                    "strength": 0.8,
                                }
                            )
                            link_set.add(link_key)

                # RELATED_TO relationship
                if record["r"] is not None and record["related"] is not None:
                    chunk_id = record["ch"]["id"]
                    related_id = record["related"]["id"]
                    similarity = record["r"].get("similarity", 0.5)

                    link_key = (chunk_id, related_id, "RELATED_TO")
                    if link_key not in link_set:
                        links.append(
                            {
                                "source": chunk_id,
                                "target": related_id,
                                "type": "RELATED_TO",
                                "strength": float(similarity),
                            }
                        )
                        link_set.add(link_key)

            # Check if graph is empty
            if not nodes:
                return {
                    "nodes": [],
                    "links": [],
                    "message": "No graph data available. Please run the full pipeline first.",
                    "empty": True,
                }

            return {
                "nodes": nodes,
                "links": links,
                "statistics": {
                    "total_nodes": len(nodes),
                    "total_links": len(links),
                    "documents": len([n for n in nodes if n["nodeType"] == "document"]),
                    "concepts": len([n for n in nodes if n["nodeType"] == "concept"]),
                    "chunks": len([n for n in nodes if n["nodeType"] == "chunk"]),
                    "has_concept_links": len(
                        [l for l in links if l["type"] == "HAS_CONCEPT"]
                    ),
                    "has_chunk_links": len(
                        [l for l in links if l["type"] == "HAS_CHUNK"]
                    ),
                    "related_to_links": len(
                        [l for l in links if l["type"] == "RELATED_TO"]
                    ),
                },
                "empty": False,
            }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error retrieving graph: {str(e)}")


@app.post("/query")
async def query_graph(
    question: str, top_k: int = 5, model: str = "gemini-embedding-001"
) -> Dict[str, Any]:
    """
    Query the knowledge graph using vector similarity search.

    This will:
    1. Embed the user's question using Gemini
    2. Find most similar chunks using vector search in Neo4j
    3. Return relevant chunks with their concepts and traversal path
    4. Optionally generate an answer using retrieved chunks

    Args:
        question: User's question
        top_k: Number of similar chunks to retrieve (default: 5)
        model: Embedding model to use (default: gemini-embedding-001)

    Returns:
        JSON with similar chunks, concepts, and traversal paths
    """
    if neo4j_driver is None:
        raise HTTPException(
            status_code=503,
            detail="Neo4j not configured. Please set NEO4J_URI and NEO4J_PASSWORD in .env file.",
        )

    if gemini_client is None:
        raise HTTPException(
            status_code=503,
            detail="Gemini API not configured. Please set GEMINI_API_KEY environment variable.",
        )

    try:
        print(f"\n🔍 Processing query: '{question}'")

        # Step 1: Embed the question
        print(f"  📊 Generating query embedding...")
        result = gemini_client.models.embed_content(model=model, contents=question)
        query_embedding = result.embeddings[0].values
        print(f"    ✓ Query embedded ({len(query_embedding)} dimensions)")

        # Step 2: Vector similarity search in Neo4j
        print(f"  🔎 Searching for similar chunks...")

        with neo4j_driver.session() as session:
            # Use vector index for similarity search
            search_result = session.run(
                """
                CALL db.index.vector.queryNodes('chunk_embedding_index', $top_k, $query_embedding)
                YIELD node, score
                MATCH (c:Concept)-[:HAS_CHUNK]->(node)
                MATCH (d:Document)-[:HAS_CONCEPT]->(c)
                OPTIONAL MATCH (node)-[r:RELATED_TO]->(related:Chunk)
                RETURN 
                    node.id as chunk_id,
                    node.text as chunk_text,
                    node.position as position,
                    c.id as concept_id,
                    c.name as concept_name,
                    d.id as document_id,
                    d.name as document_name,
                    score,
                    collect(DISTINCT {
                        id: related.id,
                        text: related.text,
                        similarity: r.similarity
                    }) as related_chunks
                ORDER BY score DESC
                LIMIT $top_k
            """,
                query_embedding=query_embedding,
                top_k=top_k,
            )

            chunks = []
            traversal_paths = []

            for record in search_result:
                chunk_info = {
                    "chunk_id": record["chunk_id"],
                    "chunk_text": record["chunk_text"],
                    "position": record["position"],
                    "concept_id": record["concept_id"],
                    "concept_name": record["concept_name"],
                    "document_id": record["document_id"],
                    "document_name": record["document_name"],
                    "similarity_score": float(record["score"]),
                    "related_chunks": [
                        r for r in record["related_chunks"] if r["id"] is not None
                    ],
                }
                chunks.append(chunk_info)

                # Build traversal path for visualization
                path = {
                    "query": question,
                    "path": [
                        {"type": "Document", "id": record["document_id"]},
                        {"type": "Concept", "id": record["concept_id"]},
                        {"type": "Chunk", "id": record["chunk_id"]},
                    ],
                    "score": float(record["score"]),
                }
                traversal_paths.append(path)

        print(f"    ✓ Found {len(chunks)} similar chunks")

        # Step 3: Generate answer using retrieved chunks
        generated_answer = None
        sources_used = []

        if chunks:
            print(f"  💬 Generating answer with Gemini...")

            # Prepare context from top chunks (use top 3-5 for best results)
            context_chunks = chunks[: min(5, len(chunks))]
            context = "\n\n".join(
                [
                    f"[Source {i + 1} - {c['concept_name']}]\n{c['chunk_text']}"
                    for i, c in enumerate(context_chunks)
                ]
            )

            # Create a comprehensive prompt for answer generation
            answer_prompt = f"""You are a helpful AI assistant answering questions based on a knowledge graph.

Context from relevant document chunks:
{context}

User Question: {question}

Instructions:
- Provide a clear, comprehensive answer based ONLY on the context above
- If the context doesn't contain enough information, say so
- Be concise but informative
- Use natural language, not bullet points
- Don't mention "the context" or "the documents" in your answer

Answer:"""

            try:
                answer_response = gemini_client.models.generate_content(
                    model="gemini-2.0-flash-exp", contents=answer_prompt
                )

                generated_answer = answer_response.text.strip()

                # Track which chunks were used as sources
                sources_used = [
                    {
                        "chunk_id": c["chunk_id"],
                        "concept": c["concept_name"],
                        "text_preview": c["chunk_text"][:150] + "...",
                        "similarity": c["similarity_score"],
                    }
                    for c in context_chunks
                ]

                print(f"    ✓ Answer generated ({len(generated_answer)} chars)")

            except Exception as e:
                print(f"    ⚠️  Could not generate answer: {e}")
                generated_answer = "I found relevant information but couldn't generate a complete answer. Please check the source chunks below."

        # Step 4: Build comprehensive response
        response = {
            "success": True,
            "question": question,
            "top_k": top_k,
            "answer": generated_answer,  # Main LLM-generated answer
            "sources": sources_used,  # Chunks used to generate the answer
            "results": {
                "chunks": chunks,  # All similar chunks found
                "traversal_paths": traversal_paths,
            },
            "statistics": {
                "total_results": len(chunks),
                "avg_similarity": (
                    sum(c["similarity_score"] for c in chunks) / len(chunks)
                    if chunks
                    else 0
                ),
                "concepts_found": len(set(c["concept_name"] for c in chunks)),
            },
        }

        return response

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error querying graph: {str(e)}")


@app.get("/neo4j/status")
async def neo4j_status():
    """Check Neo4j connection status"""
    if neo4j_driver is None:
        return {
            "connected": False,
            "message": "Neo4j not configured. Set NEO4J_URI and NEO4J_PASSWORD in .env",
        }

    try:
        neo4j_driver.verify_connectivity()

        # Get node counts
        with neo4j_driver.session() as session:
            result = session.run("""
                MATCH (d:Document)
                OPTIONAL MATCH (c:Concept)
                OPTIONAL MATCH (ch:Chunk)
                OPTIONAL MATCH ()-[r:RELATED_TO]->()
                RETURN 
                    count(DISTINCT d) as documents,
                    count(DISTINCT c) as concepts,
                    count(DISTINCT ch) as chunks,
                    count(DISTINCT r) as related_relationships
            """)
            stats = result.single()

        return {
            "connected": True,
            "uri": neo4j_uri,
            "statistics": {
                "documents": stats["documents"],
                "concepts": stats["concepts"],
                "chunks": stats["chunks"],
                "related_relationships": stats["related_relationships"],
            },
        }
    except Exception as e:
        return {"connected": False, "error": str(e)}


# Cleanup on shutdown
@app.on_event("shutdown")
async def shutdown_event():
    """Close Neo4j driver on shutdown"""
    if neo4j_driver:
        neo4j_driver.close()
        print("Ã¢Å“â€¦ Neo4j driver closed")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)
