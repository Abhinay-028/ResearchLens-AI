import os

import streamlit as st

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
        str(paper["content_hash"])
        for paper in existing_papers
        if paper.get("content_hash")
    }

    added = 0
    duplicates = 0
    for f in uploaded_files:
        data = f.getvalue()
        digest = compute_sha256(data) if data else ""
        if digest and digest in staged_hashes:
            duplicates += 1
            continue
        staged.append(
            {
                "id": f"{digest[:10]}_{len(staged)}_{f.name}",
                "name": f.name,
                "size": len(data),
                "sha256": digest,
                "data": data,
                "matches_existing": bool(digest and digest in existing_hashes),
            }
        )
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
    st.caption("Add PDFs together or in batches. Comparison needs at least two papers.")
    if st.session_state.pop("show_success", False):
        st.success(f"Saved {len(papers)} papers in this collection.")
        st.button(
            "View results" if st.session_state.get("rl_analysis") else "Open overview",
            type="primary",
            on_click=navigate,
            args=("Dashboard",),
        )
    with st.container(key="panel_files"):
        uploader_key = f"pdf_uploader_{st.session_state['rl_uploader_version']}"
        picked = st.file_uploader(
            "Choose PDFs",
            type=["pdf"],
            accept_multiple_files=True,
            key=uploader_key,
            label_visibility="collapsed",
        )
        if picked:
            added, skipped = _stage_new_files(picked, papers)
            st.session_state.rl_uploader_version += 1
            if skipped:
                st.session_state.duplicate_notice = skipped
            st.rerun()
        if skipped := st.session_state.pop("duplicate_notice", 0):
            st.caption(f"Skipped {skipped} duplicate file(s).")
        staged = st.session_state.rl_staged_pdfs
        if staged:
            a, b = st.columns([3, 1])
            a.subheader(f"Selected files · {len(staged)}")
            b.button("Clear all", on_click=_clear_staged_files, width="stretch")
            for idx, item in enumerate(staged):
                a, b = st.columns([5, 1], vertical_alignment="center")
                a.text(item["name"])
                status = " · Already saved" if item["matches_existing"] else ""
                a.caption(_size_label(item["size"]) + status)
                b.button(
                    "Remove",
                    key=f"remove_{idx}",
                    on_click=_remove_staged_file,
                    args=(idx,),
                )
        else:
            st.caption("Files you choose will appear here before extraction.")

    with st.container(key="panel_review"):
        st.subheader("Review settings")
        if papers:
            mode = st.radio(
                "Collection mode",
                ["Append to existing", "Replace collection"],
                index=0,
                horizontal=True,
                key="upload_collection_mode",
            )
            if mode == "Replace collection":
                st.warning(
                    f"This replaces all {len(papers)} saved papers after successful extraction."
                )
            else:
                st.caption(
                    f"New papers will be added to your {len(papers)} saved papers."
                )
        else:
            mode = "Replace collection"
        with st.expander("OCR and analysis options"):
            tess = find_tesseract()
            if tess["available"] and tess["has_eng"]:
                st.caption("English OCR is available for scanned pages.")
            else:
                st.caption("English OCR is unavailable. Scanned pages will be flagged.")
            enable_ocr = st.checkbox(
                "Read scanned pages with OCR", value=True, key="upload_enable_ocr"
            )
            run_analysis_after = st.checkbox(
                "Analyze after extraction", value=True, key="upload_run_analysis"
            )
            st.caption(
                "Configure Gemini in Overview. When enabled, paper content may be sent to Gemini."
            )
        action_col, export_col = st.columns([2, 1])
        estimated = len(staged) + (len(papers) if mode == "Append to existing" else 0)
        with action_col:
            extract_clicked = st.button(
                (
                    "Extract and analyze"
                    if run_analysis_after and estimated >= 2
                    else "Extract papers"
                ),
                type="primary",
                disabled=not staged,
                width="stretch",
                key="extract_papers",
                icon=":material/auto_awesome:",
            )
        with export_col:
            st.download_button(
                "Export saved papers",
                data=export_papers_json(papers),
                file_name="papers.json",
                mime="application/json",
                disabled=not papers,
                width="stretch",
            )
        if extract_clicked:
            _run_extraction(
                staged_files=staged,
                existing_papers=papers if mode == "Append to existing" else [],
                enable_ocr=enable_ocr,
                run_analysis_after=run_analysis_after,
            )

    if err := st.session_state.pop("analysis_error", None):
        st.error(err)
    # Last extraction report
    report = st.session_state.get("rl_extraction_report")
    if report:
        with st.container(key="panel_report"):
            st.subheader("Last extraction report")
            import pandas as pd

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
        st.session_state.get("gemini_api_key") or os.getenv("GEMINI_API_KEY") or None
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
    st.session_state.show_success = True
    st.session_state["rl_staged_pdfs"] = []
    st.session_state.pop("rl_analysis", None)
    st.session_state.pop("rl_analysis_hash", None)

    if run_analysis_after and len(combined) >= 2:
        with st.spinner("Running comparative AI analysis on the full collection..."):
            try:
                from analysis_engine import analyze_papers

                analysis = analyze_papers(combined, api_key=api_key)
                st.session_state["rl_analysis"] = analysis
                st.session_state["rl_analysis_hash"] = collection_hash(combined)
            except Exception as exc:
                st.session_state.analysis_error = (
                    f"Extraction succeeded, but analysis failed: {exc}"
                )

    st.toast(f"Saved {len(combined)} papers.")
    st.rerun()
