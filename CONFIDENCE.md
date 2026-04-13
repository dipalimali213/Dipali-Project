# Confidence Scoring System

## 🎯 Overview

Confidence scoring provides transparency about extraction reliability. Each extracted entity receives a score (0.0-1.0) indicating how confident the system is in that extraction.

---

## 📊 Scoring Breakdown

### **Three-Level Confidence Calculation**

```
Final Confidence = (OCR Confidence × LLM Confidence × Entity Validation)

Example:
OCR: 0.85 (Tesseract quality)
LLM: 0.92 (Model output quality)
Validation: 1.0 (Passes all checks)
────────────────────────────
Final: 0.85 × 0.92 × 1.0 = 0.782
```

---

## 🔬 Component 1: OCR Confidence

### **Calculation**

```python
def calculate_ocr_confidence(text: str, extraction_method: str) -> float:
    """
    Tesseract OCR Confidence:
    - Direct Tesseract: 0.85 (good text extraction)
    - PDF embedded: 0.70 (less reliable)
    - Fallback method: 0.50 (degraded)
    """
    
    if extraction_method == "tesseract":
        base_confidence = 0.85
    elif extraction_method == "pdf_embedded":
        base_confidence = 0.70
    else:  # fallback
        base_confidence = 0.50
    
    # Adjust based on text quality
    if len(text) < 50:
        base_confidence *= 0.8  # Very short text less reliable
    
    if len(text) > 50000:
        base_confidence *= 0.95  # Long documents might have mixed quality
    
    return round(base_confidence, 2)
```

### **Mapping Extraction Methods**

| Method | Base Score | When Used |
|--------|-----------|-----------|
| Tesseract OCR | 0.85 | Primary: PDF/image text extraction |
| PDF Embedded Text | 0.70 | Fallback: When Tesseract fails |
| Empty (no text) | 0.30 | Critical fallback case |

### **Example Calculations**

```
Scenario 1: 3-page invoice with clear digital text
├─ Method: Tesseract OCR
├─ Text length: 4,521 characters
├─ Quality adjustment: ×0.98 (normal length)
└─ Final OCR confidence: 0.85 × 0.98 = 0.833 → 0.83

Scenario 2: Scanned image with poor resolution
├─ Method: Tesseract OCR (with errors)
├─ Text length: 2,150 characters
├─ Quality adjustment: ×0.85 (lower signal-to-noise)
└─ Final OCR confidence: 0.85 × 0.85 = 0.7225 → 0.72

Scenario 3: PDF with no embedded text (image-only)
├─ Method: PDF Embedded Fallback
├─ Text length: 0 characters (trigger)
├─ Quality adjustment: ×0.50 (very poor)
└─ Final OCR confidence: 0.70 × 0.50 = 0.35 → 0.35
```

---

## 🤖 Component 2: LLM Confidence

### **Calculation**

```python
def calculate_llm_confidence(
    extraction_source: str,
    validation_passed: bool,
    api_retries_used: int
) -> float:
    """
    LLM Confidence based on:
    - Extraction source (primary vs fallback)
    - Validation results
    - Number of retries needed
    """
    
    # Base score by extraction source
    if extraction_source == "llm":
        base_confidence = 0.92  # Primary LLM method
    elif extraction_source == "spacy":
        base_confidence = 0.15  # Fallback NER method
    else:
        base_confidence = 0.10  # Other fallback
    
    # Penalty for failed validation
    if not validation_passed:
        base_confidence *= 0.75
    
    # Penalty for retries used
    if api_retries_used == 2:
        base_confidence *= 0.90  # Used both retries
    elif api_retries_used == 4:
        base_confidence *= 0.70  # Used all parse strategies
    
    return round(base_confidence, 2)
```

### **Confidence by Extraction Method**

| Method | Base Score | Reason |
|--------|-----------|--------|
| OpenAI/Gemini (primary) | 0.92 | High-quality structured output |
| spaCy NER (fallback) | 0.15 | Basic entity recognition only |
| Rule-based extraction | 0.10 | Limited accuracy |
| Default/No extraction | 0.00 | No data |

### **Retry Penalties**

```
Good case (no retries needed):
├─ API call 1 succeeds
├─ JSON parsing strategy 1 succeeds
└─ Penalty: none (×1.0)
   Final: 0.92

Medium case (1 retry):
├─ API call 1 fails (timeout)
├─ API call 2 succeeds
├─ JSON parsing strategy 1 fails
└─ JSON parsing strategy 2 succeeds
   Penalty: ×0.90
   Final: 0.92 × 0.90 = 0.828

Poor case (multiple retries):
├─ API call 1: timeout
├─ API call 2: timeout
├─ Switch to spaCy fallback
└─ Penalty: ×0.70
   Final: 0.15 × 0.70 = 0.105
```

---

## ✅ Component 3: Entity-Level Confidence

### **Per-Entity Validation**

```python
def calculate_entity_confidence(
    entity_value: str,
    entity_type: str,
    extraction_method: str,
    validation_checks: Dict[str, bool]
) -> float:
    """
    Entity-specific confidence based on:
    - Entity type (some types more reliable)
    - Value characteristics
    - Validation results
    """
    
    # Type-specific base scores
    type_scores = {
        "invoice_number": 0.95,  # Usually clear, distinct
        "date": 0.90,            # Can be parsed programmatically
        "amount": 0.88,          # Numbers extractable
        "vendor": 0.75,          # Names variable format
        "description": 0.70,     # Free text, subjective
    }
    
    base_score = type_scores.get(entity_type, 0.70)
    
    # Adjust by extraction method
    if extraction_method == "llm":
        score = base_score
    elif extraction_method == "spacy":
        score = base_score * 0.30  # Much lower confidence
    else:
        score = base_score * 0.10
    
    # Validation penalties
    for check_name, passed in validation_checks.items():
        if not passed:
            if check_name == "type_valid":
                score *= 0.75  # Type mismatch is serious
            elif check_name == "format_valid":
                score *= 0.80  # Format issues reduce confidence
            elif check_name == "suspicious_value":
                score *= 0.85  # Unusual but possible
    
    return round(min(score, 1.0), 2)
```

### **Entity Type Confidence Baseline**

| Entity Type | Typical Confidence | Why? |
|------------|-------------------|------|
| invoice_number | 0.95 | Clear, alphanumeric, distinct |
| date | 0.90 | Structured format, parseable |
| amount | 0.88 | Numbers, can validate format |
| vendor | 0.75 | Name varies in format |
| recipient | 0.70 | Name, hard to verify |
| reference | 0.85 | Usually structured code |
| description | 0.60 | Free text, subjective |

---

## 🔀 Combined Confidence Calculation

### **Full Example: Invoice Processing**

```
Document: invoice_2024.pdf (3 pages)
OCR Method: Tesseract → 0.85 confidence
LLM Method: OpenAI → 0.92 confidence

Entities Extracted:
1. invoice_number: "INV-2024-001"
2. date: "2024-01-15"
3. amount: "1500.00"
4. vendor: "Acme Corp"

Per-Entity Confidence:

[invoice_number]
├─ Base score: 0.95 (type)
├─ LLM method: ×0.92
├─ No retries used: ×1.0
├─ Format valid: ✓
├─ Validation passed: ✓
└─ Final: 0.95 × 0.92 × 1.0 = 0.874 → 0.87

[date]
├─ Base score: 0.90 (type)
├─ LLM method: ×0.92
├─ No retries used: ×1.0
├─ Format valid: ✓ (ISO format)
├─ Validation passed: ✓
└─ Final: 0.90 × 0.92 × 1.0 = 0.828 → 0.83

[amount]
├─ Base score: 0.88 (type)
├─ LLM method: ×0.92
├─ No retries used: ×1.0
├─ Format valid: ✓ (numeric)
├─ Validation passed: ✓
└─ Final: 0.88 × 0.92 × 1.0 = 0.810 → 0.81

[vendor]
├─ Base score: 0.75 (type)
├─ LLM method: ×0.92
├─ No retries used: ×1.0
├─ Format valid: ✓
├─ Validation passed: ✓
└─ Final: 0.75 × 0.92 × 1.0 = 0.690 → 0.69

Overall Document Confidence:
(0.87 + 0.83 + 0.81 + 0.69) / 4 = 0.80
```

---

## 📈 Confidence Score Interpretation

### **User-Facing Score**

```
Score Range | Indicator | Meaning | Recommendation
─────────────────────────────────────────────────
0.90-1.00  | ✅ Excellent | Very high accuracy | Trust result
0.75-0.89  | ✓ Good      | Good accuracy      | Likely accurate
0.50-0.74  | ⚠ Medium    | Moderate accuracy  | Review results
0.25-0.49  | ⚠ Low       | Limited accuracy   | Manual review recommended
0.00-0.24  | ❌ Very Low | Very uncertain     | Unreliable - do not trust
```

### **Visual Representation (Frontend)**

```
Score: 0.92
█████████░ 92%  ✅ Excellent

Score: 0.65
██████░░░░ 65%  ⚠ Medium

Score: 0.15
█░░░░░░░░░ 15%  ❌ Very Low
```

---

## 🎨 Dynamic Scoring for Different Scenarios

### **Scenario 1: Perfect Extraction (No Fallbacks)**

```
OCR confidence:    0.85 (Tesseract)
LLM confidence:    0.92 (Primary)
Validation:        100% passed
Retries:           0 (optimal path)
────────────────────────────────
Result confidence: (0.85 + 0.92) / 2 = 0.885 → 0.89 🟢

Entity confidence: ~0.85-0.95 each
```

### **Scenario 2: One Retry (Fallback Once)**

```
OCR confidence:    0.85 (Tesseract, retry once)
LLM confidence:    0.92 × 0.90 (retry penalty) = 0.828
Validation:        95% passed
────────────────────────────────
Result confidence: (0.85 + 0.828) / 2 = 0.839 → 0.84 🟡

Entity confidence: ~0.75-0.85 each
```

### **Scenario 3: Multiple Failovers (spaCy Fallback)**

```
OCR confidence:    0.70 (PDF embedded text)
LLM confidence:    0.15 × 0.70 (spaCy + penalty) = 0.105
Validation:        70% passed
────────────────────────────────
Result confidence: (0.70 + 0.105) / 2 = 0.4025 → 0.40 🔴

Entity confidence: ~0.15-0.25 each
Status: "Fallback method used"
```

---

## 🔧 Confidence Adjustment Rules

### **Lower Confidence When:**

```python
# Text quality issues
if ocr_errors > 5:
    confidence *= 0.8

# Document characteristics
if document_length < 100:
    confidence *= 0.85  # Too short to assess
if document_length > 10000:
    confidence *= 0.9   # Mixed quality risk

# Extraction method indicators
if fallback_used:
    confidence *= 0.3   # Severe penalty
if api_retries_used == max_retries:
    confidence *= 0.7   # Multiple failures

# Validation failures
if missing_required_fields:
    confidence *= 0.6
if unusual_values_detected:
    confidence *= 0.8
if date_validation_fails:
    confidence *= 0.7
```

### **Raise Confidence When:**

```python
# Positive signals
if validation_passed_all_checks:
    confidence *= 1.0  # No change (good)
if entity_value_matches_pattern:
    confidence *= 1.02  # Small boost
if cross_validation_consistent:
    confidence *= 1.03  # Multiple sources agree
```

---

## 📊 Response Example with Confidence Scores

```json
{
  "document_id": "550e8400-e29b-41d4-a716-446655440000",
  "document_type": "invoice",
  "overall_confidence": 0.87,
  "ocr_confidence": 0.85,
  "llm_confidence": 0.92,
  
  "entities": {
    "invoice_number": {
      "value": "INV-2024-001",
      "confidence": 0.98,
      "source": "llm"
    },
    "date": {
      "value": "2024-01-15",
      "confidence": 0.96,
      "source": "llm"
    },
    "amount": {
      "value": 1500.00,
      "confidence": 0.94,
      "source": "llm"
    },
    "vendor": {
      "value": "Acme Corp",
      "confidence": 0.88,
      "source": "llm"
    }
  },
  
  "confidence_details": {
    "extraction_method": "llm",
    "fallback_used": false,
    "validation_status": "passed",
    "api_retries_used": 0,
    "parse_strategies_used": 1
  }
}
```

---

## 🎓 Confidence in Practice

### **Good Decision Making**

```
Score 0.92: "Invoice processed successfully"
└─ Action: Auto-process, minimal human review

Score 0.65: "Invoice processed with moderate confidence"
└─ Action: Flag for human review, show to auditor

Score 0.15: "Document could not be processed reliably"
└─ Action: Fail gracefully, request manual entry
```

---

## 📚 Related Documents

- [LLM Pipeline (JSON Parsing)](LLM_PIPELINE.md)
- [Error Handling (Fallback Strategy)](ERROR_HANDLING.md)
- [Insights Generation](INSIGHTS.md)
