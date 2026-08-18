# PageIQ synthetic PDF corpus

Every generated page uses native vector text, so its content is selectable and searchable.

Full archive scale: `.\.venv\Scripts\python.exe generate_corpus.py --out output`

Quick smoke corpus: `.\.venv\Scripts\python.exe generate_corpus.py --out output_smoke --blobs 2 --pages-per-blob 50`

Verify selectable text and document page markers: `.\.venv\Scripts\python.exe generate_corpus.py --out output_smoke --verify`

Outputs: PDFs in `blobs/`, `manifest.csv`, `answer_key.csv`, `ground_truth.csv`, and reports.
