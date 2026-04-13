# Complete API Reference

## 📋 Overview

The API provides REST endpoints for document processing and result retrieval. All endpoints use JSON for request/response.

---

## 🌐 Base URL

```
http://localhost:8000/api/v1
```

For production, replace with your deployment URL.

---

## 📍 Endpoints

### **1. Health Check**

```http
GET /health
```

**Purpose:** Verify API is operational

**Response (200 OK):**
```json
{
  "status": "ok",
  "timestamp": "2024-01-15T10:30:00Z",
  "version": "1.0.0",
  "services": {
    "openai": "ok",
    "gemini": "unavailable",
    "mongodb": "unavailable",
    "redis": "ok"
  }
}
```

**Example:**
```bash
curl http://localhost:8000/api/v1/health
```

---

### **2. Process Document** ⭐ Main Endpoint

```http
POST /documents/process
Content-Type: multipart/form-data
```

**Purpose:** Process a document and extract data

**Request:**
```
Parameter: file (File)
  Name: "file"
  Type: Binary (PDF, JPEG, PNG)
  Max size: 20MB
  Required: Yes
```

**Request Example:**
```bash
curl -X POST http://localhost:8000/api/v1/documents/process \
  -F "file=@invoice.pdf"
```

**Response (200 OK):**
```json
{
  "document_id": "550e8400-e29b-41d4-a716-446655440000",
  "filename": "invoice.pdf",
  "file_size_bytes": 102400,
  "uploaded_at": "2024-01-15T10:30:00Z",
  "document_type": "invoice",
  "confidence_score": 0.92,
  "processing_time_ms": 4850,
  
  "ocr_details": {
    "ocr_confidence": 0.85,
    "extraction_method": "tesseract",
    "fallback_used": false,
    "text_length": 4521,
    "page_count": 3
  },
  
  "llm_details": {
    "llm_confidence": 0.92,
    "model_used": "gpt-4o-mini",
    "api_retries_used": 0,
    "parse_strategy_used": "direct",
    "fallback_used": false
  },
  
  "entities": {
    "invoice_number": {
      "value": "INV-2024-001",
      "confidence": 0.98,
      "source": "llm",
      "entity_type": "string"
    },
    "date": {
      "value": "2024-01-15",
      "confidence": 0.99,
      "source": "llm",
      "entity_type": "date"
    },
    "amount": {
      "value": 1500.00,
      "confidence": 0.94,
      "source": "llm",
      "entity_type": "number"
    },
    "vendor": {
      "value": "Acme Corp",
      "confidence": 0.88,
      "source": "llm",
      "entity_type": "string"
    },
    "due_date": {
      "value": "2024-01-30",
      "confidence": 0.92,
      "source": "llm",
      "entity_type": "date"
    }
  },
  
  "summary": "Invoice INV-2024-001 from Acme Corp dated January 15, 2024 for $1,500.00. Payment due by January 30, 2024. No anomalies detected.",
  
  "timeline": [
    {
      "date": "2024-01-15",
      "event": "Invoice created (INV-2024-001)",
      "confidence": 0.98
    },
    {
      "date": "2024-01-30",
      "event": "Payment due",
      "confidence": 0.92
    }
  ],
  
  "highlights": [
    "Invoice number: INV-2024-001",
    "Total amount: $1,500.00",
    "Date: 2024-01-15",
    "Vendor: Acme Corp",
    "Due date: 2024-01-30"
  ],
  
  "anomalies": [],
  
  "processing_details": {
    "chunks_processed": 2,
    "extraction_method": "llm",
    "fallback_used": false,
    "validation_status": "passed",
    "processing_steps": {
      "file_validation_ms": 10,
      "ocr_extraction_ms": 1500,
      "text_preprocessing_ms": 50,
      "llm_extraction_ms": 2200,
      "insight_generation_ms": 100,
      "database_storage_ms": 150
    }
  },
  
  "raw_ocr_text": "INVOICE\\nINV-2024-001\\nFrom: Acme Corp\\nTo: Customer Inc\\nDate: January 15, 2024\\nAmount: $1,500.00\\nDue: January 30, 2024\\n...full extracted text...",
  
  "metadata": {
    "api_version": "1.0.0",
    "timestamp": "2024-01-15T10:30:07Z",
    "region": "us-east-1"
  }
}
```

**Error Response (400 Bad Request):**
```json
{
  "error": "Invalid file type",
  "detail": "Allowed types: PDF, JPEG, PNG. Received: DOCX",
  "status": 400
}
```

**Error Response (413 Payload Too Large):**
```json
{
  "error": "File too large",
  "detail": "Maximum size: 20MB. Received: 45MB",
  "status": 413
}
```

**Error Response (500 Internal Server Error with Partial Data):**
```json
{
  "document_id": "550e8400-e29b-41d4-a716-446655440000",
  "error": "Partial processing completed",
  "detail": "LLM extraction failed, using spaCy fallback",
  "extraction_method": "spacy",
  "fallback_used": true,
  "confidence_score": 0.15,
  "entities": {
    "vendor": {
      "value": "Acme Corp",
      "confidence": 0.15,
      "source": "spacy"
    }
  },
  "summary": "Document processed via fallback method",
  "anomalies": [
    "LLM extraction failed after 4 retries",
    "OPENAI_API_KEY not configured"
  ],
  "status": 500,
  "note": "Partial extraction returned instead of error"
}
```

---

### **3. Upload Document** (Metadata Only)

```http
POST /documents/upload
Content-Type: multipart/form-data
```

**Purpose:** Upload file and get metadata without processing (future use)

**Request:**
```
file: Binary (PDF, JPEG, PNG)
```

**Response (200 OK):**
```json
{
  "document_id": "550e8400-e29b-41d4-a716-446655440000",
  "filename": "invoice.pdf",
  "file_size_bytes": 102400,
  "uploaded_at": "2024-01-15T10:30:00Z",
  "status": "pending_processing"
}
```

---

### **4. Retrieve Document** (Future)

```http
GET /documents/{document_id}
```

**Purpose:** Retrieve previously processed document

**Response (200 OK):**
```json
{
  "document_id": "550e8400-e29b-41d4-a716-446655440000",
  ...full document response...
}
```

**Error Response (404 Not Found):**
```json
{
  "error": "Document not found",
  "document_id": "invalid-id",
  "status": 404
}
```

---

### **5. Update Corrections** (Future)

```http
PUT /documents/{document_id}/corrections
Content-Type: application/json
```

**Purpose:** Store user corrections for feedback loop

**Request:**
```json
{
  "corrections": {
    "vendor": {
      "original": "Acme Corp",
      "corrected": "Acme Corporation",
      "reason": "Legal name correction"
    }
  },
  "feedback": "Vendor name was incorrectly extracted"
}
```

**Response (200 OK):**
```json
{
  "document_id": "550e8400-e29b-41d4-a716-446655440000",
  "corrections_stored": true,
  "timestamp": "2024-01-15T10:35:00Z"
}
```

---

## 🔄 Schema Definitions

### **Entity Schema**

```json
{
  "entity_name": {
    "value": "string | number | date",
    "confidence": 0.0-1.0,
    "source": "llm | spacy | ocr | embedded",
    "entity_type": "string | number | date | boolean"
  }
}
```

### **Timeline Event Schema**

```json
{
  "date": "YYYY-MM-DD",
  "event": "string",
  "confidence": 0.0-1.0,
  "source_entity": "entity_key"
}
```

---

## 📊 Status Codes

| Code | Meaning | When It Occurs |
|------|---------|----------------|
| **200** | OK | Successful processing (even with fallback) |
| **400** | Bad Request | Invalid file, wrong MIME type |
| **413** | Payload Too Large | File > 20MB |
| **422** | Unprocessable Entity | Corrupted file |
| **500** | Server Error | With partial data returned |
| **503** | Service Unavailable | All services down |

---

## 🔐 Rate Limiting (Future Implementation)

```
Rate limit: 100 requests per minute per IP
Rate limit headers:
  X-RateLimit-Limit: 100
  X-RateLimit-Remaining: 47
  X-RateLimit-Reset: 1705315207
```

---

## 🔑 Authentication (Future Implementation)

```http
POST /documents/process
Authorization: Bearer YOUR_API_KEY
```

---

## 💡 Usage Examples

### **Python (requests)**

```python
import requests

url = "http://localhost:8000/api/v1/documents/process"

with open("invoice.pdf", "rb") as f:
    files = {"file": f}
    response = requests.post(url, files=files)

data = response.json()
print(f"Confidence: {data['confidence_score']}")
print(f"Entities: {data['entities']}")
```

### **JavaScript (fetch)**

```javascript
const file = document.getElementById('fileInput').files[0];
const formData = new FormData();
formData.append('file', file);

fetch('http://localhost:8000/api/v1/documents/process', {
  method: 'POST',
  body: formData
})
.then(res => res.json())
.then(data => {
  console.log(`Confidence: ${data.confidence_score}`);
  console.log(`Entities:`, data.entities);
});
```

### **cURL**

```bash
# Basic request
curl -X POST http://localhost:8000/api/v1/documents/process \
  -F "file=@invoice.pdf"

# With verbose output
curl -v -X POST http://localhost:8000/api/v1/documents/process \
  -F "file=@invoice.pdf" | jq '.'

# Save response to file
curl -X POST http://localhost:8000/api/v1/documents/process \
  -F "file=@invoice.pdf" > response.json
```

### **Postman**

1. Create new POST request
2. URL: `http://localhost:8000/api/v1/documents/process`
3. Body → form-data
4. Key: `file`, Type: `File`, Value: Select PDF
5. Send

---

## ⚡ Performance Tips

1. **File size** - Smaller files = faster processing
2. **Document quality** - Clear text = better OCR
3. **Parallel uploads** - Queue multiple documents
4. **Caching** - Same document = cached result

---

## 🐛 Error Handling Best Practices

```python
def safe_api_call(file_path):
    try:
        with open(file_path, "rb") as f:
            files = {"file": f}
            response = requests.post(
                "http://localhost:8000/api/v1/documents/process",
                files=files,
                timeout=60
            )
        
        # Check for success
        if response.status_code == 200:
            data = response.json()
            if data.get('confidence_score', 0) >= 0.5:
                return data
            else:
                print(f"Low confidence: {data['confidence_score']}")
                return data
        
        # Handle errors
        elif response.status_code == 413:
            print("File too large")
        elif response.status_code == 400:
            print("Invalid file type")
        elif response.status_code == 500:
            # Partial data still returned
            data = response.json()
            print(f"Fallback used: {data.get('fallback_used')}")
            return data
        
    except requests.Timeout:
        print("Request timeout (>60s)")
    except Exception as e:
        print(f"Error: {str(e)}")
    
    return None
```

---

## 📚 Related Documents

- [Backend Implementation](BACKEND.md)
- [Setup & Installation](SETUP.md)
- [Architecture Overview](ARCHITECTURE.md)
