import streamlit as st

from frontend.comparison import render_comparison
from frontend.dashboard import render_dashboard
from frontend.data_store import CSS_PATH, load_papers
from frontend.gap_analysis import render_gap_analysis
from frontend.knowledge_graph import render_knowledge_graph
from frontend.upload import render_upload

st.set_page_config(
    page_title="ResearchLens AI",
    page_icon=":material/menu_book:",
    layout="wide",
)

if CSS_PATH.exists():
    st.html(CSS_PATH)

PAGES = {
    "Dashboard": render_dashboard,
    "Upload papers": render_upload,
    "Compare papers": render_comparison,
    "Gap analysis": render_gap_analysis,
    "Knowledge graph": render_knowledge_graph,
}
NAV_LABELS = {
    "Dashboard": ":material/dashboard: Dashboard",
    "Upload papers": ":material/upload_file: Upload papers",
    "Compare papers": ":material/compare_arrows: Compare papers",
    "Gap analysis": ":material/query_stats: Gap analysis",
    "Knowledge graph": ":material/hub: Knowledge graph",
}

st.html('<div class="brand">ResearchLens AI</div>')
st.caption("Problem statement 8. Gap notes stay inside the uploaded collection.")

page = st.radio(
    "Navigate",
    list(PAGES),
    format_func=lambda name: NAV_LABELS[name],
    horizontal=True,
    label_visibility="collapsed",
    key="nav",
)

PAGES[page](load_papers())