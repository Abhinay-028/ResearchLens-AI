import networkx as nx
import plotly.graph_objects as go
import streamlit as st

NODE_COLORS = {
    "Paper": "#0E2744",
    "Methodology": "#0F7A4A",
    "Dataset": "#B45309",
}


def render_knowledge_graph(papers: list) -> None:
    st.title("Knowledge graph", icon=":material/hub:")
    st.caption(
        "Each paper links to its methodology and its dataset. The legend names the node types."
    )

    if not papers:
        st.info(
            "Load papers to draw the graph.",
            icon=":material/info:",
        )
        return

    graph = nx.Graph()
    for paper in papers:
        paper_id = paper.get("paper_id") or "P?"
        title = paper.get("title") or "Untitled"
        method = paper.get("methodology") or "Unknown method"
        dataset = paper.get("dataset") or "Unknown dataset"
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
            label=method,
            hover=f"Methodology · {method}",
        )
        graph.add_node(
            dataset_id,
            node_type="Dataset",
            label=dataset,
            hover=f"Dataset · {dataset}",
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
            labels.append(attrs["label"])
            hovers.append(attrs["hover"])
        traces.append(
            go.Scatter(
                x=xs,
                y=ys,
                mode="markers+text",
                name=node_type,
                text=labels,
                textposition="top center",
                textfont=dict(size=12, color="#0B1220"),
                hovertext=hovers,
                hoverinfo="text",
                marker=dict(
                    size=22,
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
            margin=dict(l=8, r=8, t=36, b=8),
            height=560,
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            xaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
            yaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
        ),
    )

    with st.card("Papers, methods, and datasets", icon=":material/hub:"):
        st.plotly_chart(
            figure,
            theme="streamlit",
            alt="Network of uploaded papers linked to their methodologies and datasets",
        )

    with st.grid(3, min_column_width=160):
        st.metric("Nodes", graph.number_of_nodes(), border=True, icon=":material/hub:")
        st.metric("Links", graph.number_of_edges(), border=True, icon=":material/share:")
        st.metric("Papers mapped", len(papers), border=True, icon=":material/article:")
