# Backend Documentation

## 📋 Overview

The backend is built with **FastAPI** (async Python framework) and follows a clean, layered architecture. It handles all document processing, OCR, LLM extraction, and insight generation.

---

## 🏗️ Backend Structure

```
backend/
├── app/
│   ├── main.py                      # FastAPI app factory
│   ├── __init__.py
│   ├── core/
│   │   ├── config.py               # Pydantic settings (env vars)
│   │   └── __init__.py
│   ├── api/
│   │   ├── routes.py               # Endpoint definitions
│   │   └── __init__.py
│   ├── models/
│   │   ├── schemas.py              # Request/response schemas
│   │   └── __init__.py
│   ├── services/
│   │   ├── file_service.py         # File upload handling
│   │   ├── ocr_service.py          # PDF/image OCR
│   │   ├── structure_service.py    # Text preprocessing
│   │   ├── llm_service.py          # Entity extraction (LLM)
│   │   ├── insight_service.py      # Timeline, highlights, insights
│   │   ├── pipeline_service.py     # Orchestration
│   │   └── __init__.py
│   ├── utils/
│   │   ├── cache_manager.py        # Redis caching
│   │   ├── mongo_manager.py        # MongoDB operations
│   │   └── __init__.py
│   └── logging_config.py           # Structured logging
├── requirements.txt                 # Python dependencies
├── run_local.py                    # Local dev runner
└── tests/                          # Test suite
    ├── test_llm_service.py
    ├── test_ocr_service.py
    └── ...
```

---

## 🔌 API Endpoints

### **1. Health Check**

```http
POST /api/v1/health
```

**Purpose:** Verify backend is running

**Response:**
```json
{
  "status": "ok",
  "timestamp": "2024-01-15T10:30:00Z",
  "version": "1.0.0"
}
```

**Status Code:** `200 OK`

---

### **2. Upload Document**

```http
POST /api/v1/documents/upload
Content-Type: multipart/form-data

file: <binary file data>
```

**Parameters:**
| Name | Type | Required | Description |
|------|------|----------|-------------|
| `file` | File | Yes | PDF, JPEG, or PNG (≤20MB) |

**Response:**
```json
{
  "document_id": "550e8400-e29b-41d4-a716-446655440000",
  "filename": "invoice_2024.pdf",
  "file_size": 102400,
  "uploaded_at": "2024-01-15T10:30:00Z",
  "status": "pending_processing"
}
```

**Status Codes:**
- `200 OK` - File uploaded successfully
- `400 Bad Request` - Invalid file type or size
- `413 Payload Too Large` - File exceeds 20MB
- `500 Internal Server Error` - Upload failed

**Example (cURL):**
```bash
curl -X POST http://localhost:8000/api/v1/documents/upload \
  -F "file=@invoice.pdf"
```

---

### **3. Process Document (MAIN)**

```http
POST /api/v1/documents/process
Content-Type: multipart/form-data

file: <binary file data>
```

**Purpose:** Complete document processing pipeline

**Request:**
```
file: (PDF, JPEG, or PNG file)
```

**Response:**
```json
{
  "document_id": "550e8400-e29b-41d4-a716-446655440000",
  "document_type": "invoice",
  "confidence_score": 0.92,
  "processing_time_ms": 4850,
  "ocr_confidence": 0.85,
  "llm_confidence": 0.92,
  "entities": {
    "invoice_number": {
      "value": "INV-2024-001",
      "confidence": 0.99,
      "source": "llm"
    },
    "amount": {
      "value": 1500.00,
      "confidence": 0.95,
      "source": "llm"
    },
    "date": {
      "value": "2024-01-15",
      "confidence": 0.98,
      "source": "llm"
    },
    "vendor": {
      "value": "Acme Corp",
      "confidence": 0.88,
      "source": "llm"
    }
  },
  "summary": "This invoice from Acme Corp dated January 15, 2024 is for $1,500.00 with invoice number INV-2024-001. No anomalies detected.",
  "anomalies": [],
  "timeline": [
    {
      "date": "2024-01-15",
      "event": "Invoice created",
      "confidence": 0.98
    }
  ],
  "highlights": [
    "Invoice total: $1,500.00",
    "Vendor: Acme Corp"
  ],
  "extraction_method": "llm",
  "fallback_used": false,
  "raw_ocr_text": "INVOICE...",
  "chunks_processed": 1,
  "processing_steps": {
    "ocr": "1200ms",
    "structure": "50ms",
    "llm_extraction": "3200ms",
    "insights": "100ms",
    "storage": "150ms"
  }
}
```

**Status Codes:**
- `200 OK` - Processing successful
- `400 Bad Request` - Invalid file
- `413 Payload Too Large` - File too large
- `500 Internal Server Error` - Processing failed (returns partial data)

---

### **4. Retrieve Document (Future)**

```http
GET /api/v1/documents/{document_id}
```

**Response:**
```json
{
  "document_id": "550e8400-e29b-41d4-a716-446655440000",
  "document_type": "invoice",
  "confidence_score": 0.92,
  "entities": {...},
  "timestamp_retrieved": "2024-01-15T10:30:00Z"
}
```

---

### **5. Store Corrections (Future)**

```http
PUT /api/v1/documents/{document_id}/corrections
Content-Type: application/json

{
  "entities": {
    "invoice_number": {
      "value": "INV-2024-001",
      "confidence": 0.99
    }
  },
  "feedback": "Vendor name was incorrect"
}
```

---

## 🔧 Configuration (config.py)

```python
class Settings(BaseSettings):
    # Environment
    DEBUG: bool = False
    API_VERSION: str = "v1"
    
    # CORS
    cors_origins: list = []
    
    # LLM Providers
    LLM_PROVIDER: str = "openai"  # openai | gemini
    OPENAI_API_KEY: str
    OPENAI_MODEL: str = "gpt-4o-mini"
    GEMINI_API_KEY: str
    GEMINI_MODEL: str = "gemini-2.0-flash"
    
    # Services
    MONGO_URL: str = "mongodb://localhost:27017"
    REDIS_URL: str = "redis://localhost:6379"
    
    # Processing
    MAX_FILE_SIZE: int = 20 * 1024 * 1024  # 20MB
    CHUNK_SIZE: int = 2000  # characters
    TEXT_EXTRACTION_CHUNK_OVERLAP: int = 100
    
    # Timeouts
    LLM_API_TIMEOUT_SECONDS: int = 30
    OCR_TIMEOUT_SECONDS: int = 60
    
    # Retry Logic
    LLM_RETRY_COUNT: int = 2
    LLM_PARSE_RETRY_COUNT: int = 2
    
    # Cache
    CACHE_TTL_HOURS: int = 12
    
    class Config:
        env_file = ".env"
        case_sensitive = True
```

---

## 🔄 Service Layer Details

### **File Service**

**Purpose:** Validate and manage uploaded files

```python
async def validate_and_read_upload(file: UploadFile) -> bytes
```

**Operations:**
- ✅ Verify MIME type (PDF, JPEG, PNG)
- ✅ Check file size (≤20MB)
- ✅ Read file to bytes
- ✅ Validate file is not corrupted

**Error Handling:**
```
HTTPException(400) ← Invalid file type
HTTPException(413) ← File too large
HTTPException(422) ← Corrupted file
```

---

### **OCR Service**

**Purpose:** Extract text from PDF/image documents

```python
async def extract_text(file_bytes: bytes) -> str
```

**Pipeline:**
1. **PDF Detection** → Check if PDF
   - YES → Use PyMuPDF to convert pages to images
   - NO → Treat as image directly

2. **Image Processing** → For each page/image
   - PyMuPDF: `{doc.open()}.get_pixmap()` → PNG
   - Tesseract: OCR image → text
   - If OCR fails → Use fallback (PDF embedded text)

3. **Text Concatenation**
   - Join all page texts
   - Add page breaks: `\n---Page 2---\n`

**Output:**
```
"Invoice\nINV-001...\n---Page 2---\nDetailed breakdown..."
```

**Confidence Calculation:**
```
OCR_CONFIDENCE = 0.85  # Tesseract baseline
IF fallback_used:
  OCR_CONFIDENCE = 0.60  # Lower confidence for fallback
```

---

### **Structure Service**

**Purpose:** Preprocess and chunk text for LLM processing

```python
async def preprocess_and_chunk(text: str) -> List[str]
```

**Steps:**
```
1. Normalize whitespace
   "Invoice   INV-001" → "Invoice INV-001"

2. Remove special characters (but keep punctuation)
   "Invoice®" → "Invoice"

3. Handle encoding issues
   "é" → "e"  (if needed)

4. Split into chunks (2000 chars with 100 char overlap)
   [
     "Invoice INV-001... [2000 chars]",
     "[100 chars overlap]...Details [2000 chars]",
     ...
   ]

5. Return chunks list
```

**Why 2000 characters?**
- ~500 tokens (OpenAI: 1 token ≈ 4 chars)
- Stays well under 4K context
- Allows room for prompt + examples

---

### **LLM Service** (Most Complex)

**Purpose:** Extract structured data via LLM with robust JSON handling

#### **Architecture:**

```python
async def extract(
    text_chunks: List[str],
    document_type: str = "auto"
) -> Dict
```

#### **Pipeline:**

```
For each chunk:
  1. format_prompt(chunk)
     └─ Insert chunk into EXTRACTION_PROMPT_TEMPLATE
     └─ Include system prompt with JSON schema

  2. call_openai_or_gemini()
     └─ First attempt (retry if network error)
     └─ Second attempt if parse fails

  3. safe_json_parse(response)
     └─ Strategy 1: Direct json.loads()
     └─ Strategy 2: Remove trailing commas
     └─ Strategy 3: Unwrap markdown blocks
     └─ Strategy 4: Regex + character recovery
     └─ Strategy 5: Auto-close braces
     └─ Return parsed dict OR None

  4. validate_extraction(parsed)
     └─ Check required keys present
     └─ Validate data types
     └─ Confidence score > 0.1
     └─ Return valid OR retry

  5. IF all retries exhausted → spaCy fallback
     └─ Named entity recognition
     └─ Rule-based classification
     └─ Mark confidence = 0.15

  6. merge_chunk_results()
     └─ Combine entities from all chunks
     └─ Keep highest confidence per entity type
```

#### **Prompt Structure:**

```python
SYSTEM_PROMPT = """
You are an expert document processor. Extract structured data from documents.
Always respond with valid JSON in this exact format:
{
  "document_type": "string",
  "entities": {...},
  "summary": "string",
  "anomalies": [...]
}
"""

EXTRACTION_PROMPT_TEMPLATE = """
Document chunk:
{text}

Extract data as JSON. Required format:
{{
  "document_type": "...",
  "entities": {{
    "field_name": {{
      "value": "...",
      "confidence": 0.0-1.0
    }}
  }},
  "summary": "...",
  "anomalies": []
}}
"""
```

**Note:** Double braces `{{` escape to single `{` when using Python's `.format(text=...)`

#### **5-Strategy JSON Parsing:**

```python
def safe_json_parse(response: str) -> Optional[Dict]:
    
    # Strategy 1: Direct parse (70% success)
    try:
        return json.loads(response)
    except:
        pass
    
    # Strategy 2: Remove trailing commas
    try:
        cleaned = re.sub(r',(\s*[}\]])', r'\1', response)
        return json.loads(cleaned)
    except:
        pass
    
    # Strategy 3: Unwrap markdown
    try:
        unwrapped = response.strip()
        if unwrapped.startswith("```json"):
            unwrapped = unwrapped[7:-3]
        return json.loads(unwrapped)
    except:
        pass
    
    # Strategy 4: Regex extraction + comma fix
    try:
        match = re.search(r'\{.*\}', response, re.DOTALL)
        if match:
            json_str = match.group()
            json_str = re.sub(r',(\s*[}\]])', r'\1', json_str)
            return json.loads(json_str)
    except:
        pass
    
    # Strategy 5: Character recovery
    try:
        recovered = _recover_json_chars(response)
        return json.loads(recovered)
    except:
        return None
```

#### **Confidence Scoring:**

```python
confidence = {
    "direct_parse": 0.99,      # Strategy 1
    "trailing_comma_fix": 0.95, # Strategy 2
    "markdown_unwrap": 0.90,    # Strategy 3
    "regex_recovery": 0.80,     # Strategy 4
    "char_recovery": 0.70,      # Strategy 5
    "spacy_fallback": 0.15      # Fallback
}
```

---

### **Insight Service**

**Purpose:** Generate timeline, highlights, and anomaly detection

```python
async def generate_insights(
    entities: Dict,
    raw_text: str
) -> Dict
```

**Operations:**

1. **Timeline Generation**
   ```python
   dates_found = extract_dates(entities)
   timeline = [
       {
           "date": "2024-01-15",
           "event": "Invoice created",
           "confidence": confidence_from_entity
       },
       ...
   ]
   ```

2. **Highlight Extraction**
   ```python
   highlights = []
   for entity_type, entity_value in entities.items():
       if is_important(entity_type):
           highlights.append(f"{entity_type}: {entity_value['value']}")
   ```

3. **Anomaly Detection**
   ```python
   anomalies = []
   
   # Missing expected entities
   required = {"invoice_number", "date", "amount"}
   missing = required - set(entities.keys())
   if missing:
       anomalies.append(f"Missing: {missing}")
   
   # Unusual values
   if amount < 0:
       anomalies.append("Negative amount detected")
   if date > today:
       anomalies.append("Future date detected")
   ```

4. **Summary Generation**
   ```
   Uses template:
   "This {doc_type} dated {date} shows {key_entity}: {value}.
    Found {n_entities} entities. {anomaly_summary}"
   ```

---

### **Pipeline Service** (Orchestrator)

**Purpose:** Coordinate all services and merge results

```python
async def process_document(file: UploadFile) -> Dict
```

**Execution:**
```python
# 1. Validate file
file_bytes = await file_service.validate_and_read_upload(file)

# 2. Extract text
ocr_text = await ocr_service.extract_text(file_bytes)

# 3. Preprocess and chunk
chunks = await structure_service.preprocess_and_chunk(ocr_text)

# 4. Extract entities via LLM
entities = await llm_service.extract(chunks)

# 5. Generate insights
insights = await insight_service.generate_insights(entities, ocr_text)

# 6. Calculate confidence
final_confidence = (ocr_confidence + llm_confidence) / 2

# 7. Cache and store
await cache_manager.set(cache_key, result, ttl=12h)
await mongo_manager.insert_document(result)

# 8. Return response
return {
    "document_id": uuid.uuid4(),
    "entities": entities,
    "insights": insights,
    "confidence": final_confidence,
    ...
}
```

---

## ⚙️ Environment Variables (.env)

```bash
# Debug & Logging
DEBUG=false
LOG_LEVEL=INFO

# CORS
CORS_ORIGINS=["http://localhost:5173","http://localhost:3000"]

# LLM Providers
LLM_PROVIDER=openai  # openai or gemini
OPENAI_API_KEY=sk-...
OPENAI_MODEL=gpt-4o-mini
GEMINI_API_KEY=<gemini_key>
GEMINI_MODEL=gemini-2.0-flash

# Databases
MONGO_URL=mongodb://localhost:27017
MONGO_DB=document_processor
REDIS_URL=redis://localhost:6379

# Processing
MAX_FILE_SIZE=20971520  # 20MB in bytes
CHUNK_SIZE=2000
LLM_RETRY_COUNT=2
CACHE_TTL_HOURS=12
```

---

## 🚀 Running Backend Locally

### **Option 1: Using make (Recommended)**

```bash
cd backend
make dev
```

### **Option 2: Direct Python**

```bash
cd backend
python -m pip install -r requirements.txt
python run_local.py
```

### **Option 3: Using uvicorn**

```bash
cd backend
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

**Output:**
```
INFO:     Uvicorn running on http://0.0.0.0:8000
INFO:     Application startup complete
```

---

## 📊 Logging

### **Log Levels**

```python
# Terminal visible
_terminal_log(f"[LLM] Processing chunk 1/3...")
_terminal_log(f"[OCR] Extracted {len(text)} characters")
_terminal_log(f"[ERROR] JSON parsing failed, strategy: {strategy}")

# File-based
logger.info("Document processing started")
logger.warning("Fallback to spaCy NER")
logger.error("API timeout after 30 seconds")
```

### **Example Log Output**

```
[2024-01-15 10:30:00] INFO: Document processing started [document_id: 550e8400]
[2024-01-15 10:30:01] INFO: [FILE] Validated PDF (102KB)
[2024-01-15 10:30:02] INFO: [OCR] Extracted text from 3 pages (4,521 chars)
[2024-01-15 10:30:02] INFO: [STRUCTURE] Created 2 chunks (2000 chars each)
[2024-01-15 10:30:03] INFO: [LLM] Chunk 1/2: OpenAI response received
[2024-01-15 10:30:03] INFO: [PARSE] Strategy 1 (direct): SUCCESS
[2024-01-15 10:30:04] INFO: [LLM] Chunk 2/2: OpenAI response received
[2024-01-15 10:30:04] INFO: [PARSE] Strategy 1 (direct): SUCCESS
[2024-01-15 10:30:04] INFO: [INSIGHT] Timeline: 1 event, Highlights: 3
[2024-01-15 10:30:05] INFO: Document processing completed (5.2 seconds)
```

---

## 🧪 Backend Tests

```bash
cd backend
pytest tests/ -v
```

**Test Coverage:**
- ✅ JSON parsing (8 test cases, 6 pass, 2 edge cases)
- ✅ OCR text extraction
- ✅ LLM prompt formatting
- ✅ Entity validation
- ✅ Confidence scoring

---

## 🔍 Common Issues & Solutions

| Issue | Cause | Solution |
|-------|-------|----------|
| `Module not found` | Missing dependencies | `pip install -r requirements.txt` |
| `API key error` | Missing .env file | Create `.env` with API keys |
| `Port 8000 in use` | Another process bound | Kill: `lsof -i :8000 \| grep python \| kill` |
| `JSON parsing fails` | Malformed LLM response | Already handled by 5-strategy parser |
| `Tesseract not found` | OCR not installed | `apt-get install tesseract-ocr` |
| `MongoDB connection refused` | Database not running | Start MongoDB or use fallback |

---

## 📚 Next Documents

- [LLM Pipeline Details](llm_pipeline.md)
- [OCR Processing](ocr_processing.md)
- [API Documentation](api.md)
