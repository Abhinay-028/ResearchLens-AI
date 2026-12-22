import pandas as pd
import streamlit as st

from frontend.data_store import save_papers


def _size_label(num_bytes: int) -> str:
    if num_bytes < 1024 * 1024:
        return f"{num_bytes / 1024:.1f} KB"
    return f"{num_bytes / (1024 * 1024):.2f} MB"


def render_upload(_papers: list) -> None:
    st.title("Upload papers", icon=":material/upload_file:")
    st.caption(
        "Drop one or more PDFs. Extraction writes structured records to data/papers.json."
    )

    files = st.file_uploader(
        "Research PDFs",
        type=["pdf"],
        accept_multiple_files=True,
        help="PDF only. Each file is passed to the extractor as an uploaded file object.",
    )

    selected = list(files or [])
    if selected:
        st.caption(f"{len(selected)} file{'s' if len(selected) != 1 else ''} ready.")
        listing = pd.DataFrame(
            [{"File": item.name, "Size": _size_label(item.size)} for item in selected]
        )
        st.dataframe(
            listing,
            hide_index=True,
            alt="Selected PDF file names and sizes",
        )
    else:
        st.caption("No files selected.")

    if st.button(
        "Extract into papers.json",
        type="primary",
        icon=":material/play_arrow:",
        disabled=not selected,
        key="extract_papers",
    ):
        _extract(selected)


def _extract(files: list) -> None:
    try:
        from extractor import extract
    except ImportError:
        st.error(
            "The PDF extractor is not connected yet. Add extractor.py with extract(files) that returns a list of paper objects. This button will then overwrite data/papers.json.",
            icon=":material/error:",
        )
        return

    try:
        result = extract(files)
    except Exception as exc:
        st.error(f"Extraction failed: {exc}", icon=":material/error:")
        return

    if not isinstance(result, list) or not all(isinstance(item, dict) for item in result):
        st.error(
            "extractor.extract must return a list of paper objects. data/papers.json was left unchanged.",
            icon=":material/error:",
        )
        return

    save_papers(result)
    st.toast(f"Wrote {len(result)} papers to data/papers.json.")
    st.rerun()
