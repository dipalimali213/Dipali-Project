# System Architecture & Design

## 📐 Complete System Architecture

The Intelligent Document Processing & Insight Generator is a **modular, async-first architecture** designed for reliability, scalability, and production-grade performance.

---

## 🏗️ Component Architecture

### **Layer 1: Frontend (React + Vite)**
```
┌────────────────────────────────────┐
│   React Components                  │
├────────────────────────────────────┤
│ - Upload Interface (FileInput)      │
│ - Results Panel (EntityDisplay)     │
│ - Timeline Visualization (Recharts) │
│ - Confidence Indicators             │
└────────────────────────────────────┘
         ↓
┌────────────────────────────────────┐
│   API Integration (Axios)           │
│ - HTTP requests to backend          │
│ - Error handling & retries          │
│ - Form data serialization           │
└────────────────────────────────────┘
```

### **Layer 2: Backend API (FastAPI)**
```
┌────────────────────────────────────────────────────────┐
│           FastAPI Application (Async)                  │
├────────────────────────────────────────────────────────┤
│ Middleware:                                            │
│ - CORS (Cross-Origin Resource Sharing)                │
│ - Exception handlers                                  │
│ - Logging integration                                 │
├────────────────────────────────────────────────────────┤
│ Routes (/api/v1/):                                    │
│ - POST /health → Health check                         │
│ - POST /documents/upload → File upload metadata       │
│ - POST /documents/process → Full pipeline execution   │
│ - GET  /documents/{id} → Retrieve stored result       │
│ - PUT  /documents/{id}/corrections → Store feedback   │
└────────────────────────────────────────────────────────┘
```

### **Layer 3: Service Layer (Business Logic)**
```
┌──────────────────────────────────────────────────────┐
│              Pipeline Service (Orchestrator)         │
│  - Coordinates all services                          │
│  - Merges partial results                            │
│  - Handles errors gracefully                         │
└──────────────────────────────────────────────────────┘
            ↓           ↓           ↓
    ┌─────────────┬─────────────┬─────────────┐
    │   OCR       │   LLM       │   Insight   │
    │  Service    │  Service    │  Service    │
    └─────────────┴─────────────┴─────────────┘
         ↓               ↓               ↓
    ┌─────────────┬─────────────┬─────────────┐
    │ File        │ Structure   │ Cache       │
    │ Service     │ Service     │ Manager     │
    └─────────────┴─────────────┴─────────────┘
```

---

## 🔄 Complete Data Pipeline

### **Request Flow**

```
Client Upload
    ↓
[Frontend] POST /documents/process (FormData with file)
    ↓
[CORS Middleware] Verify origin
    ↓
[File Service] Validate file (type, size)
    ↓ (SUCCESS)
    ├─→ [OCR Service] Extract text
    │       ├─→ [PyMuPDF] Convert PDF to images
    │       ├─→ [Tesseract] Extract text
    │       └─→ [Fallback] Use embedded PDF text
    ├─→ [Structure Service] Preprocess & chunk
    │       ├─→ Normalize text
    │       ├─→ Split by 2000 chars
    │       └─→ Handle multi-page
    ├─→ [LLM Service] Extract entities & structure
    │       ├─→ Format prompt with chunk
    │       ├─→ Call Gemini/GPT API
    │       ├─→ Parse JSON (5-strategy safe parse)
    │       ├─→ Retry if needed (2 API × 2 parse)
    │       ├─→ Validate payload
    │       └─→ Fallback to spaCy NER if failed
    ├─→ [Insight Service] Generate insights
    │       ├─→ Build timeline from dates
    │       ├─→ Extract highlights
    │       ├─→ Detect anomalies
    │       └─→ Calculate confidence
    ├─→ [Cache Manager] Store in Redis
    │       └─→ 12-hour TTL
    ├─→ [Mongo Manager] Store in MongoDB
    │       └─→ Full document history
    ↓
[Response] Return complete JSON to frontend
    ↓
[Frontend] Parse & display results
    ↓
User sees dashboard with insights
```

---

## 🔀 Component Interactions

### **1. File Service ↔ Pipeline Service**
```
[Pipeline] "Process this file"
    ↓
[File Service]
├─ validate_and_read_upload(file)
│  ├─ Check MIME type (PDF, JPEG, PNG)
│  ├─ Check file size (≤20MB)
│  └─ Return bytes or raise HTTPException
└─ save_upload_temporarily(file)
   ├─ Save to temp directory
   ├─ Generate UUID filename
   └─ Return path + bytes
    ↓
[Pipeline] "OCR this content"
```

### **2. OCR Service ↔ Structure Service**
```
[OCR Service] Extract text
├─ PyMuPDF: PDF → [Page 1, Page 2, ...]
├─ Tesseract: Image → "Invoice INV-001..."
├─ Fallback: OCR empty? → Use PDF embedded text
└─ Return: full_text (concatenated)
    ↓
[Structure Service] Preprocess
├─ Remove extra whitespace
├─ Normalize encoding
├─ Split into chunks (2000 chars each)
│  └─ For 5-page document: chunk[1..n]
└─ Return: chunks list
    ↓
[LLM Service] "Process each chunk"
```

### **3. LLM Service ↔ Fallback Handler (spaCy)**
```
[LLM Service] Process chunk
├─ Format prompt with chunk text
├─ Call Gemini/GPT API
├─ Safe JSON parse (5 strategies)
├─ Validate payload
│   └─ Required keys present?
│   └─ Correct types?
└─ IF SUCCESS: Return parsed dict
    ↓
[Pipeline] Merge results
    ↓
IF FAILED (after 2 retries):
├─ spaCy fallback (NER extraction)
├─ Rule-based classification
├─ Set confidence_score = 0.15
└─ Return partial_extraction
    ↓
[Pipeline] Merge with LLM results
├─ Preserve LLM entities
├─ Fill missing with spaCy
└─ Mark anomaly: "LLM extraction failed"
```

### **4. Insight Service ↔ Confidence Scorer**
```
[Insight Service] Generate insights
├─ Extract dates from entities
├─ Build timeline: {date → events list}
├─ Extract highlights from summary
├─ Detect anomalies
│  ├─ Missing expected entities?
│  ├─ Unusual values?
│  └─ Add to anomalies list
└─ Calculate confidence
    ↓
[Confidence Scorer]
├─ OCR confidence: 0.85 (Tesseract quality)
├─ LLM confidence: 0.92 (model output)
├─ Combined: (0.85 + 0.92) / 2 = 0.885
└─ Return final_score
```

---

## 📊 Data Flow Diagram (Detailed)

```
                    ┌─────────────────────┐
                    │  Frontend (React)   │
                    │  http://localhost   │
                    │  :5173              │
                    └──────────┬──────────┘
                               │ POST /documents/process
                               │ (FormData: file)
                               ↓
                    ┌─────────────────────┐
                    │  FastAPI Backend    │
                    │  http://localhost   │
                    │  :8000              │
                    └──────────┬──────────┘
                               │
                ┌──────────────┼──────────────┐
                ↓              ↓              ↓
        ┌─────────────┐ ┌─────────────┐ ┌─────────────┐
        │   File      │ │   OCR       │ │  Structure  │
        │  Service    │ │  Service    │ │  Service    │
        └──────┬──────┘ └──────┬──────┘ └──────┬──────┘
               │                │               │
        ✓Validate     ├─→ PyMuPDF    ✓Preprocess
        ✓File size    ├─→ Tesseract  ✓Normalize
        ✓MIME type    └─→ Fallback   ✓Chunk
               │                │               │
               └────────────────┴───────────────┘
                                │
                         (full_text, chunks)
                                │
                    ┌───────────▼────────────┐
                    │    LLM Service         │
                    ├────────────────────────┤
                    │ For each chunk:        │
                    │ 1. Format prompt       │
                    │ 2. Call API (retry x2) │
                    │ 3. Parse JSON (5-way)  │
                    │ 4. Validate payload    │
                    │ 5. OR fallback to      │
                    │    spaCy NER           │
                    └───────────┬────────────┘
                                │
                         (extracted_data)
                                │
                    ┌───────────▼────────────┐
                    │  Insight Service       │
                    ├────────────────────────┤
                    │ - Build timeline       │
                    │ - Extract highlights   │
                    │ - Detect anomalies     │
                    │ - Calculate confidence │
                    └───────────┬────────────┘
                                │
                         (insights)
                                │
                ┌───────────────┼───────────────┐
                ↓               ↓               ↓
        ┌─────────────┐ ┌─────────────┐ ┌─────────────┐
        │   Redis     │ │  MongoDB    │ │  Response   │
        │   Cache     │ │  Document   │ │  JSON       │
        │  (12hrs)    │ │  Store      │ │             │
        └─────────────┘ └─────────────┘ └──────┬──────┘
                                                │
                                    {"doc_type": "invoice",
                                     "entities": {...},
                                     "summary": {...},
                                     "confidence": 0.92}
                                                │
                                    ┌───────────↓────────────┐
                                    │  Frontend Display      │
                                    │  - Show entities       │
                                    │  - Timeline chart      │
                                    │  - Highlights          │
                                    │  - Confidence badge    │
                                    └────────────────────────┘
```

---

## 🎯 Design Decisions & Trade-offs

### **1. MonoDB vs SQL Database**

| Decision | Reasoning |
|----------|-----------|
| **Chose:** MongoDB | Documents varied structure (different entity types)|
| **Flexibility** | Flexible schema for different document types |
| **Scalability** | Horizontal sharding for large datasets |
| **Trade-off** | No ACID transactions, but not needed here |

### **2. Redis Caching Strategy**

| Decision | Reasoning |
|----------|-----------|
| **Chose:** 12-hour TTL cache | Documents don't change frequently |
| **Cache key:** Hash of document content | Prevents duplicate processing |
| **Trade-off** | Manual cache invalidation if document corrected |

### **3. Chunking Over Full Document**

| Decision | Reasoning |
|----------|-----------|
| **Chose:** 2000-char chunks | Respects LLM token limits (~500 tokens) |
| **Parallel processing** | Can process chunks independently (scalable) |
| **Merge logic** | Intelligent merging of chunk results |
| **Trade-off** | May miss cross-page relationships (rare) |

### **4. 5-Strategy JSON Parsing**

| Decision | Reasoning |
|----------|-----------|
| **Chose:** Multiple fallback strategies | LLMs frequently return malformed JSON |
| **Strategy 1:** Direct parsing (fast path) | Works 70% of the time |
| **Strategies 2-5:** Progressive recovery | Handles trailing commas, markdown, truncation |
| **Trade-off** | Slightly slower (~100ms for recovery), but 90%+ success |

### **5. spaCy NER Fallback**

| Decision | Reasoning |
|----------|-----------|
| **Chose:** spaCy for LLM fallback | Never crashes, always extracts basic entities |
| **Offline capability** | Works without API access |
| **Confidence scoring** | Sets low score (0.15) to indicate fallback |
| **Trade-off** | Less sophisticated than LLM, but reliable |

### **6. Async/Await Architecture**

| Decision | Reasoning |
|----------|-----------|
| **Chose:** AsyncIO + FastAPI | Better resource utilization |
| **Concurrent uploads** | Multiple documents processing simultaneously |
| **Non-blocking I/O** | Doesn't waste CPU on I/O waits |
| **Trade-off** | More complex debugging, must avoid sync calls |

---

## 🔒 Error Handling Strategy

### **Hierarchical Fallback**

```
┌─────────────────────────────────┐
│  Primary: LLM (Gemini/GPT)      │
│  Try: 2 API attempts            │
│  If JSON parsing fails:         │
│  Try: 5 parsing strategies      │
│  Then: Retry entire pipeline    │
│  (2 parse attempts total)       │
└──────────────┬──────────────────┘
               │ (If all fail)
               ↓
┌──────────────────────────────────┐
│  Secondary: spaCy NER Fallback   │
│  - Entity extraction (basic)      │
│  - Rule-based classification      │
│  - Confidence: 0.15 (fallback)   │
└──────────────────────────────────┘
               │ (If both fail)
               ↓
┌──────────────────────────────────┐
│  Tertiary: Return Partial Data   │
│  - Whatever was extracted        │
│  - Mark anomalies                │
│  - Set confidence: 0.10          │
│  - Never crash or return null    │
└──────────────────────────────────┘
```

---

## 🚀 Scalability Considerations

### **Horizontal Scalability**

1. **Load Balancing**
   - Multiple FastAPI instances behind load balancer
   - Each instance processes independent documents
   - Shared MongoDB and Redis backends

2. **Async Processing**
   - Current: Synchronous pipeline
   - Future: Message queue (Celery + RabbitMQ)
   - Process documents in background jobs
   - Return job ID immediately

3. **Database Scaling**
   - MongoDB: Sharding by document_type or date
   - Redis: Cluster mode for distributed caching
   - Connection pooling (10-50 connections)

### **Vertical Scalability**

1. **Chunking Benefits**
   - Process chunks in parallel
   - Use `asyncio.gather()` for batch operations
   - Reduce per-request memory footprint

2. **Caching Strategy**
   - Cache LLM responses (most expensive)
   - Cache spaCy NER models in memory
   - Reuse Tesseract instance

### **Bottlenecks & Solutions**

| Bottleneck | Impact | Solution |
|-----------|--------|----------|
| LLM API latency | Slowest (~2-3s per call) | Parallel chunk processing, caching |
| Tesseract OCR | Medium (~1-2s per page) | GPU-accelerated OCR, pre-processing |
| MongoDB write | Low (~100ms) | Connection pooling, batch writes |
| Network latency | Medium | CDN for frontend, regional backends |

---

## 🔐 Security Considerations

### **Input Validation**
- File type whitelist (PDF, JPEG, PNG only)
- File size limits (20 MB max)
- MIME type verification
- Filename sanitization

### **API Security**
- CORS configured to allowed origins
- Rate limiting (not yet implemented, recommended)
- Input/output sanitization
- No sensitive data in logs (API keys masked)

### **Data Protection**
- Temporary files cleaned up automatically
- MongoDB documents include only necessary fields
- Cache keys don't expose business data
- Delete endpoints for privacy

### **Credential Management**
- API keys in `.env` (never in code)
- Keys masked in logs: `sk...xxxx`
- Separate service accounts for testing
- No credentials in error messages

---

## 📈 Performance Metrics

### **Typical Request Timeline**

```
Upload (100KB PDF)
├─ File validation: 10ms
├─ OCR (3 pages): 1500-2000ms
│  └─ PyMuPDF + Tesseract
├─ Text preprocessing: 50ms
├─ LLM extraction (2 chunks): 3000-4000ms
│  └─ ~1500-2000ms per chunk (API latency)
├─ Insight generation: 100ms
├─ MongoDB write: 100-200ms
├─ Redis cache write: 50ms
└─ Total: 4800-6400ms (~5 seconds)
```

### **Resource Usage**

| Component | Memory | CPU | Network |
|-----------|--------|-----|---------|
| FastAPI instance | ~150-200MB | Low (idle) | 1-5Mbps per request |
| MongoDB connection pool | ~50MB | Minimal | ~100-500KB per write |
| Redis cache | ~10MB | Minimal | ~10-50KB per cache hit |
| Tesseract process | ~100-200MB | High | None (local) |
| LLM model in memory | N/A (API) | N/A | ~1-2MB per API call |

---

## 🔄 Deployment Architecture (Production Example)

```
┌──────────────────────────────────────┐
│      CloudFlare / CDN                │
│      (Caching, DDoS protection)      │
└───────────────┬──────────────────────┘
                │
┌───────────────▼──────────────────────┐
│      Load Balancer (HAProxy)         │
│      (SSL/TLS termination)           │
└───────────────┬──────────────────────┘
                │
      ┌─────────┼─────────┐
      ↓         ↓         ↓
┌──────────┐ ┌──────────┐ ┌──────────┐
│ FastAPI  │ │ FastAPI  │ │ FastAPI  │
│Instance1 │ │Instance2 │ │Instance3 │
│:8000    │ │:8001    │ │:8002    │
└────┬─────┘ └────┬─────┘ └────┬─────┘
     └────────┬───────┬────────┘
              │       │
         ┌────▼─┐  ┌──▼───────┐
         │MongoDB  │   Redis   │
         │Replica  │   Cache   │
         |Set      │  Cluster  │
         └────────┘ └──────────┘
```

---

## 🎯 Key Architecture Principles

1. **Loose Coupling** - Services independent, replaceable
2. **High Cohesion** - Related logic grouped together
3. **Graceful Degradation** - Never crashes, always returns valid response
4. **Horizontal Scalability** - Async processing, stateless services
5. **Observable** - Comprehensive logging, metrics, tracing
6. **Testable** - Clear dependencies, mockable services
7. **Maintainable** - Clean code, clear separation of concerns

**Next:** Read [backend.md](backend.md) for API implementation details.
