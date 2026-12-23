import streamlit as st

NODE_COLORS = {
    "Paper": "#375be4",
    "Methodology": "#8b54e0",
    "Dataset": "#06899e",
}


def _short_label(text: str, limit: int = 20) -> str:
    clean = " ".join(str(text).split())
    return clean if len(clean) <= limit else clean[: limit - 1] + "…"


def render_knowledge_graph(papers: list) -> None:
    st.title("Knowledge graph")
    st.caption(
        "Each paper links to its methodology and its dataset. Hover or tap a node to see its details."
    )

    if not papers:
        st.info("Load papers to draw the graph.")
        return

    import networkx as nx
    import plotly.graph_objects as go

    graph = nx.Graph()
    for paper in papers:
        paper_id = paper.get("paper_id") or "P?"
        title = paper.get("title") or "Untitled"
        method = (
            str(paper.get("methodology") or "Unknown method").strip()
            or "Unknown method"
        )
        dataset = (
            str(paper.get("dataset") or "Unknown dataset").strip() or "Unknown dataset"
        )
        method_id = f"method::{method}"
        dataset_id = f"dataset::{dataset}"

        graph.add_node(
            paper_id,
            node_type="Paper",
            label=paper_id,
            hover=f"Paper · {paper_id}: {title}",
        )
        graph.add_node(
            method_id,
            node_type="Methodology",
            label=_short_label(method),
            hover=f"Methodology · {method[:220]}",
        )
        graph.add_node(
            dataset_id,
            node_type="Dataset",
            label=_short_label(dataset),
            hover=f"Dataset · {dataset[:220]}",
        )
        graph.add_edge(paper_id, method_id)
        graph.add_edge(paper_id, dataset_id)

    positions = nx.spring_layout(graph, seed=42, k=0.95)
    edge_x: list = []
    edge_y: list = []
    for source, target in graph.edges():
        x0, y0 = positions[source]
        x1, y1 = positions[target]
        edge_x.extend([x0, x1, None])
        edge_y.extend([y0, y1, None])

    traces = [
        go.Scatter(
            x=edge_x,
            y=edge_y,
            mode="lines",
            line=dict(width=1.4, color="#8AA0B8"),
            hoverinfo="none",
            showlegend=False,
        )
    ]
    for node_type, color in NODE_COLORS.items():
        xs, ys, labels, hovers = [], [], [], []
        for node, attrs in graph.nodes(data=True):
            if attrs["node_type"] != node_type:
                continue
            x, y = positions[node]
            xs.append(x)
            ys.append(y)
            labels.append(
                attrs["label"]
                if node_type == "Paper"
                else _short_label(attrs["label"], 12)
            )
            hovers.append(attrs["hover"])
        traces.append(
            go.Scatter(
                x=xs,
                y=ys,
                mode="markers+text",
                name=node_type,
                text=labels,
                textposition="top center",
                cliponaxis=False,
                textfont=dict(size=12, color="#0B1220"),
                hovertext=hovers,
                hoverinfo="text",
                marker=dict(
                    size=27,
                    color=color,
                    line=dict(width=1.5, color="#F7F9FC"),
                ),
            )
        )

    figure = go.Figure(
        data=traces,
        layout=go.Layout(
            showlegend=True,
            legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0),
            hovermode="closest",
            margin=dict(l=22, r=22, t=50, b=14),
            height=480,
            font=dict(family="Lens, sans-serif", color="#344371"),
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            xaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
            yaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
        ),
    )

    figure.update_xaxes(range=[-1.42, 1.42])
    figure.update_yaxes(range=[-1.23, 1.25])
    with st.container(key="panel_graph"):
        st.subheader("Papers, methods, and datasets")
        st.plotly_chart(
            figure,
            width="stretch",
            theme=None,
            config={"displayModeBar": False, "scrollZoom": False},
        )

    c1, c2, c3 = st.columns(3)
    c1.metric("Nodes", graph.number_of_nodes(), border=False)
    c2.metric("Links", graph.number_of_edges(), border=False)
    c3.metric("Papers mapped", len(papers), border=False)
