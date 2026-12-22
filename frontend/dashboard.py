import json
import os

import pandas as pd
import streamlit as st

from analysis_engine import analyze_papers
from extractor import convert_extracted_file, export_papers_json
from frontend.data_store import ROOT, collection_hash, navigate, save_papers

EXTRACTED_SOURCE = ROOT / "output" / "extracted_papers.json"
SAMPLE_SOURCE = ROOT / "sample_papers.json"


def _unique(papers: list, key: str) -> set:
    return {
        str(paper.get(key, "")).strip()
        for paper in papers
        if str(paper.get(key, "")).strip()
    }


def _run_analysis(papers: list) -> None:
    api_key = (
        st.session_state.get("gemini_api_key")
        or os.getenv("GEMINI_API_KEY")
        or None
    )
    with st.spinner("Analyzing papers (similarity, gaps, coverage matrix)..."):
        try:
            result = analyze_papers(papers, api_key=api_key)
        except Exception as exc:
            st.error(f"Analysis failed: {exc}", icon=":material/error:")
            return

    st.session_state["rl_analysis"] = result
    st.session_state["rl_analysis_hash"] = collection_hash(papers)
    st.toast(
        f"Analysis complete ({result.get('analysis_mode', 'unknown')} mode).",
        icon=":material/check_circle:",
    )


def _load_extracted_demo() -> None:
    papers = convert_extracted_file(EXTRACTED_SOURCE, ROOT / "data" / "papers.json")
    st.session_state.pop("rl_analysis", None)
    st.session_state.pop("rl_analysis_hash", None)
    st.toast(f"Loaded {len(papers)} extracted ResearchGate papers.")


def _load_sample_demo() -> None:
    papers = json.loads(SAMPLE_SOURCE.read_text(encoding="utf-8"))
    save_papers(papers)
    st.session_state.pop("rl_analysis", None)
    st.session_state.pop("rl_analysis_hash", None)
    st.toast(f"Loaded {len(papers)} sample papers.")


def render_dashboard(papers: list) -> None:
    st.title("Collection overview")
    st.caption(
        "Counts, analysis, and the table below are computed only from the papers stored in this workspace."
    )

    evidence_count = sum(len(paper.get("evidence") or []) for paper in papers)
    kpis = [
        (
            "Papers analyzed",
            len(papers),
            "Paper records currently stored in data/papers.json.",
        ),
        (
            "Unique datasets",
            len(_unique(papers, "dataset")),
            "Distinct dataset descriptions in the uploaded collection.",
        ),
        (
            "Unique methods",
            len(_unique(papers, "methodology")),
            "Distinct methodology descriptions in the uploaded collection.",
        ),
        (
            "Evidence passages",
            evidence_count,
            "Quoted passages with a section and page citation.",
        ),
    ]

    cols = st.columns(4, gap="medium")
    for col, (label, value, help_text) in zip(cols, kpis):
        with col:
            st.metric(label, value, help=help_text, border=True)

    st.divider()

    # AI Analysis control card
    with st.container(border=True):
        st.subheader("AI analysis")

        current_hash = collection_hash(papers) if papers else ""
        result = st.session_state.get("rl_analysis")
        has_valid_analysis = (
            bool(papers)
            and result is not None
            and st.session_state.get("rl_analysis_hash") == current_hash
        )

        with st.expander("Optional: Gemini API key"):
            st.caption(
                "Leave blank to run offline local analysis (TF-IDF / embeddings). "
                "Keys entered here stay in memory for this session only."
            )
            st.text_input(
                "GEMINI_API_KEY",
                type="password",
                key="gemini_api_key",
                placeholder="Paste key or set GEMINI_API_KEY env var",
            )

        btn_run, btn_compare, btn_gaps = st.columns([2, 1, 1])

        with btn_run:
            run_clicked = st.button(
                "Run AI Analysis",
                type="primary",
                disabled=len(papers) < 2,
                width="stretch",
                key="dashboard_run_analysis",
            )

        with btn_compare:
            st.button(
                "Compare papers",
                disabled=not has_valid_analysis,
                width="stretch",
                on_click=navigate,
                args=("Compare papers",),
                key="dashboard_go_compare",
            )

        with btn_gaps:
            st.button(
                "Research gaps",
                disabled=not has_valid_analysis,
                width="stretch",
                on_click=navigate,
                args=("Gap analysis",),
                key="dashboard_go_gaps",
            )

        if run_clicked:
            _run_analysis(papers)
            st.rerun()

        if len(papers) < 2:
            st.info(
                "Load at least two papers to run comparative similarity and gap analysis."
            )
        elif has_valid_analysis:
            mode = result.get("analysis_mode", "unknown")
            model_used = result.get("model_used", "")
            st.success(
                f"Analysis ready — mode: **{mode}** (`{model_used}`) · "
                f"{len(result.get('gaps') or [])} potential gap(s) · "
                f"{len(result.get('aspects') or [])} coverage aspect(s)."
            )
            if result.get("warning"):
                st.caption(result["warning"])
        else:
            st.info(
                "Click **Run AI Analysis** to generate similarity scores, research gaps, "
                "and the coverage matrix for the current collection."
            )

        # Quick dataset loaders for demos/testing
        if EXTRACTED_SOURCE.exists() or SAMPLE_SOURCE.exists():
            st.caption("Quick-load built-in datasets (overwrites data/papers.json):")
            d_cols = st.columns(2)
            if EXTRACTED_SOURCE.exists():
                with d_cols[0]:
                    if st.button(
                        "Load extracted PDFs (2 ResearchGate papers)",
                        width="stretch",
                        key="load_extracted_demo",
                    ):
                        _load_extracted_demo()
                        st.rerun()
            if SAMPLE_SOURCE.exists():
                with d_cols[1]:
                    if st.button(
                        "Load sample papers (3 Plant Disease papers)",
                        width="stretch",
                        key="load_sample_demo",
                    ):
                        _load_sample_demo()
                        st.rerun()

        if papers or has_valid_analysis:
            ex1, ex2 = st.columns(2)
            with ex1:
                st.download_button(
                    "Download papers.json",
                    data=export_papers_json(papers),
                    file_name="papers.json",
                    mime="application/json",
                    disabled=not papers,
                    width="stretch",
                    key="dashboard_export_papers",
                )
            with ex2:
                st.download_button(
                    "Download analysis.json",
                    data=json.dumps(result, indent=2, ensure_ascii=False) + "\n"
                    if has_valid_analysis
                    else "{}",
                    file_name="analysis_result.json",
                    mime="application/json",
                    disabled=not has_valid_analysis,
                    width="stretch",
                    key="dashboard_export_analysis",
                )

    # Collection table
    with st.container(border=True):
        st.subheader("Uploaded collection")
        if not papers:
            st.info(
                "No papers in data/papers.json yet. Upload PDFs or quick-load a built-in dataset above."
            )
            return

        frame = pd.DataFrame(
            [
                {
                    "ID": paper.get("paper_id", ""),
                    "Title": paper.get("title", ""),
                    "Methodology": paper.get("methodology", ""),
                    "Dataset": paper.get("dataset", ""),
                    "Results": paper.get("results", ""),
                    "Limitations": "; ".join(paper.get("limitations") or [])
                    if isinstance(paper.get("limitations"), list)
                    else str(paper.get("limitations") or ""),
                }
                for paper in papers
            ]
        )
        st.dataframe(
            frame,
            hide_index=True,
            width="stretch",
            column_config={
                "ID": st.column_config.TextColumn("ID", width="small"),
                "Title": st.column_config.TextColumn("Title", width="large"),
                "Methodology": st.column_config.TextColumn("Methodology", width="medium"),
                "Dataset": st.column_config.TextColumn("Dataset", width="medium"),
                "Results": st.column_config.TextColumn("Results", width="medium"),
                "Limitations": st.column_config.TextColumn("Limitations", width="large"),
            },
        )
