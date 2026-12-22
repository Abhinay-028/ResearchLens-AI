import streamlit as st

SECTION_COLORS = {
    "abstract": "gray",
    "methodology": "blue",
    "methods": "blue",
    "dataset": "primary",
    "results": "green",
    "conclusion": "violet",
    "limitations": "orange",
    "discussion": "violet",
}


def _semantic_score(paper_a: dict, paper_b: dict):
    """Return a 0–1 cosine score when semantic.semantic_similarity is available."""
    try:
        from semantic import semantic_similarity
    except ImportError:
        return None
    try:
        score = semantic_similarity(paper_a, paper_b)
    except Exception:
        return None
    if isinstance(score, (int, float)) and 0 <= float(score) <= 1:
        return float(score)
    return None


def _paper_label(paper: dict) -> str:
    return f"{paper.get('paper_id', 'P?')} — {paper.get('title', 'Untitled')}"


def _markdown_report(paper_a: dict, paper_b: dict, score) -> str:
    score_line = (
        "Not computed. Connect semantic.semantic_similarity(paper_a, paper_b)."
        if score is None
        else f"{round(score * 100)}%"
    )

    def block(paper: dict) -> str:
        limitations = paper.get("limitations") or []
        limitation_lines = "\n".join(f"- {item}" for item in limitations) or "- None recorded"
        evidence_lines = []
        for item in paper.get("evidence") or []:
            section = item.get("section", "Section")
            page = item.get("page", "?")
            text = item.get("text", "")
            evidence_lines.append(f"- [{section}, p. {page}] {text}")
        evidence = "\n".join(evidence_lines) or "- None recorded"
        return (
            f"## {paper.get('paper_id', 'P?')}: {paper.get('title', 'Untitled')}\n"
            f"**Abstract:** {paper.get('abstract') or 'Not recorded'}\n\n"
            f"**Methodology:** {paper.get('methodology') or 'Not recorded'}\n\n"
            f"**Dataset:** {paper.get('dataset') or 'Not recorded'}\n\n"
            f"**Results:** {paper.get('results') or 'Not recorded'}\n\n"
            f"**Conclusion:** {paper.get('conclusion') or 'Not recorded'}\n\n"
            f"**Limitations:**\n{limitation_lines}\n\n"
            f"**Evidence:**\n{evidence}\n"
        )

    same_dataset = paper_a.get("dataset") == paper_b.get("dataset")
    same_method = paper_a.get("methodology") == paper_b.get("methodology")
    return (
        "# ResearchLens AI — comparison report\n\n"
        f"**Papers:** {paper_a.get('paper_id', 'P?')} vs {paper_b.get('paper_id', 'P?')}\n\n"
        f"**Dataset:** {'Match' if same_dataset else 'Differ'} "
        f"({paper_a.get('dataset') or 'Not recorded'} vs {paper_b.get('dataset') or 'Not recorded'})\n\n"
        f"**Methodology:** {'Match' if same_method else 'Differ'} "
        f"({paper_a.get('methodology') or 'Not recorded'} vs {paper_b.get('methodology') or 'Not recorded'})\n\n"
        f"**Semantic similarity:** {score_line}\n\n"
        f"{block(paper_a)}\n"
        f"{block(paper_b)}\n"
        "---\n"
        "Observations in this report are limited to the uploaded collection.\n"
    )


def _render_paper(paper: dict, card_key: str) -> None:
    with st.card(
        str(paper.get("paper_id", "Paper")),
        caption=paper.get("title") or "Untitled",
        icon=":material/article:",
        key=card_key,
        height="stretch",
    ):
        sections = [
            ("Abstract", paper.get("abstract")),
            ("Methodology", paper.get("methodology")),
            ("Dataset", paper.get("dataset")),
            ("Results", paper.get("results")),
            ("Conclusion", paper.get("conclusion")),
        ]
        for label, value in sections:
            st.markdown(f"**{label}**")
            st.write(value or "Not recorded.")

        st.markdown("**Limitations**")
        limitations = paper.get("limitations") or []
        if limitations:
            st.markdown("\n".join(f"- {item}" for item in limitations))
        else:
            st.write("Not recorded.")

        st.markdown("**Evidence**")
        evidence = paper.get("evidence") or []
        if not evidence:
            st.write("Not recorded.")
            return
        for item in evidence:
            section = str(item.get("section") or "Section")
            page = item.get("page", "?")
            color = SECTION_COLORS.get(section.strip().lower(), "gray")
            st.badge(f"{section}, p. {page}", color=color, icon=":material/bookmark:")
            st.write(item.get("text") or "Empty passage.")


def render_comparison(papers: list) -> None:
    st.title("Compare papers", icon=":material/compare_arrows:")
    st.caption("Field-level differences, cited evidence, and a slot for the semantic score.")

    if len(papers) < 2:
        st.warning(
            "Add at least two papers to data/papers.json before comparing.",
            icon=":material/warning:",
        )
        return

    catalog = {_paper_label(paper): paper for paper in papers}
    labels = list(catalog)
    left, right = st.columns(2, vertical_alignment="bottom")
    left_key = left.selectbox("Paper A", labels, index=0, key="paper_a_choice")
    right_key = right.selectbox(
        "Paper B",
        labels,
        index=1 if len(labels) > 1 else 0,
        key="paper_b_choice",
    )
    paper_a = catalog[left_key]
    paper_b = catalog[right_key]

    if paper_a.get("paper_id") == paper_b.get("paper_id"):
        st.warning("Paper A and paper B are the same record.", icon=":material/warning:")

    same_dataset = paper_a.get("dataset") == paper_b.get("dataset")
    same_method = paper_a.get("methodology") == paper_b.get("methodology")
    score = _semantic_score(paper_a, paper_b)

    with st.container(horizontal=True, vertical_alignment="center"):
        st.badge(
            "Datasets match" if same_dataset else "Datasets differ",
            icon=":material/check:" if same_dataset else ":material/difference:",
            color="green" if same_dataset else "orange",
        )
        st.badge(
            "Methods match" if same_method else "Methods differ",
            icon=":material/check:" if same_method else ":material/difference:",
            color="green" if same_method else "orange",
        )
        if score is None:
            st.badge(
                "Semantic similarity pending",
                icon=":material/hourglass_empty:",
                color="gray",
                help="Placeholder for sentence-transformer cosine similarity. Implement semantic.semantic_similarity(paper_a, paper_b) to return a score from 0 to 1.",
            )
        else:
            st.badge(
                f"Semantic similarity {round(score * 100)}%",
                icon=":material/join_inner:",
                color="blue",
                help="Cosine similarity from sentence transformers, scaled to a percentage.",
            )

    st.caption(
        f"Dataset: {paper_a.get('dataset') or 'Not recorded'} vs {paper_b.get('dataset') or 'Not recorded'}"
        f" · Method: {paper_a.get('methodology') or 'Not recorded'} vs {paper_b.get('methodology') or 'Not recorded'}"
    )

    col_a, col_b = st.columns(2, gap="medium")
    with col_a:
        _render_paper(paper_a, "paper_a")
    with col_b:
        _render_paper(paper_b, "paper_b")

    st.download_button(
        "Download comparison report",
        data=_markdown_report(paper_a, paper_b, score),
        file_name=f"ResearchLens_{paper_a.get('paper_id', 'A')}_vs_{paper_b.get('paper_id', 'B')}.md",
        mime="text/markdown",
        icon=":material/download:",
        type="primary",
        key="download_report",
    )
