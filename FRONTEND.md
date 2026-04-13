# Frontend Documentation

## 📱 Frontend Overview

The frontend is a modern React application built with **Vite** and **Tailwind CSS**, providing an intuitive interface for document upload and results visualization.

---

## 🏗️ Frontend Structure

```
frontend/
├── src/
│   ├── main.jsx                     # Vite entry point
│   ├── App.jsx                      # Main app component
│   ├── components/
│   │   ├── FileUpload.jsx          # Upload interface
│   │   ├── LoadingIndicator.jsx    # Processing spinner
│   │   ├── ResultsPanel.jsx        # Display extracted data
│   │   ├── TimelineChart.jsx       # Timeline visualization
│   │   ├── ConfidenceBadge.jsx     # Confidence indicator
│   │   ├── EntityDisplay.jsx       # Entity table
│   │   ├── AnomalyAlert.jsx        # Anomaly warnings
│   │   └── HighlightsCard.jsx      # Key highlights
│   ├── services/
│   │   ├── api.js                  # Axios API client
│   │   └── config.js               # Frontend config
│   ├── styles/
│   │   └── globals.css             # Tailwind + custom
│   └── hooks/
│       ├── useDocumentUpload.js    # Upload logic
│       └── useProcessing.js        # Processing state
├── public/                          # Static assets
├── index.html                       # Vite root
├── vite.config.js                  # Vite configuration
├── package.json                     # Dependencies
└── tailwind.config.js              # Tailwind config
```

---

## 🎨 Key Components

### **1. App.jsx (Root Component)**

```jsx
function App() {
  const [results, setResults] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const handleUpload = async (file) => {
    setLoading(true);
    setError(null);
    
    try {
      const response = await api.processDocument(file);
      setResults(response.data);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 to-indigo-100 p-6">
      <div className="max-w-6xl mx-auto">
        {/* Header */}
        <header className="mb-8">
          <h1 className="text-4xl font-bold text-gray-800">
            📄 Intelligent Document Processor
          </h1>
          <p className="text-gray-600 mt-2">
            Upload documents. Extract data. Get insights.
          </p>
        </header>

        {/* Main Layout */}
        {!results ? (
          // Upload View
          <FileUpload 
            onUpload={handleUpload} 
            loading={loading}
            error={error}
          />
        ) : (
          // Results View
          <ResultsPanel results={results} onNewDocument={handleNewDocument} />
        )}
      </div>
    </div>
  );
}
```

---

### **2. FileUpload.jsx**

**Purpose:** Drag-and-drop file upload interface

```jsx
function FileUpload({ onUpload, loading, error }) {
  const [isDragging, setIsDragging] = useState(false);

  const handleDrop = (e) => {
    e.preventDefault();
    setIsDragging(false);
    
    const file = e.dataTransfer.files[0];
    if (file && ['application/pdf', 'image/jpeg', 'image/png'].includes(file.type)) {
      onUpload(file);
    }
  };

  const handleFileSelect = (e) => {
    const file = e.target.files[0];
    if (file) onUpload(file);
  };

  return (
    <div
      className={`border-4 border-dashed rounded-lg p-12 text-center cursor-pointer
        ${isDragging ? 'border-indigo-600 bg-indigo-50' : 'border-gray-300 bg-white'}
        ${loading ? 'opacity-50 cursor-not-allowed' : ''}`}
      onDragOver={() => setIsDragging(true)}
      onDragLeave={() => setIsDragging(false)}
      onDrop={handleDrop}
    >
      {loading ? (
        <LoadingIndicator message="Processing your document..." />
      ) : (
        <>
          <div className="text-5xl mb-4">📤</div>
          <h2 className="text-2xl font-semibold mb-2">Drop your document here</h2>
          <p className="text-gray-600 mb-4">or click to select (PDF, JPEG, PNG)</p>
          
          <input
            type="file"
            accept=".pdf,.jpg,.jpeg,.png"
            onChange={handleFileSelect}
            className="hidden"
            id="file-input"
          />
          
          <label htmlFor="file-input" className="btn btn-primary">
            Choose File
          </label>
        </>
      )}

      {error && <ErrorAlert message={error} />}
    </div>
  );
}
```

---

### **3. ResultsPanel.jsx**

**Purpose:** Display extraction results with organized tabs

```jsx
function ResultsPanel({ results, onNewDocument }) {
  const [activeTab, setActiveTab] = useState('summary');

  return (
    <div className="space-y-6">
      {/* Summary Header */}
      <div className="bg-white rounded-lg shadow-lg p-6">
        <div className="flex justify-between items-center mb-4">
          <h2 className="text-3xl font-bold">{results.document_type}</h2>
          <ConfidenceBadge score={results.confidence_score} />
        </div>
        
        <p className="text-gray-700 text-lg">{results.summary}</p>
        
        <div className="mt-4 text-sm text-gray-500">
          Processing time: {results.processing_time_ms}ms
        </div>
      </div>

      {/* Tabs */}
      <div className="tabs tabs-bordered">
        <input
          type="radio"
          name="results_tabs"
          label="Extracted Data"
          checked={activeTab === 'summary'}
          onChange={() => setActiveTab('summary')}
        />
        <input
          type="radio"
          name="results_tabs"
          label="Timeline"
          checked={activeTab === 'timeline'}
          onChange={() => setActiveTab('timeline')}
        />
        <input
          type="radio"
          name="results_tabs"
          label="Highlights"
          checked={activeTab === 'highlights'}
          onChange={() => setActiveTab('highlights')}
        />
        <input
          type="radio"
          name="results_tabs"
          label="Details"
          checked={activeTab === 'details'}
          onChange={() => setActiveTab('details')}
        />
      </div>

      {/* Tab Content */}
      {activeTab === 'summary' && (
        <EntityDisplay entities={results.entities} />
      )}
      
      {activeTab === 'timeline' && results.timeline.length > 0 && (
        <TimelineChart timeline={results.timeline} />
      )}
      
      {activeTab === 'highlights' && (
        <HighlightsCard highlights={results.highlights} />
      )}
      
      {activeTab === 'details' && (
        <DetailsPanel results={results} />
      )}

      {/* Anomalies Alert */}
      {results.anomalies.length > 0 && (
        <AnomalyAlert anomalies={results.anomalies} />
      )}

      {/* Action Buttons */}
      <div className="flex gap-4">
        <button
          onClick={onNewDocument}
          className="btn btn-primary flex-1"
        >
          Process Another Document
        </button>
        
        <button
          onClick={() => downloadJSON(results)}
          className="btn btn-outline flex-1"
        >
          Download JSON
        </button>
      </div>
    </div>
  );
}
```

---

### **4. EntityDisplay.jsx**

**Purpose:** Display extracted entities in a table

```jsx
function EntityDisplay({ entities }) {
  return (
    <div className="bg-white rounded-lg shadow-lg overflow-hidden">
      <table className="w-full">
        <thead className="bg-gray-200">
          <tr>
            <th className="p-4 text-left">Field</th>
            <th className="p-4 text-left">Value</th>
            <th className="p-4 text-center">Confidence</th>
            <th className="p-4 text-left">Source</th>
          </tr>
        </thead>
        <tbody>
          {Object.entries(entities).map(([key, entity]) => (
            <tr key={key} className="border-t hover:bg-gray-50">
              <td className="p-4 font-semibold text-gray-800">
                {formatFieldName(key)}
              </td>
              <td className="p-4 text-gray-700">
                {entity.value}
              </td>
              <td className="p-4 text-center">
                <ConfidenceBar score={entity.confidence} />
              </td>
              <td className="p-4 text-sm text-gray-500">
                {entity.source}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
```

---

### **5. TimelineChart.jsx**

**Purpose:** Visualize timeline with Recharts

```jsx
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer } from 'recharts';

function TimelineChart({ timeline }) {
  const chartData = timeline.map(event => ({
    date: event.date,
    event: event.event,
    confidence: event.confidence * 100
  }));

  return (
    <div className="bg-white rounded-lg shadow-lg p-6">
      <h3 className="text-2xl font-bold mb-4">Timeline</h3>
      
      <ResponsiveContainer width="100%" height={300}>
        <LineChart data={chartData}>
          <CartesianGrid strokeDasharray="3 3" />
          <XAxis 
            dataKey="date" 
            stroke="#666"
          />
          <YAxis 
            label={{ value: 'Confidence (%)', angle: -90, position: 'insideLeft' }}
            stroke="#666"
          />
          <Tooltip 
            contentStyle={{ backgroundColor: '#fff', border: '1px solid #ccc' }}
            formatter={(value) => `${value.toFixed(2)}%`}
          />
          <Legend />
          <Line
            type="monotone"
            dataKey="confidence"
            stroke="#4f46e5"
            dot={{ fill: '#4f46e5', r: 5 }}
            activeDot={{ r: 7 }}
          />
        </LineChart>
      </ResponsiveContainer>

      {/* Timeline List */}
      <div className="mt-6 space-y-2">
        {timeline.map((event, index) => (
          <div key={index} className="flex items-start gap-4 p-3 bg-gray-50 rounded">
            <div className="text-sm font-semibold text-gray-600 min-w-[120px]">
              {event.date}
            </div>
            <div className="flex-1">
              <p className="text-gray-800">{event.event}</p>
              <p className="text-xs text-gray-500">
                Confidence: {(event.confidence * 100).toFixed(0)}%
              </p>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
```

---

### **6. ConfidenceBadge.jsx**

**Purpose:** Visual confidence indicator

```jsx
function ConfidenceBadge({ score }) {
  const getColor = (score) => {
    if (score >= 0.9) return 'bg-green-100 text-green-800 border-green-300';
    if (score >= 0.7) return 'bg-yellow-100 text-yellow-800 border-yellow-300';
    return 'bg-red-100 text-red-800 border-red-300';
  };

  const getIcon = (score) => {
    if (score >= 0.9) return '✓';
    if (score >= 0.7) return '⚠';
    return '✗';
  };

  return (
    <div className={`flex items-center gap-2 px-4 py-2 rounded-full border-2 ${getColor(score)}`}>
      <span className="text-xl">{getIcon(score)}</span>
      <span className="font-semibold">
        {(score * 100).toFixed(0)}% Confidence
      </span>
    </div>
  );
}
```

---

## 🔌 API Integration (api.js)

```javascript
import axios from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api/v1';

const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 60000, // 60 second timeout for document processing
});

// Add error handling
api.interceptors.response.use(
  response => response,
  error => {
    if (error.response?.status === 500) {
      console.error('Server error:', error.response.data);
      throw new Error('Server processing error. Please try again.');
    } else if (error.code === 'ECONNABORTED') {
      throw new Error('Request timeout. The document took too long to process.');
    } else if (!error.response) {
      throw new Error('Cannot connect to backend. Is the server running?');
    }
    return Promise.reject(error);
  }
);

export const processDocument = async (file) => {
  const formData = new FormData();
  formData.append('file', file);
  
  return api.post('/documents/process', formData, {
    headers: { 'Content-Type': 'multipart/form-data' }
  });
};

export const getHealth = () => api.get('/health');

export default api;
```

---

## ⚙️ Configuration

### **vite.config.js**

```javascript
import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

export default defineConfig({
  plugins: [react()],
  
  server: {
    port: 5173,
    host: '127.0.0.1',
    proxy: {
      '/api': {
        target: 'http://localhost:8000',
        changeOrigin: true
      }
    }
  },

  build: {
    outDir: 'dist',
    sourcemap: false
  }
});
```

### **.env.example**

```
VITE_API_BASE_URL=http://localhost:8000/api/v1
VITE_APP_NAME=Document Processor
VITE_APP_VERSION=1.0.0
```

---

## 🎨 Styling with Tailwind CSS

### **tailwind.config.js**

```javascript
export default {
  content: [
    './index.html',
    './src/**/*.{js,jsx}',
  ],
  
  theme: {
    extend: {
      colors: {
        primary: '#4f46e5',
        secondary: '#8b5cf6',
      },
      animation: {
        pulse: 'pulse 2s cubic-bezier(0.4, 0, 0.6, 1) infinite',
      }
    },
  },
  
  plugins: [
    require('daisyui'),
  ],
}
```

---

## 🚀 Running Frontend Locally

### **Development Server**

```bash
cd frontend
npm install
npm run dev
```

**Output:**
```
VITE v4.0.0 ready in 245 ms

➜  Local:   http://localhost:5173/
➜  press h to show help
```

### **Production Build**

```bash
npm run build
npm run preview
```

---

## 📊 Component Lifecycle

```
App Mounts
  │
  ├─ Initial Load
  │  └─ Check backend health
  │
  ├─ Show Upload Interface
  │  └─ Wait for file drop/select
  │
  ├─ User Uploads File
  │  ├─ Validate filename
  │  ├─ Show loading spinner
  │  └─ Call /api/v1/documents/process
  │
  ├─ Backend Processing
  │  └─ (2-6 seconds)
  │
  ├─ Response Received
  │  ├─ Parse results JSON
  │  ├─ Display summary
  │  └─ Render tabs
  │
  └─ User Interacts
     ├─ Switch tabs
     ├─ Download JSON
     └─ Process another document
```

---

## 🔍 Troubleshooting

| Issue | Solution |
|-------|----------|
| Black screen | Check browser console (F12) for errors |
| CORS errors | Verify backend is running on port 8000 |
| Upload fails | Check file size < 20MB and MIME type |
| Results don't show | Check network tab for 500 errors |
| Slow processing | Document too long? Try shorter document |

---

## 📚 Related Documents

- [Backend API Documentation](API.md)
- [Architecture Overview](ARCHITECTURE.md)
