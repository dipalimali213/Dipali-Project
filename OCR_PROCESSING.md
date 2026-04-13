# OCR Processing Pipeline

## 📰 Overview

The OCR (Optical Character Recognition) pipeline extracts text from PDF and image documents with robust fallback mechanisms.

---

## 🏗️ OCR Architecture

```
Input File (PDF/JPEG/PNG)
    ↓
File Validation
├─ Check MIME type
├─ Verify file size
└─ Confirm not corrupted
    ↓
File Type Detection
├─ PDF? → PyMuPDF path
└─ Image? → Tesseract path
    ↓
┌───────────────────────────────────────┐
│ PDF Path (PyMuPDF)                   │
├───────────────────────────────────────┤
│ 1. Load PDF document                  │
│ 2. For each page:                     │
│    - Render to image (300 DPI)       │
│    - OCR with Tesseract              │
│    - Extract embedded text (fallback) │
│ 3. Concatenate all text              │
└───────────────────────────────────────┘
    ↓
┌───────────────────────────────────────┐
│ Image Path (Direct Tesseract)        │
├───────────────────────────────────────┤
│ 1. Load image                         │
│ 2. Preprocess (threshold, deskew)    │
│ 3. OCR with Tesseract                │
│ 4. Extract text                      │
└───────────────────────────────────────┘
    ↓
        Fallback Chain
┌─────────────────────────────────────┐
│ Primary: Tesseract OCR              │
│ Confidence: 0.85                    │
│ Success Rate: 90-95%               │
└──────────┬──────────────────────────┘
           │
    ┌──────▼──────────────────────┐
    │ Secondary: PDF embedded text│
    │ Confidence: 0.70           │
    │ Success Rate: 70%          │
    └──────┬───────────────────────┘
           │
    ┌──────▼──────────────────────┐
    │ Tertiary: Return empty      │
    │ Confidence: 0.30           │
    │ Anomaly: "No text extracted"│
    └─────────────────────────────┘
    ↓
Output: Extracted Text
```

---

## 🔧 PyMuPDF (PDF Processing)

### **Installation**

```bash
pip install pymupdf
```

### **PDF to Text Extraction**

```python
import fitz  # PyMuPDF

def extract_text_from_pdf(file_bytes: bytes) -> str:
    """Extract text from PDF using PyMuPDF"""
    
    text = ""
    
    try:
        # Open PDF from bytes
        pdf_doc = fitz.open(stream=file_bytes, filetype="pdf")
        
        # Process each page
        for page_num in range(len(pdf_doc)):
            page = pdf_doc[page_num]
            
            # Method 1: Get embedded text
            embedded_text = page.get_text()
            if embedded_text.strip():
                text += embedded_text
            
            # If no embedded text, try OCR approach
            else:
                # Render page to image
                pix = page.get_pixmap(matrix=fitz.Matrix(2, 2))  # 2x zoom
                img_bytes = pix.tobytes("png")
                
                # Process with Tesseract
                ocr_text = extract_with_tesseract(img_bytes)
                text += ocr_text
            
            # Add page break
            text += f"\n---Page {page_num + 1}---\n"
        
        pdf_doc.close()
        return text
    
    except Exception as e:
        print(f"[OCR] PDF extraction failed: {str(e)}")
        return ""
```

### **PyMuPDF Options**

| Feature | Code | Use Case |
|---------|------|----------|
| Zoom level | `fitz.Matrix(2, 2)` | Higher quality (slower) |
| DPI | `pix.n` | Image resolution |
| Embedded text | `page.get_text()` | Fast text extraction |
| Full document | `pdf_doc.is_pdf` | Validate PDF format |

---

## 🔍 Tesseract OCR

### **Installation**

```bash
# Windows
# Download from: https://github.com/UB-Mannheim/tesseract/wiki
# Install to: C:\Program Files\Tesseract-OCR

# macOS
brew install tesseract

# Linux
sudo apt-get install tesseract-ocr
```

### **Python Integration**

```bash
pip install pytesseract
```

### **OCR Extraction**

```python
import pytesseract
from PIL import Image
import io

def extract_with_tesseract(image_bytes: bytes) -> str:
    """Extract text from image using Tesseract"""
    
    try:
        # Load image from bytes
        image = Image.open(io.BytesIO(image_bytes))
        
        # Preprocess image
        image = preprocess_image(image)
        
        # Run OCR
        text = pytesseract.image_to_string(
            image,
            lang='eng',
            config='--psm 6'  # Assume single uniform text block
        )
        
        return text
    
    except Exception as e:
        print(f"[OCR] Tesseract extraction failed: {str(e)}")
        return ""

def preprocess_image(image: Image.Image) -> Image.Image:
    """Improve OCR accuracy through preprocessing"""
    
    import cv2
    import numpy as np
    
    # Convert to OpenCV format
    cv_image = cv2.cvtColor(np.array(image), cv2.COLOR_RGB2BGR)
    
    # 1. Grayscale
    gray = cv2.cvtColor(cv_image, cv2.COLOR_BGR2GRAY)
    
    # 2. Denoise
    denoised = cv2.fastNlMeansDenoising(gray, h=10)
    
    # 3. Threshold (binary)
    _, threshold = cv2.threshold(denoised, 150, 255, cv2.THRESH_BINARY)
    
    # 4. Deskew (rotate if tilted)
    deskewed = deskew_image(threshold)
    
    return Image.fromarray(deskewed)

def deskew_image(image: np.ndarray) -> np.ndarray:
    """Rotate image to correct skew"""
    
    import cv2
    
    # Detect edges
    edges = cv2.Canny(image, 50, 150)
    lines = cv2.HoughLines(edges, 1, np.pi/180, 200)
    
    if lines is None:
        return image
    
    # Calculate skew angle
    angles = []
    for line in lines:
        rho, theta = line[0]
        angle = np.degrees(theta) - 90
        angles.append(angle)
    
    if len(angles) > 0:
        avg_angle = np.median(angles)
        
        # Rotate to correct
        h, w = image.shape
        center = (w // 2, h // 2)
        rotation_matrix = cv2.getRotationMatrix2D(center, avg_angle, 1)
        rotated = cv2.warpAffine(image, rotation_matrix, (w, h))
        
        return rotated
    
    return image
```

### **Tesseract Configuration**

| Config | Code | Effect |
|--------|------|--------|
| Language | `lang='eng'` | English OCR |
| Page Segmentation Mode | `--psm 6` | Uniform text blocks |
| OEM (Engine Mode) | `--oem 3` | Default engine |
| Dpi | Via preprocessing | Image quality |

**PSM (Page Segmentation) Modes:**
```
0 = Orientation and script detection only
1 = Automatic page segmentation with OSD
3 = Fully automatic page segmentation (default)
6 = Uniform block of text
7 = Single text line
8 = Single word
11 = Sparse text
13 = Raw line
```

---

## 📊 Quality Metrics

### **OCR Accuracy Calculation**

```python
def calculate_ocr_quality(
    original_text: str,
    reference_text: str = None
) -> float:
    """
    Estimate OCR quality using heuristics:
    - Text length consistency
    - Character distribution
    - Format preservation
    """
    
    confidence = 0.85  # Default Tesseract confidence
    
    # Penalty: Very short text (likely misread)
    if len(original_text) < 50:
        confidence *= 0.70
    
    # Penalty: Unusual character distribution
    special_char_ratio = sum(1 for c in original_text if not c.isalnum()) / len(original_text)
    if special_char_ratio > 0.5:
        confidence *= 0.80  # Might be corrupted
    
    # Penalty: Missing spaces (unlikely but possible)
    if original_text.count(' ') < len(original_text) * 0.05:
        confidence *= 0.70
    
    # Enhancement: Contains expected patterns
    if any(pattern in original_text for pattern in ['Invoice', 'Date', 'Amount']):
        confidence *= 1.05  # Likely document format found
    
    return round(min(confidence, 1.0), 2)
```

---

## 🔄 Multi-Page Handling

### **PDF Page Processing**

```python
def extract_text_from_pdf_multipage(
    file_bytes: bytes,
    max_pages: int = None
) -> Tuple[str, Dict]:
    """
    Extract text from multi-page PDF
    
    Returns:
    - Full concatenated text
    - Metadata: page count, processing time, etc.
    """
    
    import time
    start_time = time.time()
    
    full_text = ""
    metadata = {
        "page_count": 0,
        "successful_pages": 0,
        "failed_pages": 0,
        "processing_time_ms": 0,
        "quality_by_page": {}
    }
    
    try:
        pdf_doc = fitz.open(stream=file_bytes, filetype="pdf")
        metadata["page_count"] = len(pdf_doc)
        
        for page_num in range(len(pdf_doc)):
            if max_pages and page_num >= max_pages:
                break
            
            page = pdf_doc[page_num]
            
            try:
                # Try embedded text first
                text = page.get_text()
                
                if not text.strip():
                    # Fall back to Tesseract
                    pix = page.get_pixmap(matrix=fitz.Matrix(1.5, 1.5))
                    img_bytes = pix.tobytes("png")
                    
                    text = extract_with_tesseract(img_bytes)
                    
                    if text:
                        metadata["quality_by_page"][page_num] = 0.70  # OCR fallback
                    else:
                        metadata["failed_pages"] += 1
                        continue
                else:
                    metadata["quality_by_page"][page_num] = 0.95  # Embedded text
                
                full_text += f"\n---Page {page_num + 1}---\n{text}"
                metadata["successful_pages"] += 1
            
            except Exception as e:
                print(f"[OCR] Page {page_num}: Failed - {str(e)}")
                metadata["failed_pages"] += 1
        
        pdf_doc.close()
        
        # Calculate metrics
        metadata["processing_time_ms"] = int((time.time() - start_time) * 1000)
        metadata["success_rate"] = metadata["successful_pages"] / metadata["page_count"]
        
        return full_text, metadata
    
    except Exception as e:
        print(f"[OCR] PDF open failed: {str(e)}")
        return "", metadata
```

---

## ⚠️ Limitations & Handling

### **Common OCR Challenges**

| Challenge | Effect | Mitigation |
|-----------|--------|-----------|
| Handwriting | 0% accuracy | Mark as anomaly, fallback |
| Colored backgrounds | 50-70% accuracy | Preprocess (threshold) |
| Skewed text | 30-50% accuracy | Deskew during preprocessing |
| Multiple languages | Poor accuracy | Detect language first |
| Low resolution | 20-50% accuracy | Upscale image (2-3x) |
| Scanned (poor quality) | 10-30% accuracy | Enhance contrast, denoise |

### **Fallback Strategy**

```python
def robust_text_extraction(file_bytes: bytes) -> Tuple[str, str]:
    """
    Robust extraction with fallback
    
    Returns:
    - Extracted text
    - Extraction method used (tesseract, embedded, fallback)
    """
    
    # Try Method 1: Direct Tesseract (if image)
    if is_image_file(file_bytes):
        text = extract_with_tesseract(file_bytes)
        if text.strip():
            return text, "tesseract"
    
    # Try Method 2: PyMuPDF (PDF processing)
    if is_pdf_file(file_bytes):
        text, metadata = extract_text_from_pdf_multipage(file_bytes)
        if text.strip():
            return text, "pymupdf"
    
    # Try Method 3: PyMuPDF embedded text only
    try:
        doc = fitz.open(stream=file_bytes, filetype="pdf")
        text = ""
        for page in doc:
            text += page.get_text()
        doc.close()
        if text.strip():
            return text, "embedded"
    except:
        pass
    
    # Fallback: Return empty string
    return "", "failed"
```

---

## 📈 Performance Optimization

### **Latency Breakdown**

```
Single page OCR breakdown:
├─ PDF page render: 150ms (PyMuPDF)
├─ Image preprocessing: 100ms (OpenCV)
├─ Tesseract OCR: 800-1000ms (depends on image quality)
└─ Text cleaning: 50ms
────────────────────────
Total per page: ~1100-1300ms

For 5-page document:
├─ Processing: 5 × 1100ms = 5,500ms (~5.5s)
├─ Plus overhead (parsing, storage): ~500ms
└─ Total: ~6 seconds
```

### **Optimization Strategies**

```python
# 1. Parallel page processing
from concurrent.futures import ThreadPoolExecutor

def parallel_extract(file_bytes, max_workers=4):
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = []
        for page_num in range(total_pages):
            future = executor.submit(extract_page, page_num)
            futures.append(future)
        
        results = [f.result() for f in futures]
    
    return concatenate_results(results)

# 2. Caching preprocessed images
@lru_cache(maxsize=100)
def preprocess_image_cached(image_hash: str):
    return preprocess_image(image)

# 3. Resolution adaptation
def adaptive_dpi(file_size_mb: int) -> float:
    if file_size_mb > 10:
        return 1.5  # Lower DPI for large files
    else:
        return 2.0  # Higher DPI for small files
```

---

## 🔍 Debugging OCR Issues

### **Common Problems & Solutions**

```python
# Problem: "tesseract not found"
# Solution: Add to PATH or use full path
pytesseract.pytesseract.pytesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'

# Problem: Poor OCR accuracy
# Solution: Preprocess aggressively
image = preprocess_image(image)
image = upscale_image(image, factor=2)

# Problem: Memory issues with large PDFs
# Solution: Process page by page, don't load entire PDF in memory
for page_num in range(page_count):
    page = pdf_doc[page_num]  # Load one page
    process_page(page)
    page = None  # Explicitly free

# Problem: Slow processing
# Solution: Use parallel processing
results = parallel_extract(file_bytes, max_workers=4)
```

---

## 📊 Quality Assurance

### **OCR Quality Tests**

```bash
# Test on sample documents
python tests/test_ocr.py -v

# Expected results:
# ✓ test_ocr_invoice.pdf: 0.92 accuracy
# ✓ test_ocr_receipt.jpg: 0.87 accuracy
# ✓ test_ocr_scanned.pdf: 0.65 accuracy (degraded but acceptable)
```

---

## 📚 Related Documents

- [Backend Implementation](BACKEND.md)
- [LLM Pipeline](LLM_PIPELINE.md)
- [Error Handling](ERROR_HANDLING.md)
