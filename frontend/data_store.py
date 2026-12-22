import json
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parent.parent
PAPERS_PATH = ROOT / "data" / "papers.json"
CSS_PATH = ROOT / "assets" / "style.css"


def load_papers() -> list:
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


def save_papers(papers: list) -> None:
    PAPERS_PATH.parent.mkdir(parents=True, exist_ok=True)
    PAPERS_PATH.write_text(
        json.dumps(papers, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
