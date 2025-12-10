# Step 1: Document Upload & Text Extraction

## Quick Setup (5 minutes)

### 1. Install Dependencies
```bash
cd /home/claude/backend
pip install -r requirements.txt

# For testing script (optional but recommended)
pip install reportlab requests
```

### 2. Start the Server
```bash
python main.py
```

You should see:
```
INFO:     Started server process
INFO:     Waiting for application startup.
INFO:     Application startup complete.
INFO:     Uvicorn running on http://0.0.0.0:8000
```

### 3. Test It Works

**Option A: Run the automated test script (RECOMMENDED)**
```bash
# In a NEW terminal window:
python test_step1.py
```

**Option B: Manual test with curl**
```bash
# Health check
curl http://localhost:8000/

# Upload a PDF (replace with your actual PDF path)
curl -X POST "http://localhost:8000/upload" \
  -F "file=@/path/to/your/document.pdf"
```

**Option C: Test in browser**
1. Open http://localhost:8000/docs
2. Click on POST /upload
3. Click "Try it out"
4. Upload a PDF file
5. Click "Execute"

## Expected Output

When you upload a PDF, you should get JSON like:
```json
{
  "success": true,
  "filename": "test_document.pdf",
  "page_count": 2,
  "total_characters": 523,
  "total_words": 87,
  "upload_time": "2024-01-15T10:30:45.123456",
  "preview": "Sample Document for GraphRAG Testing...",
  "message": "Document uploaded and text extracted successfully"
}
```

## What This Does

✅ Accepts PDF uploads
✅ Extracts all text from the PDF
✅ Stores it in memory (simple for hackathon)
✅ Returns metadata about the document
✅ Provides endpoints to check status and retrieve text

## Verification Checklist

- [ ] Server starts without errors
- [ ] Can access http://localhost:8000/
- [ ] Can upload a PDF file
- [ ] Get extracted text back in response
- [ ] No error messages

## Next Step

Once all tests pass, you're ready for **Step 2: Text Chunking**!
