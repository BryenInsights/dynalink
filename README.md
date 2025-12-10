# GraphRAG Backend 🚀

A FastAPI backend that transforms PDF documents into an interactive knowledge graph using AI.

## What Does It Do?

Upload a PDF → Extract text → Break into chunks → Identify concepts → Generate embeddings → Build a Neo4j graph!

The result? A beautiful, queryable knowledge graph that shows how ideas in your document connect to each other.

## Tech Stack

| Tool | Purpose |
|------|---------|
| **FastAPI** | Python web framework for the REST API |
| **PyPDF2** | Extracts text from PDF documents |
| **LangChain** | Splits text into smart, context-aware chunks |
| **Google Gemini API** | AI model that identifies concepts and generates embeddings |
| **Neo4j** | Graph database that stores the knowledge graph |
| **Python-dotenv** | Manages environment variables |

## How It Works

```
1. Upload PDF
   ↓
2. Extract Text (PyPDF2)
   ↓
3. Chunk Text (LangChain)
   ↓
4. Extract Concepts (Gemini AI)
   ↓
5. Generate Embeddings (Gemini)
   ↓
6. Create Graph (Neo4j)
   ↓
7. Visualize! (D3.js frontend)
```

## API Endpoints

### Document Processing
- `POST /upload` - Upload a PDF file
- `POST /chunk` - Split document into chunks
- `GET /chunks` - Get all chunks

### AI Processing
- `POST /extract-concepts` - Extract concepts using Gemini AI
- `POST /generate-embeddings` - Generate 3072-dim embeddings
- `GET /concepts` - Get extracted concepts

### Graph
- `POST /create-neo4j-graph` - Build the Neo4j knowledge graph
- `GET /graph` - Get graph data for visualization
- `GET /neo4j/status` - Check Neo4j connection

## Setup

### Prerequisites
- Python 3.8+
- Google Gemini API key (free tier available)
- Neo4j Aura account (free tier available)

### Installation

1. **Clone the repo**
   ```bash
   git clone https://github.com/BryenInsights/dynalink.git
   cd dynalink
   ```

2. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Set up environment variables**
   
   Create a `.env` file:
   ```env
   GEMINI_API_KEY=your_gemini_api_key
   NEO4J_URI=neo4j+s://xxxxx.databases.neo4j.io
   NEO4J_USERNAME=neo4j
   NEO4J_PASSWORD=your_neo4j_password
   ```

   Get your keys:
   - **Gemini API**: https://aistudio.google.com/apikey
   - **Neo4j Aura**: https://console.neo4j.io (free tier, no credit card)

4. **Run the server**
   ```bash
   python main.py
   ```

   Server runs on: `http://localhost:8000`

## Quick Test

```bash
# 1. Upload a PDF
curl -X POST http://localhost:8000/upload -F "file=@your-document.pdf"

# 2. Chunk it
curl -X POST "http://localhost:8000/chunk?chunk_size=500&chunk_overlap=50"

# 3. Extract concepts (takes ~30-60 seconds)
curl -X POST http://localhost:8000/extract-concepts

# 4. Generate embeddings (takes ~30-60 seconds)
curl -X POST http://localhost:8000/generate-embeddings

# 5. Create graph (takes ~10-30 seconds)
curl -X POST http://localhost:8000/create-neo4j-graph

# 6. Get graph data
curl http://localhost:8000/graph
```

## The Graph Schema

```
Document (center)
  ├─[:HAS_CONCEPT]→ Concept 1
  │                  ├─[:HAS_CHUNK]→ Chunk 1.1
  │                  │                └─[:RELATED_TO]→ Chunk 2.1
  │                  └─[:HAS_CHUNK]→ Chunk 1.2
  │
  └─[:HAS_CONCEPT]→ Concept 2
                     └─[:HAS_CHUNK]→ Chunk 2.1
```

**Node Types:**
- **Document**: Your uploaded PDF (1 per document)
- **Concept**: Main topics/themes (identified by AI)
- **Chunk**: Text segments with embeddings

**Relationship Types:**
- **HAS_CONCEPT**: Links document to its concepts
- **HAS_CHUNK**: Links concepts to their text chunks
- **RELATED_TO**: Links semantically similar chunks (cosine similarity > 0.85)

## Key Features

✨ **Smart Rate Limiting**: 6-second delays between API calls to stay within free tier limits

✨ **Semantic Mesh**: RELATED_TO relationships create a web of connected ideas, not just a tree

✨ **Vector Search Ready**: 3072-dim embeddings stored in Neo4j with vector index

✨ **Hierarchical + Lateral**: Both top-down structure AND cross-connections between similar chunks

## Deployment

Deployed on **Scalingo** (Platform-as-a-Service):
- Live URL: https://dynalink.osc-fr1.scalingo.io
- Auto-deploys from `main` branch
- Free tier available

To deploy your own:
```bash
git remote add scalingo git@ssh.osc-fr1.scalingo.com:your-app.git
git push scalingo main
```

## Pipeline Performance

| Step | Time |
|------|------|
| Upload | < 1 sec |
| Chunking | < 1 sec |
| Concept Extraction | 30-60 sec (depends on chunks) |
| Embedding Generation | 30-60 sec |
| Graph Creation | 10-30 sec |
| **Total** | **~2-3 minutes** |

## Built For

This project was built for a **5-hour hackathon** to demonstrate:
- Real-time graph construction
- AI-powered document analysis
- Interactive knowledge graph visualization
- Integration of modern AI APIs (Gemini, Neo4j)

## Future Improvements

- [ ] Add document persistence (database instead of in-memory)
- [ ] Support multiple documents in one graph
- [ ] Add query interface for graph traversal
- [ ] Implement websockets for real-time updates
- [ ] Add authentication
- [ ] Support more file formats (DOCX, TXT, etc.)

## License

MIT

## Questions?

Open an issue or reach out! This is a learning project and contributions are welcome. 🎉

---

**Made with ❤️ using FastAPI, Google Gemini, and Neo4j**