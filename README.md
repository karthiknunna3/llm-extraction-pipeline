# LLM-Powered Document Extraction Pipeline

Converts unstructured PDFs (invoices, resumes, lab reports) into structured,
schema-validated JSON using Google's Gemini API — no regex, no hand-written
per-template parsers.

## Why this exists

Real-world documents arrive in inconsistent layouts. Traditional extraction
relies on brittle, template-specific rules (regex, fixed coordinates) that
break the moment a document's format shifts. This project instead prompts
an LLM to read the document and return structured output directly, then
validates that output against a strict schema before it's allowed into
storage — catching hallucinated or malformed fields rather than silently
corrupting downstream data.

## Architecture

```
PDF file
   │
   ▼
1. Extract raw text                  (pdfplumber)
   │
   ▼
2. Classify document type            (Gemini: invoice / resume / lab_report)
   │
   ▼
3. Structured extraction             (Gemini, JSON-schema-constrained output)
   │
   ▼
4. Schema validation                 (Pydantic — rejects bad output, can retry)
   │
   ▼
5. Append to JSONL store             (output/<doc_type>_records.jsonl)
```

## Supported document types

| Type         | Example fields extracted                                   |
|--------------|--------------------------------------------------------------|
| `invoice`    | invoice #, dates, vendor, line items, subtotal/tax/total     |
| `resume`     | contact info, work experience, education, skills             |
| `lab_report` | patient info, test results, reference ranges, flags          |

Adding a new document type means adding one new Pydantic model to
`schemas/document_schemas.py` and registering it in `SCHEMA_REGISTRY` —
no changes needed to the extraction or validation logic.

## Setup

```bash
pip install -r requirements.txt
export GEMINI_API_KEY=your_key_here   # https://aistudio.google.com/apikey
```

## Usage

```bash
# Auto-detect document type
python main.py samples/sample_invoice.pdf

# Skip classification if you already know the type
python main.py samples/sample_resume.pdf --type resume
```

Synthetic sample PDFs are included in `samples/` (generated with
`reportlab`) for testing without needing real documents.

## Project structure

```
llm_extraction_pipeline/
├── main.py                      # CLI entry point
├── schemas/
│   └── document_schemas.py      # Pydantic models + schema registry
├── src/
│   ├── pdf_text.py              # PDF -> raw text
│   ├── classifier.py            # Gemini-based doc-type classification
│   └── extractor.py             # Gemini structured extraction + validation
├── samples/                     # Synthetic test PDFs + generator scripts
└── output/                      # JSONL output (one file per doc type)
```

## Roadmap / Phase 2 (GCP)

- Swap `pdfplumber` for **Google Cloud Document AI** to handle scanned/
  image-based PDFs via OCR.
- Load validated records into **BigQuery** instead of local JSONL.
- Deploy as a **Cloud Run** service triggered by file uploads to
  **Cloud Storage**.
