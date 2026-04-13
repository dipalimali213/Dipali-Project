import { useCallback, useRef } from "react";

const UploadPanel = ({ onFileSelect, uploading, progress }) => {
  const inputRef = useRef(null);

  const onDrop = useCallback(
    (event) => {
      event.preventDefault();
      const file = event.dataTransfer.files?.[0];
      if (file) {
        onFileSelect(file);
      }
    },
    [onFileSelect]
  );

  return (
    <div className="glass-panel p-6">
      <div
        onDragOver={(e) => e.preventDefault()}
        onDrop={onDrop}
        onClick={() => inputRef.current?.click()}
        className="cursor-pointer rounded-xl border-2 border-dashed border-brand-300 bg-brand-50/80 p-8 text-center transition hover:border-brand-500"
      >
        <h2 className="font-display text-2xl text-ink-900">Upload Documents</h2>
        <p className="mt-2 text-sm text-ink-800">
          Drag and drop PDF, JPG, or PNG files, or click to browse.
        </p>
        <input
          ref={inputRef}
          type="file"
          accept="application/pdf,image/png,image/jpeg"
          className="hidden"
          onChange={(e) => e.target.files?.[0] && onFileSelect(e.target.files[0])}
        />
      </div>
      {uploading && (
        <div className="mt-4">
          <div className="mb-1 text-sm text-ink-800">Uploading: {progress}%</div>
          <div className="h-2 rounded-full bg-brand-100">
            <div
              className="h-2 rounded-full bg-brand-500 transition-all"
              style={{ width: `${progress}%` }}
            />
          </div>
        </div>
      )}
    </div>
  );
};

export default UploadPanel;
