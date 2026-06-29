"""
Classifies a document's type (invoice / resume / lab_report) from its raw
text, so the pipeline can automatically pick the right Pydantic schema
instead of requiring the user to specify it manually.
"""
from src.extractor import get_client

SUPPORTED_TYPES = ["invoice", "resume", "lab_report"]


def classify_document(document_text: str, model: str = "gemini-2.5-flash") -> str:
    """Returns one of SUPPORTED_TYPES based on the document's content."""
    client = get_client()
    prompt = f"""Classify the following document into exactly one of these categories:
{", ".join(SUPPORTED_TYPES)}

Respond with ONLY the category name, nothing else.

Document text:
\"\"\"
{document_text[:3000]}
\"\"\"
"""
    response = client.models.generate_content(model=model, contents=prompt)
    label = response.text.strip().lower().strip('"').strip("'")

    for supported in SUPPORTED_TYPES:
        if supported in label:
            return supported

    raise ValueError(f"Could not classify document; model returned: {label!r}")
