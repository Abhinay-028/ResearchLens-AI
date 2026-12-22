import hashlib
import json
import html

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
# EVIDENCE DISPLAY
# =====================================

def render_evidence(items, result):

    evidence_map = result.get("evidence", {})

    valid_items = []

    for item in items or []:

        if isinstance(item, str):

            item = evidence_map.get(item)

        if isinstance(item, dict):

            valid_items.append(item)

    if not valid_items:

        st.info(
            "No supporting passages are available."
        )

        return

    for item in valid_items:

        paper = item.get("paper_id", "Unknown paper")

        page = item.get("page")

        section = item.get("section") or item.get(
            "field", ""
        )

        source_type = item.get("source_type", "")

        passage = (
            item.get("text")
            or item.get("passage")
            or ""
        )

        with st.container(border=True):

            label = str(paper)

            if page is not None:
                label += f" · Page {page}"

            if section:
                label += f" · {section}"

            st.markdown(f"**{label}**")

            if source_type == "extracted_summary":

                st.caption(
                    "Extracted summary — not a verified "
                    "verbatim PDF quotation."
                )

            elif page is not None:

                st.caption("Page-linked supporting passage")

            else:

                st.caption("Source page unavailable")

            st.write(
                passage or "Passage unavailable"
            )


# =====================================
# RESEARCH GAP CARDS
# =====================================

def render_gaps(result, papers):

    gaps = result.get("gaps", [])

    st.subheader("Potential research directions")

    st.caption(
        "Generated from limitations and underrepresented "
        "aspects within the supplied research collection."
    )

    if not gaps:

        st.info(
            "The current analysis did not identify "
            "any potential research gaps."
        )

        return

    for index, gap in enumerate(gaps, start=1):

        with st.container(border=True):

            st.caption(
                f"RESEARCH GAP {index}"
            )

            st.markdown(
                f"### {gap.get('title', 'Potential gap')}"
            )

            st.write(
                gap.get(
                    "explanation",
                    "No explanation available."
                )
            )

            supporting_papers = (
                gap.get("supporting_papers") or []
            )

            a, b = st.columns(2)

            a.metric(
                "Supporting papers",
                len(set(supporting_papers))
            )

            b.metric(
                "Collection size",
                gap.get("papers_analyzed", len(papers))
            )

            if supporting_papers:

                st.caption(
                    "Supporting paper IDs: "
                    + ", ".join(supporting_papers)
                )

            st.markdown(
                "**Suggested research question**"
            )

            st.info(
                gap.get("research_question")
                or "No research question generated."
            )

            evidence_items = (
                gap.get("evidence")
                or gap.get("evidence_ids")
                or []
            )

            with st.expander("View supporting evidence"):

                render_evidence(
                    evidence_items,
                    result
                )

            st.markdown(
                "**Collection limitations**"
            )

            st.caption(
                gap.get("collection_limitations")
                or "Limited to the supplied papers."
            )

            st.warning(
                "Potential research gap, not a "
                "scientifically validated discovery."
            )


# =====================================
# NORMALIZE COVERAGE STATUS
# =====================================

def normalize_status(status):

    value = str(
        status or ""
    ).strip().lower()

    value = value.replace("_", " ")
    value = value.replace("-", " ")

    if value == "reported":
        return "Reported"

    if value == "not addressed":
        return "Not Addressed"

    return "Unclear"


# =====================================
# COVERAGE MATRIX
# =====================================

def render_coverage_matrix(result, papers):

    st.subheader("Research coverage matrix")

    st.caption(
        "Explore how individual research aspects are "
        "addressed across the supplied papers."
    )

    aspects = result.get("aspects", [])

    if not aspects:

        st.info(
            "Coverage information is unavailable "
            "for this analysis."
        )

        return

    paper_ids = result.get("paper_ids") or [

        paper.get("paper_id", f"P{index + 1}")

        for index, paper in enumerate(papers)
    ]

    # Color definitions

    colors = {
        "Reported": {
            "background": "#DCFCE7",
            "text": "#166534"
        },

        "Not Addressed": {
            "background": "#FEE2E2",
            "text": "#991B1B"
        },

        "Unclear": {
            "background": "#FEF3C7",
            "text": "#92400E"
        }
    }

    # Matrix legend

    st.html("""
    <div style="
        display:flex;
        gap:12px;
        flex-wrap:wrap;
        margin:15px 0 25px;
    ">

        <span style="
            background:#DCFCE7;
            color:#166534;
            padding:8px 14px;
            border-radius:8px;
            font-weight:600;
        ">Reported</span>

        <span style="
            background:#FEE2E2;
            color:#991B1B;
            padding:8px 14px;
            border-radius:8px;
            font-weight:600;
        ">Not Addressed</span>

        <span style="
            background:#FEF3C7;
            color:#92400E;
            padding:8px 14px;
            border-radius:8px;
            font-weight:600;
        ">Unclear</span>

    </div>
    """)

    # Generate matrix as HTML

    table = """
    <div style="
        overflow-x:auto;
        background:white;
        border:1px solid #E5E7F1;
        border-radius:16px;
        padding:15px;
    ">

    <table style="
        width:100%;
        border-collapse:separate;
        border-spacing:5px;
        text-align:center;
        font-size:14px;
    ">

    <thead>
    <tr>

    <th style="
        background:#171C38;
        color:white;
        padding:14px;
        border-radius:6px;
        text-align:left;
    ">Research aspect</th>
    """

    for paper_id in paper_ids:

        safe_id = html.escape(str(paper_id))

        table += f"""
        <th style="
            background:#171C38;
            color:white;
            padding:14px;
            border-radius:6px;
        ">{safe_id}</th>
        """

    table += "</tr></thead><tbody>"

    reported_count = 0
    not_addressed_count = 0
    unclear_count = 0

    for aspect in aspects:

        aspect_name = html.escape(
            str(aspect.get("aspect", "Unknown aspect"))
        )

        coverage = aspect.get("coverage") or []

        coverage_map = {

            item.get("paper_id"): item

            for item in coverage

            if isinstance(item, dict)
        }

        table += f"""
        <tr>

        <td style="
            text-align:left;
            background:#F4F5FA;
            color:#19213D;
            padding:15px;
            border-radius:6px;
            font-weight:600;
        ">{aspect_name}</td>
        """

        for paper_id in paper_ids:

            item = coverage_map.get(paper_id, {})

            status = normalize_status(
                item.get("status")
            )

            if status == "Reported":
                reported_count += 1

            elif status == "Not Addressed":
                not_addressed_count += 1

            else:
                unclear_count += 1

            color = colors[status]

            table += f"""
            <td style="
                background:{color['background']};
                color:{color['text']};
                padding:16px;
                border-radius:6px;
                font-weight:600;
                min-width:105px;
            ">{status}</td>
            """

        table += "</tr>"

    table += "</tbody></table></div>"

    st.html(table)

    # Coverage statistics

    a, b, c = st.columns(3)

    a.metric(
        "Reported assessments",
        reported_count
    )

    b.metric(
        "Not addressed assessments",
        not_addressed_count
    )

    c.metric(
        "Unclear assessments",
        unclear_count
    )

    st.markdown("**Understanding the classifications**")

    st.markdown("""
    - **Reported:** Supporting information indicates
      that the research aspect is addressed.

    - **Not Addressed:** Evidence explicitly indicates
      that the aspect was not addressed.

    - **Unclear:** There is insufficient or unavailable
      information to determine coverage.
    """)

    st.divider()

    # Expandable assessment details

    st.subheader("Coverage evidence")

    for aspect in aspects:

        name = aspect.get(
            "aspect", "Research aspect"
        )

        with st.expander(name):

            st.caption(
                f"Collection size: "
                f"{aspect.get('papers_analyzed', len(papers))}"
                " papers"
            )

            st.caption(
                aspect.get("collection_limitations")
                or "Based only on the supplied collection."
            )

            coverage = aspect.get("coverage") or []

            for assessment in coverage:

                if not isinstance(assessment, dict):
                    continue

                st.markdown(
                    f"**{assessment.get('paper_id', '')} — "
                    f"{normalize_status(assessment.get('status'))}**"
                )

                st.write(
                    assessment.get("reason")
                    or "No additional explanation available."
                )

                items = (
                    assessment.get("evidence")
                    or assessment.get("evidence_ids")
                    or []
                )

                if items:

                    render_evidence(items, result)

                st.divider()


# =====================================
# MAIN GAP ANALYSIS PAGE
# =====================================

def render_gap_analysis(papers):

    st.title("Research gap intelligence")

    st.caption(
        "Explore potential research directions and "
        "underrepresented aspects within your collection."
    )

    if len(papers) < 2:

        st.info(
            "Upload at least two research papers "
            "to begin comparative gap analysis."
        )

        return

    result = st.session_state.get("rl_analysis")

    valid_analysis = (

        result is not None

        and st.session_state.get("rl_analysis_hash")
        == collection_hash(papers)

    )

    if not valid_analysis:

        st.info(
            "Run AI Analysis from the dashboard "
            "to generate research gaps and "
            "the coverage matrix."
        )

        st.button(
            "Go to AI Analysis",
            type="primary",
            on_click=navigate,
            args=("Dashboard",)
        )

        return

    # Scope of research

    st.info(
        f"Analysis is scoped to {len(papers)} uploaded "
        "papers. Suggested gaps are not scientifically "
        "validated discoveries."
    )

    # Summary cards

    a, b, c = st.columns(3)

    a.metric(
        "Papers analyzed",
        result.get("papers_analyzed", len(papers))
    )

    b.metric(
        "Potential gaps",
        len(result.get("gaps") or [])
    )

    c.metric(
        "Coverage aspects",
        len(result.get("aspects") or [])
    )

    st.caption(
        "Analysis mode: "
        + str(result.get("analysis_mode", "Unknown"))
    )

    if result.get("warning"):

        st.warning(result["warning"])

    # Navigation tabs

    gaps_tab, coverage_tab = st.tabs([

        "Research gaps",

        "Coverage matrix"

    ])

    with gaps_tab:

        render_gaps(result, papers)

    with coverage_tab:

        render_coverage_matrix(result, papers)