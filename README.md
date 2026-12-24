# ResearchLens AI • Glass edition

**Intelligent Research Paper Comparison and Knowledge Gap Identification**

[![Live Demo](https://img.shields.io/badge/Live_Demo-Streamlit-FF4B4B?logo=streamlit&logoColor=white)](https://researchlens-ai-by-abhinay.streamlit.app/)
[![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.69-FF4B4B?logo=streamlit&logoColor=white)](https://streamlit.io/)
[![GitHub](https://img.shields.io/badge/GitHub-Abhinay--028-181717?logo=github&logoColor=white)](https://github.com/Abhinay-028/ResearchLens-AI)

**Live App:** [https://researchlens-ai-by-abhinay.streamlit.app/](https://researchlens-ai-by-abhinay.streamlit.app/)

ResearchLens AI is a Streamlit application for comparing academic PDFs, inspecting collection-scoped research gaps with supporting evidence, and exploring links in an interactive knowledge graph. The Glass edition keeps the full PDF extraction engine, analysis engine, and saved datasets while adding a redesigned interface and guided landing experience.

---

## Live Demo

Open the hosted app on Streamlit Community Cloud: **[researchlens-ai-by-abhinay.streamlit.app](https://researchlens-ai-by-abhinay.streamlit.app/)**.

> **Note:** On a hosted instance, `data/papers.json` is shared on disk across users. Use **Try demo** for read-only exploration, or export your papers and analysis after running a session. For private, multi-file collections, run the app locally as a single-user tool.

---

## Walkthrough

* **Try demo** — Opens a read-only walkthrough of three sample records. Compare the shared dataset, inspect the mobile deployment gap, and explore the links in the knowledge graph without modifying saved papers.
* **Upload papers** — Accepts one or more PDFs per selection (repeat selection to add another batch). Identical files are skipped in the queue. Uploads append by default when a collection already exists; select **Replace collection** before extraction to work only with the new PDFs. Extracted records persist in `data/papers.json`, so export your current papers before replacing them.
* **Open workspace** — Displays the saved collection. To reproduce the built-in example using the analysis engine, open **Example collections**, review the replacement warning, load the three plant disease papers, and run analysis. Analysis results stay in the browser session; papers and analysis can be exported separately.
* **Navigation & Verification** — Use the sidebar (or the dropdown on mobile) to compare papers, inspect gaps and evidence, and explore the knowledge graph. Gaps are scoped to your current collection—always verify automated extractions against the original PDFs.

---

## Local Processing, AI & OCR

* **Local-only mode:** Leave the Gemini key blank and do not set `GEMINI_API_KEY`. The engine can fall back to TF-IDF when local embeddings are unavailable.
* **Gemini API (optional):** When a key is configured, PDF content can be sent to Gemini for enhanced synthesis.
* **Scanned PDFs:** OCR for scanned pages requires **Tesseract** with English language data installed locally.
* **Single-user storage:** Because the saved collection is stored on disk (`data/papers.json`), run local instances as a single-user app.

---

## Quick Start (Local)

### Windows quick start

1. Clone the repository (or extract the ZIP to a new folder) and make sure **Python 3.12** is installed with the `python` command available on `PATH`.
2. Double-click **`Start ResearchLens.bat`**. It creates a local `.venv` and installs `requirements.txt` (internet access is required for the first install).
3. Keep the terminal open and visit [http://localhost:8501](http://localhost:8501) if your browser does not open automatically. Press `Ctrl+C` in the terminal to stop the server.

### From a terminal

Clone the repository and move into the project folder:

```sh
git clone [https://github.com/Abhinay-028/ResearchLens-AI.git](https://github.com/Abhinay-028/ResearchLens-AI.git)
cd ResearchLens-AI
```

Create and activate a virtual environment, install dependencies, and run Streamlit:

**Windows (PowerShell):**

```powershell
python -m venv .venv
.\.venv\Scripts\pip.exe install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py --server.address localhost
```

**macOS / Linux:**

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m streamlit run app.py --server.address localhost
```

Run the command from the project root so Streamlit loads the light theme from `.streamlit/config.toml`. The tested setup uses **Python 3.12** and **Streamlit 1.69**.

---

## Deployment (Streamlit Community Cloud)

* **Repository:** `Abhinay-028/ResearchLens-AI`
* **Entry point:** `app.py`
* **Live URL:** [https://researchlens-ai-by-abhinay.streamlit.app/](https://researchlens-ai-by-abhinay.streamlit.app/)
* **Optional Secret:** Add your Gemini key under **App settings → Secrets**:

```toml
GEMINI_API_KEY = "your_gemini_api_key_here"
```

---

## Project Structure

```text
ResearchLens-AI/
├── .streamlit/
│   └── config.toml             # Streamlit theme configuration
├── assets/                     # Landing component, glass UI styles, artwork & Inter font
│   ├── home.html
│   ├── home.css
│   ├── home.js
│   ├── style.css
│   ├── mark.svg
│   ├── summit.webp
│   ├── Inter.woff2
│   └── Inter-LICENSE.txt
├── data/
│   └── papers.json             # Saved paper collection
├── frontend/                   # Multi-page Streamlit UI modules
│   ├── upload.py
│   ├── dashboard.py
│   ├── comparison.py
│   ├── gap_analysis.py
│   ├── knowledge_graph.py
│   └── data_store.py
├── output/
│   └── extracted_papers.json   # Extracted paper records
├── app.py                      # Main Streamlit entry point
├── analysis_engine.py          # Core analysis pipeline
├── ai_analysis.py              # Optional Gemini integration
├── structured_analysis.py      # Structured analysis helpers
├── extractor.py                # PDF & OCR extraction module
├── extract_papers.py           # Batch extraction script
├── comparison.py               # Comparison engine
├── coverage_matrix.py          # Coverage matrix builder
├── similarity.py               # Similarity scoring
├── gap_detector.py             # Gap detection module
├── semantic_gap.py             # Semantic gap detection
├── sample_papers.json          # Sample dataset
├── test_gemini.py              # Gemini API test script
├── Start ResearchLens.bat      # Windows one-click setup & launcher
├── launch_researchlens.bat     # Windows batch launcher
├── launch_researchlens.ps1     # Windows PowerShell launcher
├── requirements.txt            # Python dependencies
└── .gitignore
```

---

## UI & Redesign Notes

* The homepage is built with a **Streamlit v2 component** using `assets/home.html`, `assets/home.css`, and `assets/home.js`.
* The artwork (`assets/summit.webp`), logo (`assets/mark.svg`), and Inter typeface (`assets/Inter.woff2`) are bundled locally. Inter's **SIL Open Font License** is included in `assets/Inter-LICENSE.txt`.
* Scroll effects respect the device's **reduced motion** setting.
* A separate static HTML preview displays only the landing page and a fixed example; real PDF uploads require Streamlit.

---

## Author

**Puranam Abhinay** — [@Abhinay-028](https://github.com/Abhinay-028)
