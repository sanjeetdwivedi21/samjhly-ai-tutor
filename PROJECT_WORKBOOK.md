## Technical decisions (UPDATE to PDF extraction)
- PDF text is read via page.get_text("blocks") in the PDF's stored order (NOT sort=True, which interleaved two-column pages).
  Each block's lines are joined into a paragraph; bullets and line-end hyphens keep a newline for clean_text.
- Blocks whose center is in the top/bottom 8% of the page are moved to the page edges; repeated-furniture removal
  now checks the first/last 3 lines and normalizes all whitespace (browser dates contain special spaces).
- Known limitation: PDFs whose internal block order differs from visual reading order may read out of sequence.
- Found by running scripts.preview_pdf on a 28-page Wikipedia PDF: column interleaving and a leaked browser header.

## API conventions (ADD)
- Error format everywhere: {"error": {"code", "message", "details"?}}. 422 details list only field names and messages.
- Unhandled exceptions are logged server-side and return a generic 500 (no stack trace to the client).
- X-Session-Id header (valid UUID) required on /api/* routes. Dependency: app/api/deps.py get_session_id.
- Storage path: "<session_id>/<document_id>.pdf". User file names are never used in paths (no path traversal).
- DocumentOut hides owner_session_id and storage_path.

## Status
Phase 2 Batch 2C delivered: errors.py, deps.py, schemas/documents.py, services/storage.py, scripts/check_storage.py.
Awaiting check_storage result. Next: Batch 2D (document service, routes, main.py wiring, API smoke script).