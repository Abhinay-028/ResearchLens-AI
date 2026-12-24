import json
import os

import streamlit as st

from extractor import convert_extracted_file, export_papers_json
from frontend.data_store import (
    ROOT,
    clear_papers,
    collection_hash,
    navigate,
    save_papers,
)

EXTRACTED_SOURCE = ROOT / "output" / "extracted_papers.json"
SAMPLE_SOURCE = ROOT / "sample_papers.json"


def _unique(papers: list, key: str) -> set:
    return {
        str(paper.get(key, "")).strip()
        for paper in papers
        if str(paper.get(key, "")).strip()
    }


def _run_analysis(papers: list) -> bool:
    api_key = (
        st.session_state.get("gemini_api_key") or os.getenv("GEMINI_API_KEY") or None
    )
    with st.spinner("Analyzing papers (similarity, gaps, coverage matrix)..."):
        try:
            from analysis_engine import analyze_papers

            result = analyze_papers(papers, api_key=api_key)
        except Exception as exc:
            st.error(f"Analysis failed: {exc}", icon=":material/error:")
            return False

    st.session_state["rl_analysis"] = result
    st.session_state["rl_analysis_hash"] = collection_hash(papers)
    return True


def _load_extracted_demo() -> None:
    papers = convert_extracted_file(EXTRACTED_SOURCE, None)
    save_papers(papers)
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
    n = len(papers)
    result = st.session_state.get("rl_analysis")
    ready = bool(
        n
        and result
        and st.session_state.get("rl_analysis_hash") == collection_hash(papers)
    )
    evidence = sum(len(p.get("evidence") or []) for p in papers)
    cols = st.columns(4)
    for col, label, value in zip(
        cols,
        ("Papers", "Datasets", "Methods", "Evidence passages"),
        (
            n,
            len(_unique(papers, "dataset")),
            len(_unique(papers, "methodology")),
            evidence,
        ),
    ):
        col.metric(label, value)

    with st.container(key="panel_summary"):
        if ready:
            count = len(result.get("gaps") or [])
            st.subheader(
                f"{count} potential gap{'s' if count!=1 else ''} in your collection"
            )
            st.write(
                "Explore the findings and check the passages behind each suggestion."
            )
            st.button(
                "View research gaps",
                type="primary",
                on_click=navigate,
                args=("Gap analysis",),
                icon=":material/travel_explore:",
            )
        elif n >= 2:
            st.subheader("Ready to compare your papers")
            st.write(
                "Find recurring limitations, compare abstracts, and see which topics each study covers."
            )
            if st.button(
                "Run analysis", type="primary", icon=":material/auto_awesome:"
            ):
                if _run_analysis(papers):
                    st.rerun()
        else:
            st.subheader("Add another paper" if n else "Start a collection")
            st.write(
                "Choose at least two PDFs to compare methods and identify research gaps."
            )
            st.button(
                "Upload papers",
                type="primary",
                on_click=navigate,
                args=("Upload papers",),
                icon=":material/upload:",
            )

    if ready:
        st.caption(
            f"Analysis · {result.get('model_used','')} · {len(result.get('aspects') or [])} coverage topics"
        )
        if result.get("warning"):
            st.caption(
                "Using local analysis. Add a Gemini key in settings for AI synthesis."
                if result.get("analysis_mode") == "local_fallback"
                else result["warning"]
            )
        if result.get("similarities") or result.get("differences"):
            with st.expander("Similarities and differences"):
                for item in (result.get("similarities") or []) + (
                    result.get("differences") or []
                ):
                    st.write(
                        item.get("text", "") if isinstance(item, dict) else str(item)
                    )

    with st.expander("Analysis settings"):
        st.caption(
            "Leave the key blank for local analysis unless GEMINI_API_KEY is set. With a key, document content may be sent to Gemini."
        )
        st.text_input(
            "Gemini API key",
            type="password",
            key="api_widget",
            value=st.session_state.get("gemini_api_key", ""),
        )
        st.session_state.gemini_api_key = st.session_state.api_widget
        if ready and st.button("Run again"):
            if _run_analysis(papers):
                st.rerun()

    with st.container(key="panel_collection"):
        a, b = st.columns([3, 1])
        a.subheader("Your papers")
        b.button(
            "Add PDFs",
            icon=":material/add:",
            on_click=navigate,
            args=("Upload papers",),
            width="stretch",
        )
        if papers:
            import pandas as pd

            frame = pd.DataFrame(
                [
                    {
                        "ID": paper.get("paper_id", ""),
                        "Title": paper.get("title", ""),
                        "Methodology": paper.get("methodology", ""),
                        "Dataset": paper.get("dataset", ""),
                        "Results": paper.get("results", ""),
                        "Limitations": (
                            "; ".join(paper.get("limitations") or [])
                            if isinstance(paper.get("limitations"), list)
                            else str(paper.get("limitations") or "")
                        ),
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
                    "Methodology": st.column_config.TextColumn(
                        "Methodology", width="medium"
                    ),
                    "Dataset": st.column_config.TextColumn("Dataset", width="medium"),
                    "Results": st.column_config.TextColumn("Results", width="medium"),
                    "Limitations": st.column_config.TextColumn(
                        "Limitations", width="large"
                    ),
                },
            )
            ex1, ex2, ex3 = st.columns(3)
            ex1.download_button(
                "Export papers",
                data=export_papers_json(papers),
                file_name="papers.json",
                mime="application/json",
                width="stretch",
            )
            ex2.download_button(
                "Export analysis",
                data=(
                    json.dumps(result, indent=2, ensure_ascii=False) if ready else "{}"
                ),
                file_name="analysis_result.json",
                mime="application/json",
                disabled=not ready,
                width="stretch",
            )
            if ex3.button(
                "Clear collection",
                icon=":material/delete:",
                width="stretch",
            ):
                clear_papers()
                st.toast("Cleared collection.")
                st.rerun()
        else:
            st.caption(
                "Your collection is empty. Uploaded papers stay private to your session."
            )

        st.session_state.setdefault("rl_import_version", 0)
        with st.expander("Import saved collection (papers.json)"):
            st.caption(
                "Load a previously exported papers.json file from your computer into this session."
            )
            uploaded_json = st.file_uploader(
                "Choose papers.json",
                type=["json"],
                key=f"import_papers_{st.session_state['rl_import_version']}",
                label_visibility="collapsed",
            )
            if uploaded_json is not None:
                try:
                    loaded = json.loads(uploaded_json.getvalue().decode("utf-8"))
                except (UnicodeDecodeError, json.JSONDecodeError):
                    st.error(
                        "Could not parse that file as valid UTF-8 JSON.",
                        icon=":material/error:",
                    )
                else:
                    if not isinstance(loaded, list) or not all(
                        isinstance(item, dict) for item in loaded
                    ):
                        st.error(
                            "papers.json must contain a list of paper objects.",
                            icon=":material/error:",
                        )
                    else:
                        save_papers(loaded)
                        st.session_state.pop("rl_analysis", None)
                        st.session_state.pop("rl_analysis_hash", None)
                        st.session_state["rl_import_version"] += 1
                        st.toast(f"Imported {len(loaded)} paper(s) into this session.")
                        st.rerun()

    if EXTRACTED_SOURCE.exists() or SAMPLE_SOURCE.exists():
        with st.expander("Example collections"):
            st.caption(
                "Loading an example replaces the papers in your current session. Export your collection first if you want to keep it."
            )
            confirm = (
                st.checkbox("Replace my current collection", value=False)
                if papers
                else True
            )
            a, b = st.columns(2)
            if SAMPLE_SOURCE.exists() and a.button(
                "Plant disease · 3 papers", disabled=not confirm, width="stretch"
            ):
                _load_sample_demo()
                st.rerun()
            if EXTRACTED_SOURCE.exists() and b.button(
                "Extracted PDFs · 2 papers", disabled=not confirm, width="stretch"
            ):
                _load_extracted_demo()
                st.rerun()
