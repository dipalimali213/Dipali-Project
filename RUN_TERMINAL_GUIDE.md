# Run Guide (Terminal)

This guide shows exactly how to run backend and frontend from terminal, and how to activate the Python virtual environment.

## 1. Open project folder

```powershell
cd "d:\Dipali Project"
```

## 2. Backend setup and run (Windows PowerShell)

### Create virtual environment (first time only)

```powershell
cd .\backend
python -m venv .venv
```

### Activate virtual environment

```powershell
.\.venv\Scripts\Activate.ps1
```

If PowerShell blocks activation, run this once:

```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

Then activate again:

```powershell
.\.venv\Scripts\Activate.ps1
```

### Install backend dependencies

```powershell
pip install -r requirements.txt
python -m spacy download en_core_web_sm
```

### Run backend API

```powershell
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Backend will run on:
- http://localhost:8000
- Health endpoint: http://localhost:8000/api/v1/health

## 3. Frontend setup and run (new terminal)

Open a second terminal window/tab and run:

```powershell
cd "d:\Dipali Project\frontend"
npm install
npx vite --host 0.0.0.0 --port 5173
```

Frontend will run on:
- http://localhost:5173

## 4. Daily run commands (after first-time setup)

### Terminal 1 (Backend)

```powershell
cd "d:\Dipali Project\backend"
.\.venv\Scripts\Activate.ps1
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Terminal 2 (Frontend)

```powershell
cd "d:\Dipali Project\frontend"
npx vite --host 0.0.0.0 --port 5173
```

## 5. Deactivate virtual environment

When done with backend terminal:

```powershell
deactivate
```

## 6. Optional infrastructure (MongoDB + Redis)

If Docker Desktop is installed:

```powershell
cd "d:\Dipali Project"
docker compose up -d
```

If Docker is not installed, app still starts, but Redis/MongoDB features may run in fallback mode.
