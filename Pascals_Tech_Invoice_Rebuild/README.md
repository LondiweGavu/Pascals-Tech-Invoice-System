# Pascals Tech – AI Invoice Processing & Exception Review System

A Streamlit prototype for the CAPACITI Week 3 brief. There is no manual invoice creation page: invoices enter through PDF/image upload. Accountants can correct extracted fields and approve/reject records in the exception review queue.

## Stack
Python, Streamlit, Tesseract OCR, PyMuPDF, OpenRouter free router, SQLite, Pandas and Plotly.

## Windows + VS Code setup
1. Install Python 3.11+.
2. Install Tesseract OCR for Windows and include English language data.
3. Open this extracted project folder in VS Code.
4. Open Terminal → New Terminal.
5. Run `py -m venv .venv`
6. Run `.\.venv\Scripts\Activate.ps1`
   If blocked, run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass`, then activate again.
7. Run `python -m pip install --upgrade pip`
8. Run `python -m pip install -r requirements.txt`
9. Verify Tesseract with `tesseract --version`. If unavailable on PATH, copy `.env.example` to `.env` and set `TESSERACT_CMD` to the actual `tesseract.exe` path.
10. Optional AI: add your OpenRouter key to `.env` as `OPENROUTER_API_KEY=...`. Never share or commit `.env`.
11. Run `python -m streamlit run app.py`; open the local URL shown (normally http://localhost:8501).

## Workflow
Digital PDF text is read using PyMuPDF. Scanned PDF pages and image files are read locally with Tesseract. If configured, OCR text is structured through OpenRouter's `openrouter/free` router. No paid model or paid fallback is configured. If AI is unavailable, local OCR parsing remains available and uncertain records go to review.

Validation checks required fields, date format, negative values and subtotal + VAT = total within R0.01. Duplicate detection uses SHA-256 file hashes and supplier/invoice-number matching. Records are stored in SQLite.

## Cost, accuracy and privacy
OpenRouter free models have rate limits and availability can vary. This app does not fall back to paid models. Tesseract OCR is local. Use fictional/sample invoices for demonstrations, not confidential financial records. OCR and AI can make mistakes; human review is essential. This is a student prototype, not certified accounting software.

## Tests
Run `python -m pytest -q`.
