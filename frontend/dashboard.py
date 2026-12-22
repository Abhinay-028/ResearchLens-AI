import pandas as pd
import streamlit as st


def _unique(papers: list, key: str) -> set:
    return {
        str(paper.get(key, "")).strip()
        for paper in papers
        if str(paper.get(key, "")).strip()
    }


def render_dashboard(papers: list) -> None:
    st.title("Collection overview", icon=":material/dashboard:")
    st.caption(
        "Counts and the table below are computed only from the papers stored in this workspace."
    )

    evidence_count = sum(len(paper.get("evidence") or []) for paper in papers)
    kpis = [
        (
            "kpi_papers",
            "Papers analyzed",
            len(papers),
            ":material/article:",
            "Paper records currently stored in data/papers.json.",
        ),
        (
            "kpi_datasets",
            "Unique datasets",
            len(_unique(papers, "dataset")),
            ":material/dataset:",
            "Distinct dataset names in the uploaded collection.",
        ),
        (
            "kpi_methods",
            "Unique methods",
            len(_unique(papers, "methodology")),
            ":material/account_tree:",
            "Distinct methodology names in the uploaded collection.",
        ),
        (
            "kpi_evidence",
            "Evidence passages",
            evidence_count,
            ":material/format_quote:",
            "Quoted passages with a section and page citation.",
        ),
    ]

    with st.grid(4, min_column_width=200, gap="medium"):
        for key, label, value, icon, help_text in kpis:
            with st.container(key=key, height="stretch"):
                st.metric(
                    label,
                    value,
                    icon=icon,
                    help=help_text,
                    border=True,
                    height="stretch",
                )

    st.space("small")
    with st.card("Uploaded collection", icon=":material/table:"):
        if not papers:
            st.info(
                "No papers in data/papers.json yet. Upload PDFs and run extraction.",
                icon=":material/info:",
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
                    "Limitations": "; ".join(paper.get("limitations") or []),
                }
                for paper in papers
            ]
        )
        st.dataframe(
            frame,
            hide_index=True,
            column_config={
                "ID": st.column_config.TextColumn("ID", width="small"),
                "Title": st.column_config.TextColumn("Title", width="large"),
                "Methodology": st.column_config.TextColumn("Methodology", width="medium"),
                "Dataset": st.column_config.TextColumn("Dataset", width="medium"),
                "Results": st.column_config.TextColumn("Results", width="medium"),
                "Limitations": st.column_config.TextColumn("Limitations", width="large"),
            },
            alt="Uploaded papers with methodology, dataset, results, and limitations",
        )
