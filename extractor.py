"""Member 1 PDF Extraction Pipeline for ResearchLens AI.

Supports:
- Multiple PDFs (digital, scanned, and mixed)
- Per-page OCR via Tesseract (auto-discovered on Windows/Linux/macOS; graceful fallback)
- Safe PyMuPDF geometry (never calls deprecated/removed get_area())
- Corrupt, empty, encrypted, and non-PDF error handling
- Content SHA-256 and normalized-title duplicate detection
- Structured extraction via Gemini (with model fallback) or offline heuristic parser
- Page-linked verbatim evidence passages and JSON export
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any

SECTION_MAP = {
    "abstract": "abstract",
    "methodology": "methodology",
    "datasets": "dataset",
    "results": "results",
    "conclusions": "conclusion",
    "limitations": "limitations",
}

GEMINI_MODELS = [
    "gemini-3.1-flash-lite",
    "gemini-2.5-flash",
    "gemini-2.5-flash-lite",
]

MIN_PAGE_TEXT_CHARS = 40
MIN_TOTAL_TEXT_CHARS = 50
OCR_DPI = 200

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


# ==========================================
# 1. HASHING & DUPLICATE HELPERS
# ==========================================

def compute_sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def normalize_title(title: str | None) -> str:
    if not title:
        return ""
    return re.sub(r"[^a-z0-9]+", " ", title.lower()).strip()


def read_file_payload(uploaded_file: Any) -> tuple[str, bytes]:
    """Read filename and raw bytes from a Streamlit UploadedFile, dict, or path."""
    if isinstance(uploaded_file, dict) and "data" in uploaded_file:
        return str(uploaded_file.get("name") or "uploaded.pdf"), bytes(uploaded_file["data"])
    if isinstance(uploaded_file, (str, Path)):
        path = Path(uploaded_file)
        return path.name, path.read_bytes()
    file_name = str(getattr(uploaded_file, "name", "uploaded.pdf"))
    if hasattr(uploaded_file, "getvalue"):
        data = uploaded_file.getvalue()
    else:
        pos = uploaded_file.tell() if hasattr(uploaded_file, "tell") else None
        data = uploaded_file.read()
        if pos is not None and hasattr(uploaded_file, "seek"):
            uploaded_file.seek(pos)
    return file_name, bytes(data or b"")


# ==========================================
# 2. TESSERACT OCR DISCOVERY & EXECUTION
# ==========================================

def _candidate_tesseract_paths() -> list[Path]:
    candidates: list[Path] = []
    env_cmd = os.getenv("TESSERACT_CMD")
    if env_cmd:
        candidates.append(Path(env_cmd))
    which_cmd = shutil.which("tesseract")
    if which_cmd:
        candidates.append(Path(which_cmd))
    if os.name == "nt":
        local_app = os.getenv("LOCALAPPDATA", "")
        candidates.extend([
            Path(r"C:\Program Files\Tesseract-OCR\tesseract.exe"),
            Path(r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe"),
        ])
        if local_app:
            candidates.append(Path(local_app) / "Programs" / "Tesseract-OCR" / "tesseract.exe")
    return candidates


def find_tesseract() -> dict[str, Any]:
    """Detect Tesseract binary, version, and English traineddata availability."""
    exe_path: Path | None = None
    for candidate in _candidate_tesseract_paths():
        if candidate.is_file():
            exe_path = candidate
            break

    if exe_path is None:
        return {
            "available": False,
            "cmd": None,
            "tessdata_dir": None,
            "has_eng": False,
            "version": None,
            "error": (
                "Tesseract OCR executable not found. Install Tesseract OCR on Windows "
                "(e.g. C:\\Program Files\\Tesseract-OCR\\tesseract.exe) or set TESSERACT_CMD."
            ),
        }

    # Locate tessdata directory
    tessdata_candidates: list[Path] = []
    env_prefix = os.getenv("TESSDATA_PREFIX")
    if env_prefix:
        prefix = Path(env_prefix)
        tessdata_candidates.extend([prefix, prefix / "tessdata"])
    tessdata_candidates.append(exe_path.parent / "tessdata")

    tessdata_dir: Path | None = None
    has_eng = False
    for td in tessdata_candidates:
        if td.is_dir():
            tessdata_dir = td
            if (td / "eng.traineddata").is_file():
                has_eng = True
                break

    version = None
    try:
        proc = subprocess.run(
            [str(exe_path), "--version"],
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
        first_line = (proc.stdout or proc.stderr or "").splitlines()
        version = first_line[0].strip() if first_line else None
    except Exception as exc:
        return {
            "available": False,
            "cmd": str(exe_path),
            "tessdata_dir": str(tessdata_dir) if tessdata_dir else None,
            "has_eng": has_eng,
            "version": None,
            "error": f"Failed to run Tesseract: {exc}",
        }

    return {
        "available": True,
        "cmd": str(exe_path),
        "tessdata_dir": str(tessdata_dir) if tessdata_dir else None,
        "has_eng": has_eng,
        "version": version,
        "error": None if has_eng else "eng.traineddata not found in tessdata directory.",
    }


def _page_image_coverage_ratio(page: Any) -> float:
    """Safely estimate fraction of a PDF page covered by raster images without get_area()."""
    page_rect = page.rect
    page_area = float(page_rect.width) * float(page_rect.height)
    if page_area <= 0:
        return 0.0
    covered = 0.0
    try:
        for img in page.get_images(full=True):
            xref = img[0]
            for rect in page.get_image_rects(xref):
                covered += max(0.0, float(rect.width)) * max(0.0, float(rect.height))
    except Exception:
        return 0.0
    return min(1.0, covered / page_area)


def _ocr_page_with_tesseract(page: Any, tesseract_info: dict[str, Any], lang: str = "eng") -> str:
    """Render a PyMuPDF page to PNG and extract text via Tesseract CLI."""
    cmd = tesseract_info.get("cmd")
    if not cmd:
        return ""

    pixmap = page.get_pixmap(dpi=OCR_DPI, alpha=False)
    png_bytes = pixmap.tobytes("png")

    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp:
        tmp_path = Path(tmp.name)
        tmp.write(png_bytes)

    try:
        args = [cmd, str(tmp_path), "stdout", "-l", lang, "--psm", "3"]
        tessdata_dir = tesseract_info.get("tessdata_dir")
        env = os.environ.copy()
        if tessdata_dir:
            env["TESSDATA_PREFIX"] = str(tessdata_dir)
        proc = subprocess.run(
            args,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=60,
            env=env,
            check=False,
        )
        if proc.returncode != 0:
            return ""
        return (proc.stdout or "").strip()
    finally:
        tmp_path.unlink(missing_ok=True)


# ==========================================
# 3. PDF VALIDATION & PER-PAGE EXTRACTION
# ==========================================

def extract_pdf_pages(
    data: bytes,
    file_name: str,
    enable_ocr: bool = True,
    tesseract_info: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Validate and extract text page-by-page from digital, scanned, or mixed PDFs."""
    import pymupdf

    if not file_name.lower().endswith(".pdf"):
        return {
            "status": "invalid",
            "extraction_mode": "invalid",
            "page_count": 0,
            "pages": [],
            "pages_digital": 0,
            "pages_ocr": 0,
            "pages_ocr_skipped": 0,
            "warning": None,
            "error": "File is not a PDF.",
        }

    if not data:
        return {
            "status": "empty",
            "extraction_mode": "empty",
            "page_count": 0,
            "pages": [],
            "pages_digital": 0,
            "pages_ocr": 0,
            "pages_ocr_skipped": 0,
            "warning": None,
            "error": "PDF file is empty (0 bytes).",
        }

    if b"%PDF" not in data[:1024]:
        return {
            "status": "corrupted",
            "extraction_mode": "corrupted",
            "page_count": 0,
            "pages": [],
            "pages_digital": 0,
            "pages_ocr": 0,
            "pages_ocr_skipped": 0,
            "warning": None,
            "error": "File header does not match a valid PDF document.",
        }

    try:
        doc = pymupdf.open(stream=data, filetype="pdf")
    except Exception as exc:
        return {
            "status": "corrupted",
            "extraction_mode": "corrupted",
            "page_count": 0,
            "pages": [],
            "pages_digital": 0,
            "pages_ocr": 0,
            "pages_ocr_skipped": 0,
            "warning": None,
            "error": f"PyMuPDF could not open PDF: {exc}",
        }

    tess = tesseract_info if tesseract_info is not None else find_tesseract()

    pages: list[tuple[int, str]] = []
    pages_digital = 0
    pages_ocr = 0
    pages_ocr_skipped = 0
    total_chars = 0
    warnings: list[str] = []

    with doc:
        if doc.is_encrypted:
            return {
                "status": "encrypted",
                "extraction_mode": "encrypted",
                "page_count": len(doc),
                "pages": [],
                "pages_digital": 0,
                "pages_ocr": 0,
                "pages_ocr_skipped": 0,
                "warning": None,
                "error": "PDF is password-protected / encrypted.",
            }

        page_count = len(doc)
        if page_count == 0:
            return {
                "status": "corrupted",
                "extraction_mode": "empty",
                "page_count": 0,
                "pages": [],
                "pages_digital": 0,
                "pages_ocr": 0,
                "pages_ocr_skipped": 0,
                "warning": None,
                "error": "PDF contains zero pages.",
            }

        for page in doc:
            page_num = page.number + 1
            text = page.get_text("text", sort=True).strip()

            if len(text) >= MIN_PAGE_TEXT_CHARS:
                pages.append((page_num, text))
                pages_digital += 1
                total_chars += len(text)
                continue

            # Sparse text page -> check whether OCR is appropriate
            has_images = _page_image_coverage_ratio(page) > 0.05 or bool(page.get_images())
            if enable_ocr and has_images:
                if tess.get("available") and tess.get("has_eng"):
                    ocr_text = _ocr_page_with_tesseract(page, tess)
                    if len(ocr_text) >= 15:
                        pages.append((page_num, ocr_text))
                        pages_ocr += 1
                        total_chars += len(ocr_text)
                        continue
                else:
                    pages_ocr_skipped += 1

            if text:
                pages.append((page_num, text))
                pages_digital += 1
                total_chars += len(text)

    if pages_ocr_skipped > 0:
        warnings.append(
            f"{pages_ocr_skipped} image-based page(s) skipped OCR because "
            f"{tess.get('error') or 'Tesseract OCR is unavailable.'}"
        )

    if total_chars < MIN_TOTAL_TEXT_CHARS:
        err = "PDF contains little or no extractable text (likely scanned images)."
        if pages_ocr_skipped > 0:
            err += " Install Tesseract OCR (with eng.traineddata) to extract scanned pages."
        return {
            "status": "no_text",
            "extraction_mode": "ocr_unavailable" if pages_ocr_skipped else "no_text",
            "page_count": page_count,
            "pages": pages,
            "pages_digital": pages_digital,
            "pages_ocr": pages_ocr,
            "pages_ocr_skipped": pages_ocr_skipped,
            "warning": " ".join(warnings) if warnings else None,
            "error": err,
        }

    if pages_digital > 0 and pages_ocr > 0:
        mode = "mixed"
    elif pages_ocr > 0:
        mode = "ocr"
    else:
        mode = "digital"

    return {
        "status": "success",
        "extraction_mode": mode,
        "page_count": page_count,
        "pages": pages,
        "pages_digital": pages_digital,
        "pages_ocr": pages_ocr,
        "pages_ocr_skipped": pages_ocr_skipped,
        "warning": " ".join(warnings) if warnings else None,
        "error": None,
    }


# ==========================================
# 4. STRUCTURED EXTRACTION (GEMINI + OFFLINE)
# ==========================================

def _split_limitations(summary: str | None, evidence_items: list[dict[str, Any]]) -> list[str]:
    if not summary and not evidence_items:
        return []
    text = (summary or "").strip()
    if text:
        parts = re.split(r"\s*;\s*|\(\d+\)\s*", text)
        cleaned = [part.strip(" .;-") for part in parts if len(part.strip(" .;-")) > 12]
        if cleaned:
            return cleaned[:6]
        return [text]
    return [item["text"] for item in evidence_items if item.get("text")][:4]


def normalize_extracted_paper(
    record: dict[str, Any],
    paper_id: str,
    content_hash: str | None = None,
    extraction_meta: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Convert a Member-1 PaperResult dict into the unified ResearchLens paper schema."""
    extraction = record.get("extraction") or {}
    evidence: list[dict[str, Any]] = []

    paper: dict[str, Any] = {
        "paper_id": paper_id,
        "file_name": record.get("file_name") or f"{paper_id}.pdf",
        "page_count": int(record.get("page_count") or 0),
        "title": (extraction.get("title") or Path(record.get("file_name") or paper_id).stem).strip(),
        "abstract": "",
        "methodology": "",
        "dataset": "",
        "results": "",
        "conclusion": "",
        "limitations": [],
        "evidence": evidence,
    }

    if content_hash:
        paper["content_hash"] = content_hash
    if extraction_meta:
        paper["extraction_mode"] = extraction_meta.get("extraction_mode", "digital")
        paper["pages_digital"] = extraction_meta.get("pages_digital", 0)
        paper["pages_ocr"] = extraction_meta.get("pages_ocr", 0)

    for src_key, dst_key in SECTION_MAP.items():
        section = extraction.get(src_key) or {}
        if not isinstance(section, dict):
            continue

        sec_evidence: list[dict[str, Any]] = []
        for item in section.get("evidence") or []:
            if not isinstance(item, dict):
                continue
            passage = str(item.get("passage") or item.get("text") or "").strip()
            if not passage:
                continue
            ev = {
                "field": dst_key,
                "section": src_key,
                "page": item.get("page"),
                "text": passage,
            }
            evidence.append(ev)
            sec_evidence.append(ev)

        summary = str(section.get("summary") or "").strip() if section.get("present") else ""
        if dst_key == "limitations":
            paper["limitations"] = _split_limitations(summary, sec_evidence)
        else:
            paper[dst_key] = summary

    return paper


def _extract_with_gemini(tagged_text: str, api_key: str | None = None) -> tuple[dict[str, Any] | None, str | None]:
    """Try structured extraction via Gemini; return (extraction_dict, model_used)."""
    key = api_key or os.getenv("GEMINI_API_KEY")
    if not key or os.getenv("RESEARCHLENS_OFFLINE") == "1":
        return None, None

    try:
        from google import genai
        from extract_papers import ResearchPaperExtraction
    except Exception:
        return None, None

    client = genai.Client(api_key=key)
    prompt = EXTRACTION_PROMPT.format(paper_text=tagged_text[:120000])
    model_candidates: list[str] = []
    if os.getenv("GEMINI_MODEL"):
        model_candidates.append(os.getenv("GEMINI_MODEL", ""))
    model_candidates.extend(m for m in GEMINI_MODELS if m not in model_candidates)

    for model_name in model_candidates:
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=prompt,
                config={
                    "response_mime_type": "application/json",
                    "response_schema": ResearchPaperExtraction,
                },
            )
            parsed = ResearchPaperExtraction.model_validate_json(response.text)
            return parsed.model_dump(), model_name
        except Exception:
            continue

    return None, None


def _local_heuristic_extract(pages: list[tuple[int, str]], file_name: str) -> dict[str, Any]:
    """Offline heuristic section extractor keeping page-linked verbatim evidence."""
    first_lines = [line.strip() for line in pages[0][1].splitlines() if len(line.strip()) > 6]
    title = first_lines[0][:140] if first_lines else Path(file_name).stem

    section_keywords = {
        "abstract": ["abstract", "summary"],
        "methodology": [
            "methodology", "method", "approach", "experiment",
            "survey", "architecture", "framework", "model", "algorithm",
        ],
        "datasets": [
            "dataset", "datasets", "data collection", "sample",
            "corpus", "participants", "benchmark", "data availability",
        ],
        "results": [
            "results", "result", "findings", "accuracy",
            "performance", "evaluation", "metric", "table",
        ],
        "conclusions": ["conclusion", "conclusions", "future work", "in summary"],
        "limitations": [
            "limitation", "limitations", "threat", "validity",
            "constraint", "drawback", "bias", "lack of",
        ],
    }

    extracted: dict[str, Any] = {"title": title}

    for sec_key, keywords in section_keywords.items():
        matches: list[dict[str, Any]] = []
        seen: set[str] = set()
        for page_num, text in pages:
            paragraphs = [re.sub(r"\s+", " ", p).strip() for p in re.split(r"\n\s*\n+", text)]
            for para in paragraphs:
                if len(para) < 35:
                    continue
                low = para.lower()
                if any(kw in low for kw in keywords):
                    snippet = para[:420].strip()
                    if snippet not in seen:
                        matches.append({"page": page_num, "passage": snippet})
                        seen.add(snippet)
                if len(matches) >= 2:
                    break
            if len(matches) >= 2:
                break

        if not matches and sec_key == "abstract":
            fallback_text = re.sub(r"\s+", " ", pages[0][1]).strip()[:420]
            if fallback_text:
                matches.append({"page": pages[0][0], "passage": fallback_text})

        extracted[sec_key] = {
            "present": bool(matches),
            "summary": matches[0]["passage"][:260] if matches else None,
            "evidence": matches,
        }

    return extracted


# ==========================================
# 5. BATCH PIPELINE & PUBLIC ENTRYPOINTS
# ==========================================

def extract_batch(
    files: list[Any],
    existing_papers: list[dict[str, Any]] | None = None,
    enable_ocr: bool = True,
    api_key: str | None = None,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Process multiple PDFs with dedup, OCR, and detailed per-file report.

    Returns (extracted_papers, report_rows).
    """
    existing = list(existing_papers or [])
    seen_hashes: set[str] = {
        str(p["content_hash"]) for p in existing if p.get("content_hash")
    }
    seen_titles: set[str] = {
        normalize_title(p.get("title")) for p in existing if normalize_title(p.get("title"))
    }
    next_index = len(existing) + 1

    # Ensure unique P-IDs even when existing IDs contain gaps
    existing_ids = {str(p.get("paper_id")) for p in existing if p.get("paper_id")}

    tess_info = find_tesseract() if enable_ocr else {"available": False, "has_eng": False, "error": "OCR disabled."}

    new_papers: list[dict[str, Any]] = []
    report: list[dict[str, Any]] = []

    for uploaded in files:
        file_name, data = read_file_payload(uploaded)
        file_hash = compute_sha256(data) if data else ""

        if file_hash and file_hash in seen_hashes:
            report.append({
                "file_name": file_name,
                "status": "duplicate",
                "mode": "skipped",
                "page_count": 0,
                "pages_digital": 0,
                "pages_ocr": 0,
                "evidence_count": 0,
                "sha256": file_hash[:10],
                "message": "Duplicate file content detected (SHA-256 match); skipped.",
            })
            continue

        page_result = extract_pdf_pages(
            data=data,
            file_name=file_name,
            enable_ocr=enable_ocr,
            tesseract_info=tess_info,
        )

        if page_result["status"] != "success":
            report.append({
                "file_name": file_name,
                "status": page_result["status"],
                "mode": page_result["extraction_mode"],
                "page_count": page_result["page_count"],
                "pages_digital": page_result["pages_digital"],
                "pages_ocr": page_result["pages_ocr"],
                "evidence_count": 0,
                "sha256": file_hash[:10],
                "message": page_result["error"] or "Extraction failed.",
            })
            continue

        tagged_text = "\n".join(
            f"\n--- PAGE {num} ---\n{text}" for num, text in page_result["pages"]
        )
        extraction, model_used = _extract_with_gemini(tagged_text, api_key=api_key)
        parser_label = f"gemini:{model_used}" if extraction is not None else "local_heuristic"
        if extraction is None:
            extraction = _local_heuristic_extract(page_result["pages"], file_name)

        norm_title = normalize_title(extraction.get("title"))
        if norm_title and norm_title in seen_titles:
            report.append({
                "file_name": file_name,
                "status": "duplicate",
                "mode": "skipped",
                "page_count": page_result["page_count"],
                "pages_digital": page_result["pages_digital"],
                "pages_ocr": page_result["pages_ocr"],
                "evidence_count": 0,
                "sha256": file_hash[:10],
                "message": f"Duplicate paper title detected ('{extraction.get('title')}'); skipped.",
            })
            continue

        while f"P{next_index}" in existing_ids:
            next_index += 1
        paper_id = f"P{next_index}"
        existing_ids.add(paper_id)
        next_index += 1

        record = {
            "file_name": file_name,
            "page_count": page_result["page_count"],
            "status": "success",
            "extraction": extraction,
        }
        paper = normalize_extracted_paper(
            record,
            paper_id=paper_id,
            content_hash=file_hash,
            extraction_meta=page_result,
        )
        new_papers.append(paper)
        if file_hash:
            seen_hashes.add(file_hash)
        if norm_title:
            seen_titles.add(norm_title)

        msg = f"Extracted as {paper_id} via {parser_label}."
        if page_result.get("warning"):
            msg += f" Warning: {page_result['warning']}"

        report.append({
            "file_name": file_name,
            "status": "success",
            "mode": page_result["extraction_mode"],
            "page_count": page_result["page_count"],
            "pages_digital": page_result["pages_digital"],
            "pages_ocr": page_result["pages_ocr"],
            "evidence_count": len(paper.get("evidence") or []),
            "sha256": file_hash[:10],
            "message": msg,
        })

    return new_papers, report


def extract(files: list[Any]) -> list[dict[str, Any]]:
    """Backwards-compatible entrypoint expected by frontend/upload.py."""
    papers, _report = extract_batch(files)
    return papers


def convert_extracted_file(input_path: str | Path, output_path: str | Path | None = None) -> list[dict[str, Any]]:
    """Load Member-1 output/extracted_papers.json and convert successful records."""
    raw = json.loads(Path(input_path).read_text(encoding="utf-8"))
    if not isinstance(raw, list):
        raise ValueError("Extracted JSON must contain a list of paper results.")

    papers: list[dict[str, Any]] = []
    for record in raw:
        if not isinstance(record, dict) or record.get("status") != "success":
            continue
        papers.append(normalize_extracted_paper(record, f"P{len(papers) + 1}"))

    if output_path is not None:
        export_papers_json(papers, output_path)

    return papers


def export_papers_json(papers: list[dict[str, Any]], output_path: str | Path | None = None) -> str:
    """Serialize papers collection to formatted JSON, optionally saving to disk."""
    text = json.dumps(papers, indent=2, ensure_ascii=False) + "\n"
    if output_path is not None:
        out = Path(output_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text, encoding="utf-8")
    return text


if __name__ == "__main__":
    root = Path(__file__).resolve().parent
    src = root / "output" / "extracted_papers.json"
    dst = root / "data" / "papers.json"
    if src.exists():
        result = convert_extracted_file(src, dst)
        print(f"Converted {len(result)} paper(s) from {src} -> {dst}")
    else:
        print(f"No extracted file found at {src}")
