from collections import Counter

import pandas as pd
import plotly.express as px
import streamlit as st


def _bar(frame: pd.DataFrame, category: str, color: str):
    figure = px.bar(
        frame,
        x="Paper count",
        y=category,
        orientation="h",
        text="Paper count",
    )
    figure.update_traces(
        marker_color=color,
        textposition="inside",
        textfont_color="#F7F9FC",
        cliponaxis=False,
    )
    figure.update_layout(
        height=340,
        margin=dict(l=8, r=16, t=8, b=8),
        xaxis_title="Papers",
        yaxis_title=None,
        yaxis=dict(automargin=True, categoryorder="total ascending"),
        showlegend=False,
    )
    return figure


def _questions(method_counts: Counter, dataset_counts: Counter, limitations: list) -> list[str]:
    questions = []
    if len(dataset_counts) >= 2:
        common = dataset_counts.most_common(1)[0][0]
        rare = dataset_counts.most_common()[-1][0]
        questions.append(
            f"How well do models trained on {common} generalize to {rare} inside this collection?"
        )
    if limitations:
        questions.append(
            f"Which follow-up design would address this reported limitation: {limitations[0]}?"
        )
    if len(method_counts) >= 2:
        names = list(method_counts)
        questions.append(
            f"Would combining {names[0]} and {names[-1]} change the accuracy and efficiency tradeoff seen here?"
        )
    return questions


def render_gap_analysis(papers: list) -> None:
    st.title("Gap analysis", icon=":material/query_stats:")
    count = len(papers)
    st.warning(
        f"Every observation on this page is computed from the {count} uploaded paper"
        f"{'s' if count != 1 else ''} in this workspace. These are collection patterns, "
        "not globally validated discoveries.",
        title="Scoped to this upload",
        icon=":material/info:",
    )

    if not papers:
        st.info(
            "Load papers before looking for underrepresented datasets or methods.",
            icon=":material/info:",
        )
        return

    methods = [paper.get("methodology") or "Unknown" for paper in papers]
    datasets = [paper.get("dataset") or "Unknown" for paper in papers]
    limitations = [item for paper in papers for item in (paper.get("limitations") or [])]
    method_counts = Counter(methods)
    dataset_counts = Counter(datasets)
    limitation_counts = Counter(limitations)

    with st.grid(3, min_column_width=180):
        st.metric("Papers analyzed", count, border=True, icon=":material/article:")
        st.metric(
            "Unique methods",
            len(method_counts),
            border=True,
            icon=":material/account_tree:",
        )
        st.metric(
            "Unique datasets",
            len(dataset_counts),
            border=True,
            icon=":material/dataset:",
        )

    method_frame = pd.DataFrame(method_counts.items(), columns=["Methodology", "Paper count"])
    dataset_frame = pd.DataFrame(dataset_counts.items(), columns=["Dataset", "Paper count"])
    left, right = st.columns(2, gap="medium")
    with left.card("Methodologies", icon=":material/account_tree:"):
        st.plotly_chart(
            _bar(method_frame, "Methodology", "#0E2744"),
            theme="streamlit",
            alt="Paper counts by methodology in the uploaded collection",
        )
    with right.card("Datasets", icon=":material/dataset:"):
        st.plotly_chart(
            _bar(dataset_frame, "Dataset", "#0F7A4A"),
            theme="streamlit",
            alt="Paper counts by dataset in the uploaded collection",
        )

    rare_methods = [name for name, seen in method_counts.items() if seen == 1]
    rare_datasets = [name for name, seen in dataset_counts.items() if seen == 1]
    method_card, dataset_card = st.columns(2, gap="medium")
    with method_card.card(
        "Single-paper methods",
        caption=f"Named in 1 of {count} papers",
        icon=":material/lightbulb:",
    ):
        if rare_methods:
            with st.container(horizontal=True):
                for name in rare_methods:
                    st.badge(name, color="orange", icon=":material/account_tree:")
        else:
            st.caption("Every methodology appears more than once.")
    with dataset_card.card(
        "Single-paper datasets",
        caption=f"Named in 1 of {count} papers",
        icon=":material/lightbulb:",
    ):
        if rare_datasets:
            with st.container(horizontal=True):
                for name in rare_datasets:
                    st.badge(name, color="orange", icon=":material/dataset:")
        else:
            st.caption("Every dataset appears more than once.")

    with st.card("Reported limitations", icon=":material/warning:"):
        if not limitation_counts:
            st.caption("No limitations were extracted.")
        else:
            for text, seen in limitation_counts.most_common():
                st.markdown(f"- **{text}** — {seen} of {count} papers")

    questions = _questions(method_counts, dataset_counts, limitations)
    if not questions:
        return
    st.subheader("Suggested research questions", icon=":material/psychology:")
    st.caption("Draft prompts from this collection. Check the broader literature before treating them as novel.")
    with st.grid(min_column_width=280, gap="medium"):
        for index, question in enumerate(questions, start=1):
            with st.card(f"Question {index}", icon=":material/psychology:"):
                st.write(question)
