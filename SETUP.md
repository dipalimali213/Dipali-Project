# Setup & Installation Guide

## 🚀 Production-Ready Setup

This guide walks through setting up the Intelligent Document Processor on your local machine for development.

---

## 📋 Prerequisites

### **System Requirements**

```
Operating System: Windows 10+, macOS 11+, or Linux (Ubuntu 20.04+)
RAM: Minimum 4GB, Recommended 8GB+
Disk Space: 5GB free (for Python packages, models, databases)
Python: 3.8+ (tested on 3.10, 3.11)
```

### **Required Software**

```bash
# Check Python version
python --version  # Should be 3.8+

# Check pip
pip --version

# Install system dependencies (Linux/macOS)
# Ubuntu:
sudo apt-get update
sudo apt-get install python3-dev python3-pip

# macOS:
brew install python3
```

---

## 🔧 Backend Setup

### **Step 1: Install Python Dependencies**

```bash
cd backend
pip install -r requirements.txt
```

**Key Dependencies:**
```
fastapi==0.104.1          # Web framework
uvicorn==0.24.0          # ASGI server
python-multipart==0.0.6  # File uploads
pydantic==2.5.0          # Data validation
pymupdf==1.23.0          # PDF processing
pytesseract==0.3.10      # OCR
opencv-python==4.8.0     # Image processing
spacy==3.7.0             # NLP fallback
openai==1.3.0            # OpenAI API
google-generativeai==0.3 # Gemini API
pymongo==4.6.0           # MongoDB driver
redis==5.0.0             # Redis client
```

### **Step 2: Install Tesseract OCR** (Required)

#### **Windows**

1. Download installer: https://github.com/UB-Mannheim/tesseract/wiki
2. Install to default location: `C:\Program Files\Tesseract-OCR`
3. Verify:
   ```bash
   tesseract --version
   # Output: tesseract 5.x.x
   ```

#### **macOS**

```bash
brew install tesseract
# Verify
tesseract --version
```

#### **Linux (Ubuntu)**

```bash
sudo apt-get install tesseract-ocr
# Verify
tesseract --version
```

### **Step 3: Download spaCy Model**

```bash
python -m spacy download en_core_web_sm
```

**Output:**
```
✓ Pipeline 'en_core_web_sm' (3.7.1) installed to /path/to/en_core_web_sm
```

### **Step 4: Create Environment File (.env)**

Create `backend/.env`:

```bash
# Debug & Logging
DEBUG=false
LOG_LEVEL=INFO

# CORS (Frontend URL)
CORS_ORIGINS=["http://localhost:5173","http://localhost:3000"]

# LLM Providers (Choose one as primary)
LLM_PROVIDER=openai  # or gemini

# OpenAI Configuration
OPENAI_API_KEY=sk-...your-key...
OPENAI_MODEL=gpt-4o-mini

# Gemini Configuration (optional)
GEMINI_API_KEY=...your-key...
GEMINI_MODEL=gemini-2.0-flash

# Database Configuration
MONGO_URL=mongodb://localhost:27017
MONGO_DB=document_processor
REDIS_URL=redis://localhost:6379

# Processing Settings
MAX_FILE_SIZE=20971520  # 20MB
CHUNK_SIZE=2000
LLM_RETRY_COUNT=2
CACHE_TTL_HOURS=12
```

### **Step 5: Verify Backend Setup**

```bash
cd backend
python run_local.py
```

**Expected Output:**
```
INFO:     Uvicorn running on http://0.0.0.0:8000
INFO:     Application startup complete
```

---

## 🎨 Frontend Setup

### **Step 1: Install Node.js Dependencies**

```bash
cd frontend
npm install
```

**Key Dependencies:**
```
react==18.2.0             # UI framework
axios==1.6.0              # HTTP client
recharts==2.10.0          # Charts
tailwindcss==3.3.0        # CSS framework
vite==5.0.0               # Build tool
```

### **Step 2: Create Frontend .env**

Create `frontend/.env`:

```bash
VITE_API_BASE_URL=http://localhost:8000/api/v1
VITE_APP_NAME=Document Processor
VITE_APP_VERSION=1.0.0
```

### **Step 3: Verify Frontend Build**

```bash
npm run build
```

**Expected Output:**
```
✓ built in 2.5s
```

---

## 🗄️ Database Setup (Optional for Full Features)

### **MongoDB Setup**

#### **Docker Installation** (Recommended)

```bash
docker run -d \
  --name mongodb \
  -p 27017:27017 \
  -e MONGO_INITDB_ROOT_USERNAME=root \
  -e MONGO_INITDB_ROOT_PASSWORD=password \
  mongo:latest
```

#### **Local Installation** (Linux/macOS)

```bash
# macOS
brew tap mongodb/brew
brew install mongodb-community
brew services start mongodb-community

# Linux (Ubuntu)
sudo apt-get update
sudo apt-get install mongodb
sudo systemctl start mongodb
```

#### **Verify Connection**

```bash
python -c "import pymongo; print(pymongo.MongoClient('mongodb://localhost:27017').admin.command('ping'))"
```

**Expected Output:**
```
{'ok': 1.0}
```

### **Redis Setup**

#### **Docker Installation** (Recommended)

```bash
docker run -d \
  --name redis \
  -p 6379:6379 \
  redis:latest
```

#### **Local Installation**

**macOS:**
```bash
brew install redis
brew services start redis
```

**Linux:**
```bash
sudo apt-get install redis-server
sudo systemctl start redis-server
```

#### **Verify Connection**

```bash
redis-cli ping
# Output: PONG
```

---

## 🏃 Running the Application

### **Option 1: Separate Terminal Windows** (Recommended for Development)

**Terminal 1 (Backend):**
```bash
cd backend
python run_local.py
```

**Terminal 2 (Frontend):**
```bash
cd frontend
npm run dev
```

**Output:**
```
Backend:
INFO:     Uvicorn running on http://0.0.0.0:8000

Frontend:
VITE v5.0.0 ready in 245 ms
➜  Local:   http://localhost:5173/
```

### **Option 2: Using Docker Compose**

```bash
docker-compose up
```

**Services Started:**
- Frontend: http://localhost:5173
- Backend: http://localhost:8000
- MongoDB: localhost:27017
- Redis: localhost:6379

---

## ✅ Verification Checklist

After setup, verify everything works:

```bash
# 1. Backend health check
curl http://localhost:8000/api/v1/health
# Expected: {"status": "ok", ...}

# 2. Frontend loads
curl http://localhost:5173/
# Expected: HTML page with React app

# 3. Test API endpoint
curl -X POST http://localhost:8000/api/v1/documents/process \
  -F "file=@test_invoice.pdf"
# Expected: {document_id, entities, confidence, ...}

# 4. Check logs
# Backend terminal should show: [LLM] processing...
# Frontend console (F12): No CORS errors
```

---

## 🔑 API Key Configuration

### **Getting OpenAI API Key**

1. Visit https://platform.openai.com/account/api-keys
2. Click "Create new secret key"
3. Copy key to `.env`:
   ```
   OPENAI_API_KEY=sk-...
   ```
4. Verify:
   ```bash
   python -c "import openai; openai.api_key = 'sk-...'; print(openai.Model.list())"
   ```

### **Getting Gemini API Key**

1. Visit https://aistudio.google.com/app/apikey
2. Click "Create API Key"
3. Copy key to `.env`:
   ```
   GEMINI_API_KEY=...
   ```
4. Verify:
   ```bash
   python -c "import google.generativeai as genai; genai.configure(api_key='...')"
   ```

---

## 🐛 Troubleshooting

### **Backend Issues**

| Issue | Solution |
|-------|----------|
| `ModuleNotFoundError: No module named 'fastapi'` | Run `pip install -r requirements.txt` |
| `ConnectionRefusedError: [Errno 111] Connection refused` | MongoDB/Redis not running. Run `docker-compose up` |
| `tesseract not found` | Install tesseract (see Step 2) |
| `Port 8000 already in use` | Kill process: `lsof -i :8000 \| kill -9` |

### **Frontend Issues**

| Issue | Solution |
|-------|----------|
| `Cannot find module 'react'` | Run `npm install` in frontend dir |
| `CORS error in console` | Backend must be on port 8000 |
| `Blank page` | Check browser console (F12) for JS errors |
| `Port 5173 in use` | Change in `vite.config.js` or kill process |

### **Database Issues**

| Issue | Solution |
|-------|----------|
| `MongoDB connection refused` | Run `docker run -d -p 27017:27017 mongo` |
| `Redis connection refused` | Run `docker run -d -p 6379:6379 redis` |
| `Permission denied` | Use Docker (no local permissions needed) |

---

## 📦 Production Deployment

### **Using Docker**

```dockerfile
# Dockerfile for backend
FROM python:3.11-slim

WORKDIR /app
COPY backend/requirements.txt .
RUN pip install -r requirements.txt

COPY backend .
CMD ["python", "run_local.py"]
```

```bash
# Build & run
docker build -t document-processor-backend .
docker run -p 8000:8000 -e "OPENAI_API_KEY=sk-..." document-processor-backend
```

### **Cloud Deployment (AWS EC2 Example)**

```bash
# SSH into EC2 instance
ssh -i key.pem ubuntu@ec2-ip

# Install dependencies
sudo apt-get update
sudo apt-get install python3-pip tesseract-ocr

# Clone and setup
git clone https://github.com/yourrepo/document-processor
cd document-processor/backend

# Create env file with production keys
echo "OPENAI_API_KEY=sk-..." > .env

# Install and run
pip install -r requirements.txt
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```

---

## 🔐 Security Best Practices

1. **Never commit `.env` file**
   ```bash
   echo ".env" >> .gitignore
   ```

2. **Use environment secrets in CI/CD**
   ```yaml
   # GitHub Actions example
   - name: Set up environment
     env:
      OPENAI_API_KEY: ${{ secrets.OPENAI_API_KEY }}
   ```

3. **Restrict API keys by usage**
   - OpenAI: Set fine-grained API key limits
   - Gemini: Use OAuth 2.0 for user authentication

4. **Enable HTTPS in production**
   ```bash
   # Use Let's Encrypt for SSL
   sudo apt-get install certbot
   ```

---

## 📚 Next Steps

1. **Manual Testing**: Upload a test PDF and verify extraction
2. **Integration Tests**: Run `pytest tests/` to validate
3. **Production Setup**: Deploy using Docker Compose or Kubernetes
4. **Monitoring**: Set up error tracking (Sentry, DataDog)

---

## 🆘 Getting Help

- **Backend logs**: Check terminal output from `python run_local.py`
- **Frontend errors**: Open browser DevTools (F12) → Console
- **API errors**: Use cURL to test endpoints directly
- **Database issues**: Check Docker logs: `docker logs mongodb`

**For more help, see:**
- [Backend Documentation](BACKEND.md)
- [Architecture Overview](ARCHITECTURE.md)
- [Error Handling Guide](ERROR_HANDLING.md)
