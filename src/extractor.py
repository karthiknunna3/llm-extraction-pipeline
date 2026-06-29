"""
Core extraction logic: takes raw document text + a target Pydantic schema,
prompts Gemini to return JSON matching that schema, then validates the
response before it's allowed to proceed downstream.

This is the heart of the project: the LLM does the "parsing" that would
traditionally require brittle regex/template rules, while Pydantic acts as
a safety net that catches malformed or hallucinated output before it
reaches storage.
"""
import json
import os
from typing import TypeVar

from pydantic import BaseModel, ValidationError
from google import genai

ModelT = TypeVar("ModelT", bound=BaseModel)

# Reads from the GEMINI_API_KEY environment variable automatically.
_client = None


def get_client() -> genai.Client:
    global _client
    if _client is None:
        api_key = os.environ.get("GEMINI_API_KEY")
        if not api_key:
            raise RuntimeError(
                "GEMINI_API_KEY environment variable is not set. "
                "Get a key from https://aistudio.google.com/apikey and "
                "run: export GEMINI_API_KEY=your_key_here"
            )
        _client = genai.Client(api_key=api_key)
    return _client


class ExtractionError(Exception):
    """Raised when Gemini's output fails schema validation even after retry."""
    pass


def _build_prompt(document_text: str, schema_cls: type[BaseModel]) -> str:
    schema_json = json.dumps(schema_cls.model_json_schema(), indent=2)
    return f"""You are a precise document data-extraction engine.

Extract structured data from the document text below and return ONLY a
single JSON object that strictly matches this JSON Schema. Do not include
any explanation, markdown formatting, or code fences -- return raw JSON only.

If a field's value is not present in the document, omit it (for optional
fields) or use your best reasonable inference only for required fields.
Do not invent numeric values (prices, totals, results) that are not
present in the source text.

JSON Schema:
{schema_json}

Document text:
\"\"\"
{document_text}
\"\"\"

Return only the JSON object.
"""


def extract_structured(
    document_text: str,
    schema_cls: type[ModelT],
    model: str = "gemini-2.5-flash",
    max_retries: int = 1,
) -> ModelT:
    """Extracts structured data from document_text matching schema_cls.

    Sends the document text plus the target JSON schema to Gemini, asks for
    a JSON-only response, then validates it against the Pydantic model.
    If validation fails, retries once with the validation error appended to
    the prompt so the model can self-correct.
    """
    client = get_client()
    prompt = _build_prompt(document_text, schema_cls)

    last_error: Exception | None = None
    for attempt in range(max_retries + 1):
        response = client.models.generate_content(
            model=model,
            contents=prompt,
            config={
                "response_mime_type": "application/json",
            },
        )
        raw_text = response.text.strip()

        try:
            data = json.loads(raw_text)
        except json.JSONDecodeError as e:
            last_error = e
            prompt += f"\n\nYour previous response was not valid JSON: {e}. Return only valid JSON."
            continue

        try:
            return schema_cls.model_validate(data)
        except ValidationError as e:
            last_error = e
            prompt += f"\n\nYour previous response failed schema validation:\n{e}\nFix it and return only valid JSON."
            continue

    raise ExtractionError(
        f"Failed to extract valid {schema_cls.__name__} after {max_retries + 1} attempt(s). "
        f"Last error: {last_error}"
    )
