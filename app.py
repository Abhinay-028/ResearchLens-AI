import base64
import streamlit as st

from frontend.comparison import render_comparison
from frontend.dashboard import render_dashboard
from frontend.data_store import CSS_PATH, load_papers
from frontend.gap_analysis import render_gap_analysis
from frontend.knowledge_graph import render_knowledge_graph
from frontend.upload import render_upload


# =====================================
# APPLICATION CONFIGURATION
# =====================================

st.set_page_config(
    page_title="ResearchLens AI",
    page_icon=":material/search:",
    layout="wide",
    initial_sidebar_state="expanded"
)

if CSS_PATH.exists():
    st.html(CSS_PATH)


PAGES = {
    "Dashboard": render_dashboard,
    "Upload papers": render_upload,
    "Compare papers": render_comparison,
    "Gap analysis": render_gap_analysis,
    "Knowledge graph": render_knowledge_graph
}


NAV_LABELS = {
    "Dashboard": ":material/dashboard: Overview",
    "Upload papers": ":material/upload_file: Upload papers",
    "Compare papers": ":material/compare_arrows: Compare papers",
    "Gap analysis": ":material/query_stats: Research gaps",
    "Knowledge graph": ":material/hub: Knowledge graph"
}


if "current_page" not in st.session_state:
    st.session_state.current_page = "Home"


def navigate(page):
    st.session_state.current_page = page


# =====================================
# BRAND LOGO
# =====================================

def show_logo():

    st.html("""
    <div class="rl-brand">

        <div class="rl-logo">
            <span></span>
        </div>

        <div class="rl-brand-name">
            ResearchLens <b>AI</b>
        </div>

    </div>
    """)


# =====================================
# HOME PAGE
# =====================================

def render_home():

    # Navigation header

    with st.container(key="landing_header"):

        brand, how, explore = st.columns([4, 1, 1])

        with brand:
            show_logo()

        with how:

            st.button(
                "How It Works",
                key="header_how",
                use_container_width=True,
                on_click=navigate,
                args=("How It Works",)
            )

        with explore:

            st.button(
                "Start Exploring",
                key="header_explore",
                type="primary",
                use_container_width=True,
                on_click=navigate,
                args=("Dashboard",)
            )

    # Load hero background image

    image_path = CSS_PATH.parent / "hero.png"

    if image_path.exists():

        encoded_image = base64.b64encode(
            image_path.read_bytes()
        ).decode("utf-8")

        st.html(f"""
        <style>

        .st-key-landing_hero {{

            --hero-image:
                url("data:image/png;base64,{encoded_image}");

        }}

        </style>
        """)

    # Full background hero section

    with st.container(key="landing_hero"):

        left, right = st.columns([1, 1])

        with left:

            st.html("""
            <div class="rl-hero-copy">

                <h1>
                    Discover what's
                    <span>missing</span>
                    in research.
                </h1>

                <p>
                    Compare research papers, uncover
                    meaningful connections and identify
                    evidence-backed research gaps.
                </p>

            </div>
            """)

            button1, button2 = st.columns(2)

            with button1:

                st.button(
                    "Start Exploring →",
                    key="hero_explore",
                    type="primary",
                    use_container_width=True,
                    on_click=navigate,
                    args=("Dashboard",)
                )

            with button2:

                st.button(
                    "How It Works",
                    key="hero_how",
                    use_container_width=True,
                    on_click=navigate,
                    args=("How It Works",)
                )

    # Feature cards

    st.html("""
    <section class="rl-features-section">

        <div class="rl-section-heading">

            <h2>Everything you need for deeper research.</h2>

            <p>
                Spend less time searching through papers
                and more time understanding them.
            </p>

        </div>

        <div class="rl-grid">

            <div class="rl-feature">

                <div class="rl-feature-icon">↥</div>

                <h3>Intelligent Extraction</h3>

                <p>
                    Transform research PDFs into structured
                    academic information.
                </p>

            </div>

            <div class="rl-feature">

                <div class="rl-feature-icon">⇄</div>

                <h3>Smart Comparison</h3>

                <p>
                    Compare methodologies, datasets,
                    findings and limitations.
                </p>

            </div>

            <div class="rl-feature">

                <div class="rl-feature-icon">✦</div>

                <h3>Knowledge Discovery</h3>

                <p>
                    Explore potentially underrepresented
                    areas across your research collection.
                </p>

            </div>

            <div class="rl-feature">

                <div class="rl-feature-icon">◎</div>

                <h3>Evidence You Can Trace</h3>

                <p>
                    Connect supporting passages to
                    their original PDF pages.
                </p>

            </div>

        </div>

    </section>
    """)

    # Final launch workspace section

    with st.container(key="landing_cta"):

        st.html("""
        <div class="rl-cta-copy">

            <h2>Your next research idea starts here.</h2>

            <p>
                Begin with your research papers and explore
                what the collection reveals.
            </p>

        </div>
        """)

        left, middle, right = st.columns([1, 1, 1])

        with middle:

            st.button(
                "Launch Workspace →",
                key="bottom_launch",
                type="primary",
                use_container_width=True,
                on_click=navigate,
                args=("Dashboard",)
            )

    # Footer

    st.html("""
    <div class="rl-footer">

        <strong>ResearchLens AI</strong>

        <p>Evidence-driven research exploration.</p>

        <small>
            Research gaps are limited to the supplied
            collection and are not scientifically
            validated discoveries.
        </small>

    </div>
    """)


# =====================================
# HOW IT WORKS
# =====================================

def render_how_it_works():

    show_logo()

    st.html("""
    <div class="rl-how-header">

        <h1>From papers to possibilities.</h1>

        <p>
            Discover how ResearchLens transforms
            academic literature into meaningful
            research insights.
        </p>

    </div>
    """)

    steps = [

        (
            "01",
            "Upload research papers",
            "Upload multiple PDFs to create your "
            "research collection."
        ),

        (
            "02",
            "Intelligent extraction",
            "Extract abstracts, methodologies, "
            "datasets, results, conclusions and "
            "supporting passages."
        ),

        (
            "03",
            "Semantic analysis",
            "Compare meaning using sentence embeddings, "
            "cosine similarity and contextual AI reasoning."
        ),

        (
            "04",
            "Discover research gaps",
            "Identify potentially underexplored "
            "research areas and generate questions "
            "supported by the supplied evidence."
        ),

        (
            "05",
            "Visualize and explore",
            "Explore comparative insights, semantic "
            "similarity, research coverage and "
            "knowledge relationships."
        )
    ]

    for number, title, description in steps:

        st.html(f"""
        <div class="rl-step">

            <div class="rl-step-number">

                {number}

            </div>

            <div>

                <h3>{title}</h3>

                <p>{description}</p>

            </div>

        </div>
        """)

    st.info(
        "ResearchLens suggests potential research "
        "directions based on the supplied collection. "
        "It does not establish scientific novelty."
    )

    left, right = st.columns(2)

    with left:

        st.button(
            "← Back to Home",
            use_container_width=True,
            on_click=navigate,
            args=("Home",)
        )

    with right:

        st.button(
            "Launch Workspace →",
            type="primary",
            use_container_width=True,
            on_click=navigate,
            args=("Dashboard",)
        )


# =====================================
# WORKSPACE
# =====================================

def render_workspace():

    with st.sidebar:

        show_logo()

        st.caption("WORKSPACE")

        for page, label in NAV_LABELS.items():

            st.button(
                label,
                key=f"nav_{page}",
                use_container_width=True,
                type=(
                    "primary"
                    if st.session_state.current_page == page
                    else "secondary"
                ),
                on_click=navigate,
                args=(page,)
            )

        st.divider()

        st.button(
            "← Back to Home",
            use_container_width=True,
            on_click=navigate,
            args=("Home",)
        )

        st.caption(
            "Insights are limited to the supplied "
            "research collection."
        )

    papers = load_papers()

    PAGES[st.session_state.current_page](papers)


# =====================================
# ROUTING
# =====================================

if st.session_state.current_page == "Home":

    render_home()

elif st.session_state.current_page == "How It Works":

    render_how_it_works()

else:

    render_workspace()