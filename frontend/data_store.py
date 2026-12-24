import hashlib
import json
import os
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parent.parent
PAPERS_PATH = ROOT / "data" / "papers.json"
CSS_PATH = ROOT / "assets" / "style.css"

PAPERS_STATE_KEY = "rl_papers"
USE_DISK = os.getenv("RESEARCHLENS_LOCAL_DISK", "0").strip().lower() in (
    "1",
    "true",
    "yes",
)


def collection_hash(papers: list) -> str:
    content = json.dumps(papers, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(content.encode("utf-8")).hexdigest()


def navigate(page: str) -> None:
    st.session_state.current_page = page


def _read_disk_papers() -> list:
    if not PAPERS_PATH.exists():
        return []
    try:
        data = json.loads(PAPERS_PATH.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        st.error(
            "data/papers.json is not valid JSON. Run extraction again after fixing the file.",
            icon=":material/error:",
        )
        return []
    if not isinstance(data, list):
        st.error(
            "data/papers.json must be a list of paper objects.",
            icon=":material/error:",
        )
        return []
    return data


def load_papers() -> list:
    if PAPERS_STATE_KEY not in st.session_state:
        st.session_state[PAPERS_STATE_KEY] = _read_disk_papers() if USE_DISK else []
    papers = st.session_state[PAPERS_STATE_KEY]
    return papers if isinstance(papers, list) else []


def save_papers(papers: list) -> None:
    clean = list(papers)
    st.session_state[PAPERS_STATE_KEY] = clean
    if USE_DISK:
        PAPERS_PATH.parent.mkdir(parents=True, exist_ok=True)
        PAPERS_PATH.write_text(
            json.dumps(clean, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )


def clear_papers() -> None:
    save_papers([])
    for key in (
        "rl_analysis",
        "rl_analysis_hash",
        "rl_extraction_report",
        "show_success",
    ):
        st.session_state.pop(key, None)
