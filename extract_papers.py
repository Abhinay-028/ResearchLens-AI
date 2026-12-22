import json
import os
from pathlib import Path
from typing import List, Literal, Optional

import pymupdf  # PyMuPDF
from google import genai
from pydantic import BaseModel, Field


# -----------------------------
# 1. JSON Schema (Pydantic)
# -----------------------------
class EvidenceItem(BaseModel):
    page: int = Field(description="1-based page number where the passage appears.")
    passage: str = Field(description="Exact verbatim quote or close supporting passage from that page.")


class ExtractedSection(BaseModel):
    present: bool = Field(description="True if this section or information exists in the paper; False if missing.")
    summary: Optional[str] = Field(
        default=None,
        description="Concise summary of the extracted section. Null if not present."
    )
    evidence: List[EvidenceItem] = Field(
        default_factory=list,
        description="Supporting passages with their 1-based page numbers."
    )


class ResearchPaperExtraction(BaseModel):
    title: Optional[str] = Field(default=None, description="Paper title if identifiable.")
    abstract: ExtractedSection
    methodology: ExtractedSection
    datasets: ExtractedSection
    results: ExtractedSection
    conclusions: ExtractedSection
    limitations: ExtractedSection


class PaperResult(BaseModel):
    file_name: str
    file_path: str
    status: Literal["success", "unreadable", "no_text", "error"]
    page_count: int = 0
    error_message: Optional[str] = None
    extraction: Optional[ResearchPaperExtraction] = None


# -----------------------------
# 2. PDF Validation & Extraction
# -----------------------------
def validate_and_extract_pdf(pdf_path: Path, min_chars: int = 100) -> tuple[str, int, str, Optional[str]]:
    """
    Returns (status, page_count, tagged_text, error_message).
    """
    if not pdf_path.exists() or not pdf_path.is_file():
        return "error", 0, "", "File does not exist."

    if pdf_path.suffix.lower() != ".pdf":
        return "error", 0, "", "File is not a PDF."

    if pdf_path.stat().st_size == 0:
        return "unreadable", 0, "", "PDF file is empty (0 bytes)."

    try:
        doc = pymupdf.open(pdf_path)
    except Exception as exc:
        return "unreadable", 0, "", f"PyMuPDF failed to open PDF: {exc}"

    with doc:
        if doc.is_encrypted:
            return "unreadable", len(doc), "", "PDF is password-protected / encrypted."

        page_count = len(doc)
        if page_count == 0:
            return "unreadable", 0, "", "PDF contains zero pages."

        pages_text = []
        total_chars = 0

        for page in doc:
            page_num = page.number + 1  # 1-based page number
            text = page.get_text("text", sort=True).strip()
            total_chars += len(text)
            if text:
                pages_text.append(f"\n--- PAGE {page_num} ---\n{text}")

        if total_chars < min_chars:
            return (
                "no_text",
                page_count,
                "",
                "PDF contains little or no extractable text (likely scanned images).",
            )

        return "success", page_count, "\n".join(pages_text), None


# -----------------------------
# 3. Gemini Structured Extraction
# -----------------------------
EXTRACTION_PROMPT = """You are an academic information extraction assistant.
Read the research paper text below. Each page is clearly marked with `--- PAGE N ---`.

Extract the following:
- title
- abstract
- methodology
- datasets
- results
- conclusions
- limitations

Rules:
1. For EVERY section you find, set `present` to true, provide a concise `summary`, and include 1-3 verbatim supporting `evidence` passages with the EXACT 1-based `page` number from the `--- PAGE N ---` markers.
2. If a section or limitation is NOT explicitly present in the paper, set `present` to false, `summary` to null, and `evidence` to an empty list []. Do NOT invent or assume missing information.
3. For limitations, look both in dedicated "Limitations" / "Threats to Validity" sections and inside Discussion/Conclusion paragraphs.

PAPER TEXT:
{paper_text}
"""


def extract_with_gemini(
    client: genai.Client,
    tagged_text: str,
    model_name: str = "gemini-helium",
) -> ResearchPaperExtraction:
    prompt = EXTRACTION_PROMPT.format(paper_text=tagged_text)

    interaction = client.interactions.create(
        model=model_name,
        input=prompt,
        response_format={
            "type": "text",
            "mime_type": "application/json",
            "schema": ResearchPaperExtraction.model_json_schema(),
        },
    )
    return ResearchPaperExtraction.model_validate_json(interaction.output_text)


# -----------------------------
# 4. Batch Processing & JSON Save
# -----------------------------
def process_pdfs(pdf_paths: List[str], output_json_path: str = "extracted_papers.json") -> List[PaperResult]:
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise EnvironmentError("GEMINI_API_KEY environment variable is not set.")

    client = genai.Client(api_key=api_key)
    model_name = os.getenv("GEMINI_MODEL", "gemini-helium")
    results: List[PaperResult] = []

    for raw_path in pdf_paths:
        path = Path(raw_path)
        print(f"Processing: {path.name} ...")

        status, page_count, tagged_text, err = validate_and_extract_pdf(path)

        if status != "success":
            results.append(
                PaperResult(
                    file_name=path.name,
                    file_path=str(path.resolve()),
                    status=status,
                    page_count=page_count,
                    error_message=err,
                )
            )
            print(f"  -> Skipped ({status}): {err}")
            continue

        try:
            extraction = extract_with_gemini(client, tagged_text, model_name=model_name)
            results.append(
                PaperResult(
                    file_name=path.name,
                    file_path=str(path.resolve()),
                    status="success",
                    page_count=page_count,
                    extraction=extraction,
                )
            )
            print("  -> Extracted successfully.")
        except Exception as exc:
            results.append(
                PaperResult(
                    file_name=path.name,
                    file_path=str(path.resolve()),
                    status="error",
                    page_count=page_count,
                    error_message=f"Gemini extraction failed: {exc}",
                )
            )
            print(f"  -> Extraction error: {exc}")

    output_path = Path(output_json_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump([r.model_dump() for r in results], f, indent=2, ensure_ascii=False)

    print(f"\nSaved {len(results)} result(s) to {output_path.resolve()}")
    return results


if __name__ == "__main__":
    # Example usage: pass any list of PDF file paths
    input_dir = Path("papers")
    pdfs = sorted(str(p) for p in input_dir.glob("*.pdf")) if input_dir.exists() else []

    if not pdfs:
        print("Place PDF files in a ./papers directory or pass a list of file paths to process_pdfs().")
    else:
        process_pdfs(pdfs, output_json_path="output/extracted_papers.json")