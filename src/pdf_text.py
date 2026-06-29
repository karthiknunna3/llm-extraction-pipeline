"""Extract raw text from a PDF file using pdfplumber."""
import pdfplumber


def extract_text_from_pdf(pdf_path: str) -> str:
    """Extracts and concatenates text from every page of a PDF.

    Uses pdfplumber rather than a simpler library because it preserves
    layout-sensitive spacing reasonably well, which helps the LLM correctly
    associate labels with values (e.g. in tables).
    """
    text_parts = []
    with pdfplumber.open(pdf_path) as pdf:
        for page_num, page in enumerate(pdf.pages, start=1):
            page_text = page.extract_text() or ""
            text_parts.append(f"--- Page {page_num} ---\n{page_text}")
    return "\n\n".join(text_parts)


if __name__ == "__main__":
    import sys
    path = sys.argv[1] if len(sys.argv) > 1 else "/home/claude/llm_extraction_pipeline/samples/sample_invoice.pdf"
    print(extract_text_from_pdf(path))
