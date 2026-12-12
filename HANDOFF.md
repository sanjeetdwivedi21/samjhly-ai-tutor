## State
Batch 2B delivered, then fixed after real-PDF preview (28-page Wikipedia "Photosynthesis" PDF in sample-material/,
which is NOT committed: .gitignore has sample-material/*.pdf).
Fix: pdf_extractor.py rewritten (blocks order + margin reordering), text_cleaning._signature and
strip_repeated_page_furniture updated (3 edge lines, whitespace-normalized), 2 new tests (expect 20 passed).
Results of pytest and the re-run preview: PENDING.
Keep one PDF unseen for judge test 3.
## Next step
Batch 2C once the preview is clean.