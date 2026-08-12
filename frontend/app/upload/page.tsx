import { PDFUploadForm } from "@/components/PDFUploadForm";

export default function UploadPage() {
  return (
    <div className="flex flex-col gap-3">
      <div>
        <h1 className="text-xl font-semibold text-white">Document Upload</h1>
        <p className="text-sm text-muted">
          Upload annual reports, earnings decks, or SEC filings (10-K/10-Q/8-K) as PDFs. They&rsquo;re
          chunked, embedded, and indexed for retrieval-augmented chat answers.
        </p>
      </div>
      <PDFUploadForm />
    </div>
  );
}
