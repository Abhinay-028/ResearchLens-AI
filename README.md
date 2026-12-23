# ResearchLens AI • Glass edition

This local Streamlit project is based on [Abhinay-028/ResearchLens-AI](https://github.com/Abhinay-028/ResearchLens-AI) at commit e28ac620db4e5f46a2e23f5146d225c90d020a72. It retains the PDF extraction and analysis engines and the original saved datasets.

## Windows quick start

1. Extract the entire ZIP to a new folder. Install Python 3.12 with the python command available on PATH.
2. Double-click **Start ResearchLens.bat**. It creates a local .venv and installs the requirements. The first install needs internet access.
3. Keep the terminal open and visit [localhost:8501](http://localhost:8501) if the browser does not open automatically. Stop the server with Ctrl+C.

## From a terminal

In this directory, with a virtual environment activated, run

```sh
python -m pip install -r requirements.txt
python -m streamlit run app.py --server.address localhost
```

Run from the project folder so Streamlit can load the light theme. The tested setup used Python 3.12 and Streamlit 1.69. The separate HTML preview shows the landing page and a fixed example. Real uploads require Streamlit.

## A short walkthrough

- **Try demo** opens a read-only walkthrough of three sample records. Compare the shared dataset, open the mobile deployment gap and check the links in the graph. This does not modify saved papers.
- **Upload papers** accepts one or more PDFs per selection. Repeat the selection to add another batch. Identical files are skipped in the queue. The app defaults to appending when a collection exists. Select **Replace collection** before extraction to work only with the new PDFs. Extracted records persist in data/papers.json. Export your current papers before replacing them.
- **Open workspace** shows the saved collection. To reproduce the built-in example with the analysis engine, choose **Example collections**, review the replacement warning, load the three plant disease papers and run analysis. Results stay in the browser session. You can export papers and analysis separately.
- Use the sidebar or the phone dropdown to compare papers, inspect gaps and evidence, and explore the knowledge graph. Gaps refer to your current collection. Check automated extractions against the original sources.
- For local processing leave the Gemini key blank and do not set GEMINI_API_KEY. The engine can fall back to TF-IDF when local embeddings are unavailable. With a key configured, PDF content can be sent to Gemini. Scanned pages require Tesseract with English data. The saved collection is shared on disk, so run this as a single-user app.

## Applying just the redesign to an existing checkout

Keep a copy of your work. Copy app.py, requirements.txt, .streamlit/config.toml, Start ResearchLens.bat, assets/ and frontend/ into the matching repository revision. Keep your existing data/, output/, environment and secret files. Restart Streamlit after installing requirements.

The homepage is built with a Streamlit v2 component using assets/home.html, home.css and home.js. The artwork, logo, and Inter font are bundled locally. Inter's SIL Open Font License is included in assets. Scroll effects follow the device's reduced motion setting.
