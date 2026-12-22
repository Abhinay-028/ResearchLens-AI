import hashlib
import json

import streamlit as st


# =====================================
# COLLECTION VALIDATION
# =====================================

def collection_hash(papers):

    content = json.dumps(
        papers,
        sort_keys=True,
        ensure_ascii=False
    )

    return hashlib.sha256(
        content.encode("utf-8")
    ).hexdigest()


def navigate(page):

    st.session_state.current_page = page


# =====================================
# GET AI SIMILARITY SCORE
# =====================================

def get_similarity(papers, id_a, id_b):

    result = st.session_state.get("rl_analysis")

    if not result:
        return None

    if (
        st.session_state.get("rl_analysis_hash")
        != collection_hash(papers)
    ):
        return None

    labels = result.get("paper_ids", [])
    matrix = result.get("similarity_matrix", [])

    if id_a not in labels or id_b not in labels:
        return None

    try:

        index_a = labels.index(id_a)
        index_b = labels.index(id_b)

        return float(matrix[index_a][index_b])

    except (IndexError, TypeError, ValueError):

        return None


# =====================================
# SUPPORTING EVIDENCE
# =====================================

def show_evidence(paper, field):

    aliases = {
        "abstract": ["abstract"],
        "methodology": ["methodology", "methods"],
        "dataset": ["dataset", "datasets"],
        "results": ["results", "findings"],
        "conclusion": ["conclusion", "conclusions"],
        "limitations": ["limitations"]
    }

    field_names = aliases.get(field, [field])

    evidence = []

    for item in paper.get("evidence") or []:

        if not isinstance(item, dict):
            continue

        item_field = str(
            item.get("field")
            or item.get("section")
            or ""
        ).lower()

        if item_field in field_names:
            evidence.append(item)

    st.markdown("**Supporting evidence**")

    if not evidence:

        st.caption(
            "No verified supporting passage "
            "is available for this section."
        )

        return

    for item in evidence:

        page = item.get("page")

        passage = (
            item.get("text")
            or item.get("passage")
            or ""
        )

        if not passage:
            continue

        page_label = (
            f"Page {page}"
            if page is not None
            else "Page unavailable"
        )

        st.caption(
            f"{paper.get('paper_id', '')} · {page_label}"
        )

        st.write(passage)

        st.divider()


# =====================================
# DISPLAY PAPER FIELD
# =====================================

def show_field(paper, field):

    value = paper.get(field)

    if not value:

        st.caption(
            "Not available in the extracted record."
        )

    elif isinstance(value, list):

        for item in value:
            st.write(f"- {item}")

    else:

        st.write(value)

    st.divider()

    show_evidence(paper, field)


# =====================================
# MAIN COMPARISON PAGE
# =====================================

def render_comparison(papers):

    st.title("Compare research papers")

    st.caption(
        "Explore semantic relationships, compare "
        "research approaches and inspect supporting "
        "source evidence."
    )

    if len(papers) < 2:

        st.info(
            "Upload at least two research papers "
            "to start comparing."
        )

        st.button(
            "Upload papers",
            type="primary",
            on_click=navigate,
            args=("Upload papers",)
        )

        return

    # Paper selection

    st.subheader("Select papers")

    indexes = list(range(len(papers)))

    def paper_label(index):

        paper = papers[index]

        paper_id = paper.get(
            "paper_id", f"P{index + 1}"
        )

        title = paper.get(
            "title", "Untitled paper"
        )

        return f"{paper_id} — {title}"

    select_left, select_right = st.columns(2)

    with select_left:

        index_a = st.selectbox(
            "Paper A",
            indexes,
            index=0,
            format_func=paper_label,
            key="comparison_paper_a"
        )

    with select_right:

        index_b = st.selectbox(
            "Paper B",
            indexes,
            index=1,
            format_func=paper_label,
            key="comparison_paper_b"
        )

    if index_a == index_b:

        st.warning(
            "Please select two different research papers."
        )

        return

    paper_a = papers[index_a]
    paper_b = papers[index_b]

    id_a = paper_a.get(
        "paper_id", f"P{index_a + 1}"
    )

    id_b = paper_b.get(
        "paper_id", f"P{index_b + 1}"
    )

    # Semantic similarity section

    st.divider()

    st.subheader("Semantic relationship")

    score = get_similarity(
        papers,
        id_a,
        id_b
    )

    with st.container(border=True):

        if score is not None:

            left, right = st.columns([1, 3])

            with left:

                st.metric(
                    "Cosine similarity",
                    f"{score:.2f}"
                )

            with right:

                st.markdown(
                    "**Semantic similarity**"
                )

                progress_value = max(
                    0.0,
                    min(1.0, (score + 1) / 2)
                )

                st.progress(progress_value)

                st.caption(
                    "Scale: -1 to +1. "
                    "Higher values indicate greater "
                    "semantic similarity."
                )

            st.caption(
                "This score measures similarity in meaning. "
                "It does not measure research quality, "
                "accuracy or plagiarism."
            )

        else:

            st.info(
                "Semantic similarity is not available "
                "for the current collection yet."
            )

            st.button(
                "Go to AI Analysis",
                type="primary",
                on_click=navigate,
                args=("Dashboard",)
            )

    # Paper overview cards

    st.subheader("Selected research papers")

    col_a, col_b = st.columns(2, gap="large")

    with col_a:

        with st.container(border=True):

            st.caption(f"RESEARCH PAPER · {id_a}")

            st.markdown(
                f"### {paper_a.get('title', 'Untitled')}"
            )

            st.caption(
                f"{paper_a.get('page_count', 0)} pages · "
                f"{len(paper_a.get('evidence') or [])} "
                "supporting passages"
            )

    with col_b:

        with st.container(border=True):

            st.caption(f"RESEARCH PAPER · {id_b}")

            st.markdown(
                f"### {paper_b.get('title', 'Untitled')}"
            )

            st.caption(
                f"{paper_b.get('page_count', 0)} pages · "
                f"{len(paper_b.get('evidence') or [])} "
                "supporting passages"
            )

    # Side-by-side comparison

    st.divider()

    st.subheader("Detailed comparison")

    st.caption(
        "Expand a section to compare the extracted "
        "information and its supporting passages."
    )

    fields = [

        ("Abstract", "abstract"),

        ("Methodology", "methodology"),

        ("Dataset", "dataset"),

        ("Results and findings", "results"),

        ("Conclusion", "conclusion"),

        ("Research limitations", "limitations")
    ]

    for label, field in fields:

        with st.expander(
            label,
            expanded=(field == "methodology")
        ):

            first, second = st.columns(
                2,
                gap="large"
            )

            with first:

                st.markdown(f"**Paper {id_a}**")

                show_field(paper_a, field)

            with second:

                st.markdown(f"**Paper {id_b}**")

                show_field(paper_b, field)

    st.divider()

    st.caption(
        f"Comparing {id_a} and {id_b} from a collection "
        f"of {len(papers)} uploaded papers. "
        "Missing extracted information does not prove "
        "that an aspect is absent from a paper."
    )