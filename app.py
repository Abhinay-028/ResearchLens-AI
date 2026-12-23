"""ResearchLens — Streamlit entry point."""

import base64
import streamlit as st
from frontend.data_store import CSS_PATH, load_papers, navigate

ASSETS = CSS_PATH.parent
st.set_page_config(
    page_title="ResearchLens AI",
    page_icon=str(ASSETS / "mark.svg"),
    layout="wide",
    initial_sidebar_state="auto",
)


def read(name):
    return (ASSETS / name).read_text(encoding="utf-8")


def data(name, mime):
    encoded = base64.b64encode((ASSETS / name).read_bytes()).decode("ascii")
    return f"data:{mime};base64,{encoded}"


def logo():
    return read("mark.svg")


def render_home():
    st.html("""<style>
      [data-testid="stHeader"],[data-testid="stSidebar"],[data-testid="stSidebarCollapsedControl"]{display:none}
      [data-testid="stMainBlockContainer"]{max-width:none;padding:0}
      [data-testid="stMainBlockContainer"] [data-testid="stVerticalBlock"]{gap:0}
      [data-testid="stMain"]{background:#edf3ff}
    </style>""")
    component = st.components.v2.component(
        "researchlens_landing",
        html=read("home.html").replace("{{mark}}", logo()),
        css=read("home.css").replace(
            "var(--summit)", f'url("{data("summit.webp","image/webp")}")'
        ),
        js=read("home.js"),
    )
    result = component(key="home", on_route_change=lambda: None)
    if result.route in ("Dashboard", "Upload papers"):
        navigate(result.route)
        st.rerun()


def workspace(page):
    from frontend.comparison import render_comparison
    from frontend.dashboard import render_dashboard
    from frontend.gap_analysis import render_gap_analysis
    from frontend.knowledge_graph import render_knowledge_graph
    from frontend.upload import render_upload

    pages = {
        "Dashboard": ("Overview", "space_dashboard", render_dashboard),
        "Upload papers": ("Upload papers", "upload_file", render_upload),
        "Compare papers": ("Compare papers", "compare_arrows", render_comparison),
        "Gap analysis": ("Research gaps", "travel_explore", render_gap_analysis),
        "Knowledge graph": ("Knowledge graph", "hub", render_knowledge_graph),
    }
    st.html(
        "<style>"
        + read("style.css").replace(
            "var(--summit)", f'url("{data("summit.webp","image/webp")}")'
        )
        + "</style>"
    )
    papers = load_papers()
    with st.sidebar:
        st.html(
            f"""<div class="rl-brand"><img width="32" height="32" alt="" src="{data('mark.svg','image/svg+xml')}"> <span>ResearchLens <b>AI</b></span></div>"""
        )
        st.caption("WORKSPACE")
        for key, (label, icon, _) in pages.items():
            st.button(
                label,
                icon=f":material/{icon}:",
                key="nav_" + key.replace(" ", "_"),
                width="stretch",
                type="primary" if page == key else "secondary",
                on_click=navigate,
                args=(key,),
            )
        st.divider()
        st.button(
            "Back to home",
            icon=":material/arrow_back:",
            width="stretch",
            on_click=navigate,
            args=("Home",),
        )
        st.caption("Analysis reflects only the papers in this collection.")
    with st.container(key="compact_nav"):
        route_key = "compact_route_" + page.replace(" ", "_")
        options = ["Home", *pages]

        def switch():
            navigate(st.session_state[route_key] or page)

        st.selectbox(
            "Page",
            options,
            index=options.index(page),
            key=route_key,
            format_func=lambda k: pages[k][0] if k in pages else k,
            label_visibility="collapsed",
            on_change=switch,
        )
    if st.session_state.get("last_view") != page:
        st.html(
            "<script>document.querySelector('[data-testid=\"stMain\"]')?.scrollTo(0,0)</script>",
            unsafe_allow_javascript=True,
        )
        st.session_state.last_view = page
    pages[page][2](papers)


st.html(
    '<style>@font-face{font-family:Lens;font-weight:100 900;font-display:swap;src:url("'
    + data("Inter.woff2", "font/woff2")
    + '") format("woff2")}</style>'
)
page = st.session_state.setdefault("current_page", "Home")
if page == "Home":
    st.session_state.last_view = "Home"
    render_home()
else:
    workspace(page)
