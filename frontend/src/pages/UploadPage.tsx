import { useState, type DragEvent } from "react";
import { FileUp } from "lucide-react";
import { createTextDocument, deleteDocument, getErrorMessage, reprocessDocument, uploadPdf } from "../api/client";
import DocumentCard from "../components/DocumentCard";
import { Button, ErrorBanner } from "../components/ui";
import { usePolledDocument } from "../hooks/useDocuments";
import { useLanguage } from "../i18n/LanguageContext";

type Tab = "pdf" | "text";
const MAX_TEXT_CHARS = 200_000;

export default function UploadPage() {
  const { t } = useLanguage();
  const [doc, setDoc] = usePolledDocument(null);
  const [tab, setTab] = useState<Tab>("pdf");

  const [file, setFile] = useState<File | null>(null);
  const [dragging, setDragging] = useState(false);
  const [progress, setProgress] = useState(0);

  const [title, setTitle] = useState("");
  const [text, setText] = useState("");

  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  function pickFile(candidate: File | undefined) {
    if (!candidate) return;
    if (!candidate.name.toLowerCase().endsWith(".pdf")) {
      setFile(null);
      setError(t("upload.pdfOnly"));
      return;
    }
    setError(null);
    setFile(candidate);
  }

  function handleDrop(event: DragEvent<HTMLLabelElement>) {
    event.preventDefault();
    setDragging(false);
    pickFile(event.dataTransfer.files[0]);
  }

  async function submit(action: () => Promise<void>) {
    setSubmitting(true);
    setError(null);
    try {
      await action();
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setSubmitting(false);
    }
  }

  const handleUploadPdf = () =>
    submit(async () => {
      if (!file) return;
      setProgress(0);
      setDoc(await uploadPdf(file, setProgress));
      setFile(null);
    });

  const handleSaveText = () =>
    submit(async () => {
      setDoc(await createTextDocument({ title: title.trim(), text: text.trim() }));
      setTitle("");
      setText("");
    });

  function addAnother() {
    setDoc(null);
    setError(null);
  }

  const inputClass =
    "w-full rounded-lg border border-navy-900/20 bg-white px-3 py-2 text-navy-900 focus:border-saffron focus:outline-none focus:ring-2 focus:ring-saffron/40";
  const tabClass = (active: boolean) =>
    `rounded-md px-4 py-2 text-sm font-semibold transition ${
      active ? "bg-navy-900 text-ivory" : "text-navy-900 hover:bg-surface"
    }`;

  return (
    <div className="mx-auto max-w-2xl space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-navy-900 sm:text-3xl">{t("upload.title")}</h1>
        <p className="mt-1 text-muted">{t("upload.subtitle")}</p>
      </div>

      {doc ? (
        <div className="space-y-4">
          <DocumentCard
            doc={doc}
            onDelete={async (id) => {
              await deleteDocument(id);
              setDoc(null);
            }}
            onReprocess={async (id) => setDoc(await reprocessDocument(id))}
          />
          <Button variant="secondary" onClick={addAnother}>
            {t("upload.another")}
          </Button>
        </div>
      ) : (
        <div className="space-y-4">
          <div role="tablist" className="flex flex-wrap gap-1">
            <button type="button" role="tab" aria-selected={tab === "pdf"} className={tabClass(tab === "pdf")} onClick={() => setTab("pdf")}>
              {t("upload.tabPdf")}
            </button>
            <button type="button" role="tab" aria-selected={tab === "text"} className={tabClass(tab === "text")} onClick={() => setTab("text")}>
              {t("upload.tabText")}
            </button>
            <button
              type="button"
              role="tab"
              disabled
              aria-disabled="true"
              className="flex cursor-not-allowed items-center gap-2 rounded-md px-4 py-2 text-sm font-semibold text-muted"
            >
              {t("upload.tabUrl")}
              <span className="rounded-full bg-surface px-2 py-0.5 text-xs">{t("upload.soon")}</span>
            </button>
          </div>

          {error && <ErrorBanner message={error} />}

          {tab === "pdf" ? (
            <div className="space-y-4">
              <label
                htmlFor="pdf-input"
                onDragOver={(event) => {
                  event.preventDefault();
                  setDragging(true);
                }}
                onDragLeave={() => setDragging(false)}
                onDrop={handleDrop}
                className={`flex cursor-pointer flex-col items-center gap-2 rounded-lg border-2 border-dashed px-6 py-10 text-center transition focus-within:ring-2 focus-within:ring-saffron ${
                  dragging ? "border-saffron bg-saffron/10" : "border-navy-900/25 bg-surface/60 hover:bg-surface"
                }`}
              >
                <FileUp size={28} className="text-saffron-dark" aria-hidden="true" />
                <span className="font-semibold text-navy-900">{file ? file.name : t("upload.drop")}</span>
                <span className="text-sm text-muted">{t("upload.pdfHint")}</span>
                <input
                  id="pdf-input"
                  type="file"
                  accept="application/pdf,.pdf"
                  className="sr-only"
                  disabled={submitting}
                  onChange={(event) => {
                    pickFile(event.target.files?.[0]);
                    event.target.value = "";
                  }}
                />
              </label>

              {submitting && (
                <div role="progressbar" aria-valuenow={progress} aria-valuemin={0} aria-valuemax={100}>
                  <div className="h-2 overflow-hidden rounded-full bg-surface">
                    <div className="h-full bg-saffron transition-all" style={{ width: `${progress}%` }} />
                  </div>
                  <p className="mt-1 text-sm text-muted">
                    {t("upload.uploading")} {progress}%
                  </p>
                </div>
              )}

              <Button variant="accent" loading={submitting} disabled={!file} onClick={handleUploadPdf}>
                {t("upload.submitPdf")}
              </Button>
            </div>
          ) : (
            <div className="space-y-4">
              <div>
                <label htmlFor="notes-title" className="mb-1 block text-sm font-semibold text-navy-900">
                  {t("upload.titleLabel")}
                </label>
                <input
                  id="notes-title"
                  type="text"
                  maxLength={200}
                  value={title}
                  placeholder={t("upload.titlePlaceholder")}
                  onChange={(event) => setTitle(event.target.value)}
                  className={inputClass}
                />
              </div>
              <div>
                <label htmlFor="notes-text" className="mb-1 block text-sm font-semibold text-navy-900">
                  {t("upload.textLabel")}
                </label>
                <textarea
                  id="notes-text"
                  rows={10}
                  maxLength={MAX_TEXT_CHARS}
                  value={text}
                  placeholder={t("upload.textPlaceholder")}
                  onChange={(event) => setText(event.target.value)}
                  className={inputClass}
                />
                <p className="mt-1 text-right text-xs text-muted">
                  {text.length.toLocaleString()} / {MAX_TEXT_CHARS.toLocaleString()} {t("upload.chars")}
                </p>
              </div>
              <Button
                variant="accent"
                loading={submitting}
                disabled={!title.trim() || !text.trim()}
                onClick={handleSaveText}
              >
                {t("upload.submitText")}
              </Button>
            </div>
          )}
        </div>
      )}
    </div>
  );
}