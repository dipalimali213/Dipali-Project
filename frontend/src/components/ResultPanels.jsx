const ResultPanels = ({ extraction, insights, confidence }) => {
  const shortSummary = extraction?.summary?.short?.trim() || "No short summary generated.";
  const detailedSummary = extraction?.summary?.detailed?.trim() || "No detailed summary generated.";
  const documentType = extraction?.document_type?.trim() || "unknown";

  return (
    <div className="grid gap-4 lg:grid-cols-2">
      <div className="glass-panel p-5">
        <h3 className="font-display text-xl">Summaries</h3>
        <p className="mt-3 text-sm text-ink-800">{shortSummary}</p>
        <p className="mt-3 text-sm text-ink-800 whitespace-pre-wrap">{detailedSummary}</p>
      </div>

      <div className="glass-panel p-5">
        <h3 className="font-display text-xl">Confidence & Classification</h3>
        <div className="mt-3 space-y-2 text-sm">
          <div>Document Type: <strong>{documentType}</strong></div>
          <div>OCR Confidence: <strong>{Math.round((confidence?.ocr_confidence || 0) * 100)}%</strong></div>
          <div>LLM Confidence: <strong>{Math.round((confidence?.llm_confidence || 0) * 100)}%</strong></div>
          <div>Combined: <strong>{Math.round((confidence?.combined_confidence || 0) * 100)}%</strong></div>
        </div>
      </div>

      <div className="glass-panel p-5">
        <h3 className="font-display text-xl">Highlights</h3>
        <ul className="mt-3 list-disc space-y-2 pl-5 text-sm text-ink-800">
          {(extraction?.highlights || []).map((item, idx) => (
            <li key={idx}>{item}</li>
          ))}
        </ul>
      </div>

      <div className="glass-panel p-5">
        <h3 className="font-display text-xl">Anomalies & Risks</h3>
        <ul className="mt-3 list-disc space-y-2 pl-5 text-sm text-red-700">
          {(extraction?.anomalies || []).map((item, idx) => (
            <li key={idx}>{item}</li>
          ))}
          {(insights?.risk_patterns || []).map((item, idx) => (
            <li key={`risk-${idx}`}>{item}</li>
          ))}
        </ul>
      </div>
    </div>
  );
};

export default ResultPanels;
