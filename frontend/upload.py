import os

import pandas as pd
import streamlit as st

from analysis_engine import analyze_papers
from extractor import (
    compute_sha256,
    export_papers_json,
    extract_batch,
    find_tesseract,
)
from frontend.data_store import collection_hash, navigate, save_papers


def _size_label(num_bytes: int) -> str:
    if num_bytes < 1024 * 1024:
        return f"{num_bytes / 1024:.1f} KB"
    return f"{num_bytes / (1024 * 1024):.2f} MB"


def _init_queue_state() -> None:
    if "rl_staged_pdfs" not in st.session_state:
        st.session_state["rl_staged_pdfs"] = []
    if "rl_uploader_version" not in st.session_state:
        st.session_state["rl_uploader_version"] = 0


def _stage_new_files(uploaded_files: list, existing_papers: list) -> tuple[int, int]:
    """Append newly picked PDFs to the persistent staging queue, skipping duplicates."""
    staged = st.session_state["rl_staged_pdfs"]
    staged_hashes = {item["sha256"] for item in staged}
    existing_hashes = {
        str(paper["content_hash"]) for paper in existing_papers if paper.get("content_hash")
    }

    added = 0
    duplicates = 0
    for f in uploaded_files:
        data = f.getvalue()
        digest = compute_sha256(data) if data else ""
        if digest and digest in staged_hashes:
            duplicates += 1
            continue
        staged.append({
            "id": f"{digest[:10]}_{len(staged)}_{f.name}",
            "name": f.name,
            "size": len(data),
            "sha256": digest,
            "data": data,
            "matches_existing": bool(digest and digest in existing_hashes),
        })
        if digest:
            staged_hashes.add(digest)
        added += 1

    return added, duplicates


def _remove_staged_file(index: int) -> None:
    staged = st.session_state.get("rl_staged_pdfs", [])
    if 0 <= index < len(staged):
        staged.pop(index)


def _clear_staged_files() -> None:
    st.session_state["rl_staged_pdfs"] = []


def render_upload(papers: list) -> None:
    _init_queue_state()

    st.title("Upload papers")
    st.caption(
        "Upload two or more PDFs together, add more files separately, remove individual "
        "entries, and extract & analyze the full collection."
    )

    # OCR engine status banner
    tess = find_tesseract()
    if tess["available"] and tess["has_eng"]:
        st.success(
            f"OCR ready — {tess['version'] or 'Tesseract detected'} (`eng.traineddata` available) "
            "for scanned and mixed PDFs."
        )
    else:
        st.info(
            "Digital PDFs extract cleanly via PyMuPDF. "
            f"OCR status: {tess['error'] or 'Tesseract not installed'} — scanned image pages "
            "will be flagged instead of failing the batch."
        )

    # Multi-file picker + persistent Add button
    with st.container(border=True):
        st.subheader("1. Select PDFs")
        uploader_key = f"pdf_uploader_{st.session_state['rl_uploader_version']}"
        picked = st.file_uploader(
            "Drop one or more PDF files (supports 2, 3, 5+ papers)",
            type=["pdf"],
            accept_multiple_files=True,
            key=uploader_key,
            help="Select multiple files at once or add additional batches separately below.",
        )

        if st.button(
            "Add selected PDFs to queue",
            disabled=not picked,
            width="stretch",
            key="stage_selected_pdfs",
        ):
            added, dupes = _stage_new_files(list(picked or []), papers)
            st.session_state["rl_uploader_version"] += 1
            if added:
                st.toast(f"Added {added} PDF(s) to queue.")
            if dupes:
                st.warning(f"Skipped {dupes} duplicate PDF(s) already in the queue.")
            st.rerun()

    # Persistent queue table with per-file remove controls
    staged = st.session_state["rl_staged_pdfs"]
    with st.container(border=True):
        head_col, clear_col = st.columns([3, 1])
        with head_col:
            st.subheader(f"2. Staged collection ({len(staged)} file{'s' if len(staged) != 1 else ''})")
        with clear_col:
            st.button(
                "Clear queue",
                disabled=not staged,
                on_click=_clear_staged_files,
                width="stretch",
                key="clear_pdf_queue",
            )

        if not staged:
            st.caption(
                "No PDFs queued yet. Select files above and click **Add selected PDFs to queue**."
            )
        else:
            existing_hashes = {
                str(p["content_hash"]) for p in papers if p.get("content_hash")
            }
            for idx, item in enumerate(staged):
                c_name, c_size, c_hash, c_flag, c_btn = st.columns([4, 1.3, 1.5, 2, 1])
                c_name.markdown(f"**{item['name']}**")
                c_size.caption(_size_label(item["size"]))
                c_hash.caption(f"`{item['sha256'][:10]}`" if item["sha256"] else "`empty`")
                if item["sha256"] and item["sha256"] in existing_hashes:
                    c_flag.caption("Already in collection")
                elif item["size"] == 0:
                    c_flag.caption("Empty (0 bytes)")
                else:
                    c_flag.caption("Ready")
                c_btn.button(
                    "Remove",
                    key=f"remove_staged_{idx}_{item['sha256'][:8]}",
                    on_click=_remove_staged_file,
                    args=(idx,),
                    width="stretch",
                )

    # Extraction options & execution
    with st.container(border=True):
        st.subheader("3. Extract & analyze")
        opt1, opt2, opt3 = st.columns(3)
        with opt1:
            mode = st.radio(
                "Collection mode",
                ["Replace collection", "Append to existing"],
                index=0,
                key="upload_collection_mode",
            )
        with opt2:
            enable_ocr = st.checkbox(
                "Enable OCR for scanned/mixed pages",
                value=True,
                key="upload_enable_ocr",
            )
        with opt3:
            run_analysis_after = st.checkbox(
                "Run AI analysis after extraction",
                value=True,
                key="upload_run_analysis",
            )

        action_col, export_col = st.columns([2, 1])
        with action_col:
            extract_clicked = st.button(
                "Extract staged PDFs",
                type="primary",
                disabled=not staged,
                width="stretch",
                key="extract_papers",
            )
        with export_col:
            st.download_button(
                "Export current papers.json",
                data=export_papers_json(papers),
                file_name="papers.json",
                mime="application/json",
                disabled=not papers,
                width="stretch",
                key="export_papers_json_btn",
            )

        if extract_clicked:
            _run_extraction(
                staged_files=staged,
                existing_papers=papers if mode == "Append to existing" else [],
                enable_ocr=enable_ocr,
                run_analysis_after=run_analysis_after,
            )

    # Last extraction report
    report = st.session_state.get("rl_extraction_report")
    if report:
        with st.container(border=True):
            st.subheader("Last extraction report")
            df = pd.DataFrame(report)
            st.dataframe(df, hide_index=True, width="stretch")

            success_count = sum(1 for row in report if row.get("status") == "success")
            dup_count = sum(1 for row in report if row.get("status") == "duplicate")
            err_count = len(report) - success_count - dup_count
            st.caption(
                f"Extracted: {success_count} · Duplicates skipped: {dup_count} · "
                f"Errors/unreadable: {err_count}"
            )

            go_dash, go_gaps = st.columns(2)
            go_dash.button(
                "Go to Overview",
                on_click=navigate,
                args=("Dashboard",),
                width="stretch",
                key="upload_go_dashboard",
            )
            go_gaps.button(
                "View Research Gaps",
                on_click=navigate,
                args=("Gap analysis",),
                disabled=st.session_state.get("rl_analysis") is None,
                width="stretch",
                key="upload_go_gaps",
            )


def _run_extraction(
    staged_files: list,
    existing_papers: list,
    enable_ocr: bool,
    run_analysis_after: bool,
) -> None:
    api_key = (
        st.session_state.get("gemini_api_key")
        or os.getenv("GEMINI_API_KEY")
        or None
    )
    with st.spinner(f"Extracting {len(staged_files)} PDF(s)..."):
        new_papers, report = extract_batch(
            staged_files,
            existing_papers=existing_papers,
            enable_ocr=enable_ocr,
            api_key=api_key,
        )

    st.session_state["rl_extraction_report"] = report
    combined = list(existing_papers) + new_papers

    if not new_papers:
        st.warning(
            "No new papers were extracted. Check the extraction report below for "
            "duplicate or unreadable file details."
        )
        return

    save_papers(combined)
    st.session_state["rl_staged_pdfs"] = []
    st.session_state.pop("rl_analysis", None)
    st.session_state.pop("rl_analysis_hash", None)

    if run_analysis_after and len(combined) >= 2:
        with st.spinner("Running comparative AI analysis on the full collection..."):
            try:
                analysis = analyze_papers(combined, api_key=api_key)
                st.session_state["rl_analysis"] = analysis
                st.session_state["rl_analysis_hash"] = collection_hash(combined)
            except Exception as exc:
                st.error(f"Extraction succeeded, but analysis failed: {exc}")

    st.toast(f"Saved {len(combined)} paper(s) to data/papers.json.")
    st.rerun()
