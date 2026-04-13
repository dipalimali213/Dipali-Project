import { highlightTextWithEntities } from "../utils/highlight";

const TextViewer = ({ pages = [], entities = {} }) => {
  return (
    <div className="glass-panel p-5">
      <h3 className="font-display text-xl">Raw OCR Text with Entity Highlights</h3>
      <div className="mt-4 space-y-4 max-h-[520px] overflow-y-auto pr-2">
        {pages.map((page) => {
          const chunks = highlightTextWithEntities(page.text || "", entities);
          return (
            <div key={page.page_number} className="rounded-lg border border-brand-100 bg-white p-4">
              <div className="mb-2 text-xs uppercase tracking-wide text-brand-700">
                Page {page.page_number} · OCR Confidence {Math.round(page.confidence || 0)}%
              </div>
              <p className="whitespace-pre-wrap text-sm leading-6 text-ink-800">
                {chunks.map((chunk, idx) => (
                  <span
                    key={idx}
                    className={chunk.highlighted ? "rounded bg-yellow-200 px-1" : ""}
                  >
                    {chunk.value}
                  </span>
                ))}
              </p>
            </div>
          );
        })}
      </div>
    </div>
  );
};

export default TextViewer;
