"""
End-to-end CLI: PDF -> raw text -> classify doc type -> Gemini structured
extraction -> Pydantic validation -> append to a local JSONL store.

Usage:
    export GEMINI_API_KEY=your_key_here
    python main.py samples/sample_invoice.pdf
    python main.py samples/sample_resume.pdf --type resume   # skip auto-classify
"""
import argparse
import json
import sys
from pathlib import Path

# Allow running as `python main.py ...` from the project root.
sys.path.insert(0, str(Path(__file__).parent))

from src.pdf_text import extract_text_from_pdf
from src.classifier import classify_document
from src.extractor import extract_structured, ExtractionError
from schemas.document_schemas import SCHEMA_REGISTRY

OUTPUT_DIR = Path(__file__).parent / "output"
OUTPUT_DIR.mkdir(exist_ok=True)


def process_document(pdf_path: str, doc_type: str | None = None) -> dict:
    print(f"[1/4] Extracting text from {pdf_path} ...")
    text = extract_text_from_pdf(pdf_path)

    if doc_type is None:
        print("[2/4] Classifying document type ...")
        doc_type = classify_document(text)
        print(f"      -> classified as: {doc_type}")
    else:
        print(f"[2/4] Using provided document type: {doc_type}")

    if doc_type not in SCHEMA_REGISTRY:
        raise ValueError(f"Unsupported doc_type '{doc_type}'. Supported: {list(SCHEMA_REGISTRY)}")

    schema_cls = SCHEMA_REGISTRY[doc_type]

    print(f"[3/4] Extracting structured fields via Gemini (schema: {schema_cls.__name__}) ...")
    record = extract_structured(text, schema_cls)

    print("[4/4] Validation passed. Writing to output store ...")
    record_dict = record.model_dump()
    record_dict["_source_file"] = str(pdf_path)

    out_path = OUTPUT_DIR / f"{doc_type}_records.jsonl"
    with open(out_path, "a") as f:
        f.write(json.dumps(record_dict) + "\n")

    print(f"      -> appended to {out_path}")
    return record_dict


def main():
    parser = argparse.ArgumentParser(description="LLM-powered document extraction pipeline")
    parser.add_argument("pdf_path", help="Path to the PDF file to process")
    parser.add_argument("--type", choices=list(SCHEMA_REGISTRY.keys()), default=None,
                         help="Document type (skips auto-classification if provided)")
    args = parser.parse_args()

    try:
        record = process_document(args.pdf_path, doc_type=args.type)
    except ExtractionError as e:
        print(f"\nExtraction failed: {e}", file=sys.stderr)
        sys.exit(1)

    print("\nExtracted record:")
    print(json.dumps(record, indent=2))


if __name__ == "__main__":
    main()
