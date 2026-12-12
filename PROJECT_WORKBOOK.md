## Technical decisions (UPDATE to PDF extraction)
- PDF text is read via page.get_text("blocks") in the PDF's stored order (NOT sort=True, which interleaved two-column pages).
  Each block's lines are joined into a paragraph; bullets and line-end hyphens keep a newline for clean_text.
- Blocks whose center is in the top/bottom 8% of the page are moved to the page edges; repeated-furniture removal
  now checks the first/last 3 lines and normalizes all whitespace (browser dates contain special spaces).
- Known limitation: PDFs whose internal block order differs from visual reading order may read out of sequence.
- Found by running scripts.preview_pdf on a 28-page Wikipedia PDF: column interleaving and a leaked browser header.