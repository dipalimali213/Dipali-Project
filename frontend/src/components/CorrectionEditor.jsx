import { useMemo, useState } from "react";

const CorrectionEditor = ({ extraction, onSave, saving }) => {
  const initial = useMemo(
    () => ({
      entitiesText: JSON.stringify(extraction?.entities || {}, null, 2),
      short: extraction?.summary?.short || "",
      detailed: extraction?.summary?.detailed || "",
    }),
    [extraction]
  );

  const [entitiesText, setEntitiesText] = useState(initial.entitiesText);
  const [short, setShort] = useState(initial.short);
  const [detailed, setDetailed] = useState(initial.detailed);
  const [error, setError] = useState("");

  const submit = () => {
    setError("");
    try {
      const entities = JSON.parse(entitiesText);
      onSave({
        entities,
        summary: { short, detailed },
      });
    } catch {
      setError("Entities must be valid JSON");
    }
  };

  return (
    <div className="glass-panel p-5">
      <h3 className="font-display text-xl">User Corrections</h3>
      <p className="mt-1 text-sm text-ink-800">Edit extracted fields and save corrected output.</p>
      <textarea
        className="mt-3 h-40 w-full rounded-lg border border-gray-200 p-3 font-mono text-xs"
        value={entitiesText}
        onChange={(e) => setEntitiesText(e.target.value)}
      />
      <input
        className="mt-3 w-full rounded-lg border border-gray-200 p-3 text-sm"
        value={short}
        onChange={(e) => setShort(e.target.value)}
        placeholder="Short summary"
      />
      <textarea
        className="mt-3 h-28 w-full rounded-lg border border-gray-200 p-3 text-sm"
        value={detailed}
        onChange={(e) => setDetailed(e.target.value)}
        placeholder="Detailed summary"
      />
      {error && <div className="mt-2 text-sm text-red-700">{error}</div>}
      <button
        type="button"
        disabled={saving}
        onClick={submit}
        className="mt-4 rounded-lg bg-brand-600 px-4 py-2 text-sm font-semibold text-white hover:bg-brand-700 disabled:opacity-70"
      >
        {saving ? "Saving..." : "Save Corrections"}
      </button>
    </div>
  );
};

export default CorrectionEditor;
