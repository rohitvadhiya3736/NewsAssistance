"use client";

import { useEffect, useState } from "react";
import { FileText, UploadCloud } from "lucide-react";
import { api, ApiError } from "@/lib/api";
import type { DocumentOut } from "@/lib/types";

const DOC_TYPES = [
  { value: "10-K", label: "10-K (annual filing)" },
  { value: "10-Q", label: "10-Q (quarterly filing)" },
  { value: "8-K", label: "8-K (current report)" },
  { value: "annual_report", label: "Annual report" },
  { value: "earnings_report", label: "Earnings report / deck" },
  { value: "other", label: "Other" },
];

const STATUS_STYLES: Record<string, string> = {
  pending: "text-muted",
  processing: "text-accent",
  indexed: "text-bullish",
  failed: "text-bearish",
};

export function PDFUploadForm() {
  const [file, setFile] = useState<File | null>(null);
  const [ticker, setTicker] = useState("");
  const [docType, setDocType] = useState("10-K");
  const [uploading, setUploading] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [documents, setDocuments] = useState<DocumentOut[]>([]);

  const loadDocuments = async () => {
    try {
      const docs = await api.listDocuments();
      setDocuments(docs);
    } catch {
      // best-effort; upload can still proceed even if listing fails
    }
  };

  useEffect(() => {
    loadDocuments();
    const interval = setInterval(loadDocuments, 5000);
    return () => clearInterval(interval);
  }, []);

  const submit = async () => {
    if (!file) return;
    setUploading(true);
    setError(null);
    setMessage(null);
    try {
      const result = await api.uploadDocument(file, ticker, docType);
      setMessage(`"${result.filename}" accepted — indexing in the background.`);
      setFile(null);
      loadDocuments();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Upload failed");
    } finally {
      setUploading(false);
    }
  };

  return (
    <div className="flex flex-col gap-4">
      <div className="rounded-lg border border-panelBorder bg-panel p-4">
        <div className="flex flex-col gap-3 sm:flex-row sm:items-end">
          <div className="flex-1">
            <label className="text-xs font-medium text-muted">PDF file</label>
            <input
              type="file"
              accept="application/pdf"
              onChange={(e) => setFile(e.target.files?.[0] ?? null)}
              className="mt-1 block w-full text-sm text-gray-300 file:mr-3 file:rounded-md file:border-0 file:bg-accent file:px-3 file:py-1.5 file:text-sm file:text-white"
            />
          </div>
          <div>
            <label className="text-xs font-medium text-muted">Ticker (optional)</label>
            <input
              value={ticker}
              onChange={(e) => setTicker(e.target.value.toUpperCase())}
              placeholder="AAPL"
              className="mt-1 w-28 rounded-md border border-panelBorder bg-black/20 px-2.5 py-1.5 text-sm text-white outline-none"
            />
          </div>
          <div>
            <label className="text-xs font-medium text-muted">Document type</label>
            <select
              value={docType}
              onChange={(e) => setDocType(e.target.value)}
              className="mt-1 w-full rounded-md border border-panelBorder bg-black/20 px-2.5 py-1.5 text-sm text-white outline-none"
            >
              {DOC_TYPES.map((t) => (
                <option key={t.value} value={t.value}>
                  {t.label}
                </option>
              ))}
            </select>
          </div>
          <button
            onClick={submit}
            disabled={!file || uploading}
            className="flex items-center gap-1.5 rounded-md bg-accent px-4 py-2 text-sm font-medium text-white disabled:opacity-50"
          >
            <UploadCloud size={16} />
            {uploading ? "Uploading…" : "Upload & index"}
          </button>
        </div>
        {message && <p className="mt-2 text-xs text-bullish">{message}</p>}
        {error && <p className="mt-2 text-xs text-bearish">{error}</p>}
        <p className="mt-2 text-[11px] text-muted">
          PDFs are chunked, embedded, and indexed into the vector knowledge base so the AI chat can cite
          them (e.g. &ldquo;what documents mention Apple&rsquo;s Vision Pro?&rdquo;).
        </p>
      </div>

      <div className="rounded-lg border border-panelBorder bg-panel p-4">
        <h2 className="mb-3 text-sm font-semibold uppercase tracking-wide text-muted">Uploaded documents</h2>
        {documents.length === 0 ? (
          <p className="text-sm text-muted">No documents uploaded yet.</p>
        ) : (
          <ul className="flex flex-col divide-y divide-panelBorder/60">
            {documents.map((doc) => (
              <li key={doc.id} className="flex items-center justify-between gap-3 py-2.5 text-sm">
                <div className="flex items-center gap-2">
                  <FileText size={16} className="text-muted" />
                  <div>
                    <p className="text-gray-100">{doc.filename}</p>
                    <p className="text-[11px] text-muted">
                      {doc.ticker ?? "—"} · {doc.doc_type} · {doc.chunk_count} chunks
                    </p>
                  </div>
                </div>
                <span className={`text-xs font-medium capitalize ${STATUS_STYLES[doc.status]}`}>
                  {doc.status}
                </span>
              </li>
            ))}
          </ul>
        )}
      </div>
    </div>
  );
}
