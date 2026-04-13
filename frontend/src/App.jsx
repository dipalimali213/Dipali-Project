import { useState } from "react";
import CorrectionEditor from "./components/CorrectionEditor";
import EntityCards from "./components/EntityCards";
import ResultPanels from "./components/ResultPanels";
import TextViewer from "./components/TextViewer";
import TimelineChart from "./components/TimelineChart";
import UploadPanel from "./components/UploadPanel";
import { processDocument, saveCorrections } from "./services/api";

const App = () => {
  const [uploading, setUploading] = useState(false);
  const [processing, setProcessing] = useState(false);
  const [progress, setProgress] = useState(0);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState(null);

  const onFileSelect = async (file) => {
    setError("");
    setResult(null);
    setUploading(true);
    setProcessing(true);
    setProgress(0);

    try {
      const response = await processDocument(file, (event) => {
        if (!event.total) return;
        const percent = Math.round((event.loaded * 100) / event.total);
        setProgress(percent);
      });
      setResult(response.data);
    } catch (err) {
      setError(err?.response?.data?.detail || "Failed to process document.");
    } finally {
      setUploading(false);
      setProcessing(false);
    }
  };

  const onSaveCorrections = async (payload) => {
    if (!result?.id) return;
    setSaving(true);
    setError("");
    try {
      const response = await saveCorrections(result.id, payload);
      setResult(response.data);
    } catch (err) {
      setError(err?.response?.data?.detail || "Failed to save corrections.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
      <header className="mb-8">
        <h1 className="font-display text-3xl font-semibold text-ink-900 sm:text-4xl">
          Intelligent Document Processing & Insight Generator
        </h1>
        <p className="mt-2 max-w-2xl text-sm text-ink-800 sm:text-base">
          Upload PDFs or images to extract structured intelligence, detect anomalies, and generate actionable insights.
        </p>
      </header>

      <UploadPanel onFileSelect={onFileSelect} uploading={uploading} progress={progress} />

      {error && (
        <div className="mt-4 rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-800">{error}</div>
      )}

      {processing && (
        <div className="mt-4 rounded-lg border border-brand-200 bg-brand-50 p-3 text-sm text-brand-800">
          Processing document with OCR + LLM pipeline...
        </div>
      )}

      {result && (
        <div className="mt-8 space-y-6">
          <ResultPanels
            extraction={result.extraction}
            insights={result.insights}
            confidence={result.confidence}
          />

          <EntityCards entities={result.extraction?.entities} />

          <TimelineChart timeline={result.insights?.timeline} />

          <TextViewer pages={result.raw_ocr?.pages || []} entities={result.extraction?.entities} />

          <div className="glass-panel p-5">
            <h3 className="font-display text-xl">Structured JSON</h3>
            <pre className="mt-3 max-h-96 overflow-auto rounded-lg bg-gray-900 p-4 text-xs text-green-300">
              {JSON.stringify(result.extraction, null, 2)}
            </pre>
          </div>

          <CorrectionEditor extraction={result.extraction} onSave={onSaveCorrections} saving={saving} />
        </div>
      )}
    </div>
  );
};

export default App;
