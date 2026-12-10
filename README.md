# CoalIntel AI
AI-Powered Geological, Mining and Reporting Solution for CMPDI / CIL Subsidiaries


click on RUN Windows 

(OR)

## 1. System requirements

- Python 3.10+
- **Tesseract OCR** (system binary, not just the pip package) — needed for OCR on scanned PDFs/images:
  - Windows: install from https://github.com/UB-Mannheim/tesseract/wiki and make sure `tesseract.exe` is on PATH
  - macOS: `brew install tesseract`
  - Linux: `sudo apt install tesseract-ocr`

## 2. Setup

```bash
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # macOS/Linux

pip install -r requirements.txt
```

## 3. Generate the training dataset and train the classifier

```bash
python -m dataset.generate_dataset   # writes dataset/mining_documents.csv (synthetic, clearly labeled)
python -m ml.train                # trains + saves the model to ml/saved_model/
```

You should see `test_accuracy` and per-class F1 scores printed — that confirms training worked.
(Re-run `python -m ml.train` any time after editing the dataset.)

## 4A. One-click Windows run

For Windows, you can start the complete application by simply double-clicking:

**`Run_CoalIntel_AI_Windows.bat`**

The launcher will:
1. Check that Python is installed.
2. Create the project's local `venv` if it does not exist.
3. Install `requirements.txt` on the first run.
4. Generate/train the model only if the saved model is missing.
5. Start the FastAPI backend on `http://127.0.0.1:8000`.
6. Wait until the server is ready.
7. Open the CoalIntel AI web interface automatically.

**Demo login:** `admin` / `admin123`

To stop the backend easily, close the **CoalIntel AI Server** terminal window, or double-click **`Stop_CoalIntel_AI_Windows.bat`**.

> On the first run, dependency installation can take a few minutes. An internet connection is required for installing Python packages. Scanned PDFs/images require the Tesseract OCR Windows installation described in the System requirements section.

## 4. Run the app

```bash
python -m uvicorn backend.main:app --reload
```

Then open:
- **http://127.0.0.1:8000/** — the CoalIntel AI web app
- **http://127.0.0.1:8000/docs** — interactive API docs (Swagger)

**Login:** `admin` / `admin123` (seeded automatically on first run)

## 5. Project structure

```
requirements.txt
dataset/
  generate_dataset.py     synthetic training data generator
  mining_documents.csv    generated after step 3 (not committed until you run it)
  sample_documents/       standalone sample PDFs you can upload to test the app
backend/
  database.py             SQLAlchemy models (Document, User) + SQLite session
  extraction.py           PDF/OCR/XLSX/CSV/TXT text + field extraction
  schemas.py               Pydantic request/response models
  routers.py                all /api/* endpoints
  main.py                    FastAPI app entrypoint, serves the frontend
ml/
  preprocessing.py         dataset loading + train/test split
  train.py                   trains + saves the classifier
  classify.py                 loads the model, classifies new documents
  query_engine.py              NL query (mine-trend lookup + TF-IDF similarity)
  saved_model/                  classifier.joblib, vectorizer.joblib, training_info.json (created by step 3)
analytics/
  analytics.py              document distributions, production trend and quality metrics
reports/
  report_generator.py        PDF + DOCX report builder
frontend/
  index.html                 app shell (login + dashboard + all screens)
  app.js                       wires the UI to the API
  style.css                     styling
```

## 6. Known limitations (worth mentioning if judges ask)

- The training dataset is **synthetic** (template-generated, clearly labeled `is_synthetic=True`)
  since no official CMPDI/CIL dataset was available — good enough to demonstrate the full
  pipeline, but not validated against real-world document variety.
- `extract_fields()` (Mine/Year/Production/Area) uses regex heuristics, not a trained NER model —
  works well on documents that state fields in a "Label: value" style, less so on free-form text.
- The AI Query engine uses TF-IDF similarity search + a rule-based mine/trend lookup, not an LLM —
  by design, to avoid paid APIs. It's genuinely accurate for the patterns it's built for (mine name +
  production trend questions), but not general-purpose open-domain QA.
- Login is a simple SHA-256-hashed single-admin-account demo auth, not production-grade security.
