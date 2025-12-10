# GraphRAG Document Q&A - Hackathon Edition

**Strategic Hybrid Architecture**: Real backend processing + Pre-scripted demo queries

## Project Structure

```
backend/
├── main.py              # FastAPI server
├── requirements.txt     # Python dependencies
├── test_step1.py       # Automated tests for Step 1
├── STEP1_SETUP.md      # Setup instructions
└── README.md           # This file
```

## Quick Start

### Prerequisites
- Python 3.8+
- pip
- macOS (you're already on it!)

### Installation & Run

```bash
# Navigate to backend directory
cd backend

# Install dependencies
pip install -r requirements.txt

# Install test dependencies (optional)
pip install reportlab requests

# Start the server
python main.py
```

### Verify It Works

```bash
# In a new terminal:
python test_step1.py
```

You should see all tests pass with:
```
🎉 All tests passed! Step 1 is complete.
✅ READY TO PROCEED TO STEP 2
```

## Architecture Overview

### Step 1: Document Upload & Text Extraction ✅ (CURRENT)
- **Status**: REAL implementation
- **Tech**: FastAPI + PyPDF2
- **What it does**: Accepts PDFs, extracts text
- **Time**: 45-60 minutes

### Step 2: Text Chunking ⏭️ (NEXT)
- **Status**: REAL implementation
- **Tech**: LangChain text splitter
- **What it does**: Splits text into ~500 token chunks
- **Time**: 45-60 minutes

### Step 3: Neo4j Graph Creation
- **Status**: REAL implementation
- **Tech**: Neo4j + Python driver
- **What it does**: Creates graph with chunk nodes
- **Time**: 60-90 minutes

### Step 4: Query Processing
- **Status**: HYBRID (pre-scripted responses)
- **Tech**: Pattern matching + Neo4j traversal
- **What it does**: Matches queries to demo scenarios
- **Time**: 45-60 minutes

### Step 5: Real-Time Visualization
- **Status**: SIMULATED (using real graph structure)
- **Tech**: WebSocket + D3.js
- **What it does**: Animates graph traversal
- **Time**: 60 minutes

### Step 6: Integration & Demo Prep
- **Status**: PARTIAL
- **Tech**: Testing + documentation
- **What it does**: Polish and prepare demo
- **Time**: 30-45 minutes

## API Endpoints (Step 1)

### `GET /`
Health check endpoint
```bash
curl http://localhost:8000/
```

### `POST /upload`
Upload a PDF document
```bash
curl -X POST "http://localhost:8000/upload" \
  -F "file=@document.pdf"
```

### `GET /document/status`
Check if a document is loaded
```bash
curl http://localhost:8000/document/status
```

### `GET /document/text`
Get the full extracted text
```bash
curl http://localhost:8000/document/text
```

## Testing

### Automated Test Suite
```bash
python test_step1.py
```

### Manual Testing
1. Start server: `python main.py`
2. Open browser: http://localhost:8000/docs
3. Try the interactive API documentation

### Using Your Own PDF
```bash
curl -X POST "http://localhost:8000/upload" \
  -F "file=@/path/to/your/document.pdf"
```

## Troubleshooting

### "Connection refused"
- Make sure the server is running: `python main.py`
- Check if port 8000 is available

### "Only PDF files are supported"
- Ensure you're uploading a .pdf file
- Check the file isn't corrupted

### Import errors
- Run: `pip install -r requirements.txt`
- Make sure you're in the backend directory

## Development Notes

### Why This Architecture?

**Real Backend**: Building real document processing and graph creation demonstrates technical capability and ensures the system could scale beyond the demo.

**Pre-scripted Queries**: For a 5-hour hackathon, this allows us to focus on creating a beautiful, reliable demo rather than debugging AI API calls and embeddings.

**Strategic Hybrid**: Judges see real infrastructure with polished UX, which is more impressive than a fully functional but buggy system.

### Time Budget
- **Step 1**: 45-60 min ✅
- **Step 2**: 45-60 min
- **Step 3**: 60-90 min
- **Step 4**: 45-60 min
- **Step 5**: 60 min
- **Step 6**: 30-45 min
- **Buffer**: 30 min

**Total**: ~5 hours

## Next Steps

After Step 1 passes all tests:
1. Confirm server is running
2. Verify you can upload a PDF
3. Check extracted text looks correct
4. Move to Step 2: Text Chunking

---

**Current Status**: Step 1 Complete ✅
**Next**: Step 2 - Text Chunking
**Time Remaining**: ~4 hours
