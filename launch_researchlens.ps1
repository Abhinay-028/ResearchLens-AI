# ResearchLens AI - Safe Windows Check & Launch Script
# Does NOT upgrade existing packages or overwrite locked PyMuPDF DLLs.

param(
    [switch]$CheckOnly,
    [int]$PreferredPort = 8501
)

$ErrorActionPreference = "Continue"
$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $ProjectRoot

Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host " ResearchLens AI - Environment Check" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Project directory: $ProjectRoot"

# 1. Locate existing virtual environment (supports both venv and .venv)
$PythonExe = $null
foreach ($candidate in @(
    (Join-Path $ProjectRoot "venv\Scripts\python.exe"),
    (Join-Path $ProjectRoot ".venv\Scripts\python.exe")
)) {
    if (Test-Path $candidate) {
        $PythonExe = $candidate
        break
    }
}

if (-not $PythonExe) {
    Write-Host "[ERROR] No virtual environment found at .\venv or .\.venv." -ForegroundColor Red
    Write-Host "Create one with: python -m venv venv"
    exit 1
}

$PyVersion = & $PythonExe --version 2>&1
Write-Host "[OK] Python: $PyVersion ($PythonExe)" -ForegroundColor Green

# 2. Check core dependencies without upgrading already-installed packages
$Required = @(
    @{ Module = "streamlit"; Package = "streamlit" },
    @{ Module = "pandas"; Package = "pandas" },
    @{ Module = "plotly"; Package = "plotly" },
    @{ Module = "networkx"; Package = "networkx" },
    @{ Module = "pymupdf"; Package = "pymupdf" },
    @{ Module = "pydantic"; Package = "pydantic" },
    @{ Module = "sklearn"; Package = "scikit-learn" },
    @{ Module = "google.genai"; Package = "google-genai" }
)

$Missing = @()
foreach ($dep in $Required) {
    & $PythonExe -c "import $($dep.Module)" 2>$null
    if ($LASTEXITCODE -eq 0) {
        Write-Host "[OK] Package installed: $($dep.Package)" -ForegroundColor Green
    } else {
        Write-Host "[MISSING] Package missing: $($dep.Package)" -ForegroundColor Yellow
        $Missing += $dep.Package
    }
}

if ($Missing.Count -gt 0 -and -not $CheckOnly) {
    Write-Host ""
    Write-Host "Installing ONLY missing packages: $($Missing -join ', ')" -ForegroundColor Cyan
    Write-Host "(Tip: Close any running Streamlit/Python windows first to avoid Windows DLL locks.)"
    & $PythonExe -m pip install --prefer-binary --no-upgrade @Missing
    if ($LASTEXITCODE -ne 0) {
        Write-Host "[ERROR] Package installation failed. If you saw WinError 5 on PyMuPDF, close all running Python/Streamlit processes and re-run." -ForegroundColor Red
        exit 1
    }
}

# 3. Check optional Sentence Transformers
& $PythonExe -c "import sentence_transformers" 2>$null
if ($LASTEXITCODE -eq 0) {
    Write-Host "[OK] Optional embeddings available: sentence-transformers" -ForegroundColor Green
} else {
    Write-Host "[INFO] sentence-transformers not installed; analysis engine will use TF-IDF cosine similarity offline." -ForegroundColor DarkGray
}

# 4. Check PyMuPDF health (safe geometry, no get_area())
$PdfCheck = & $PythonExe -c "import pymupdf; doc = pymupdf.open(); p = doc.new_page(); r = p.rect; assert r.width * r.height > 0; doc.close(); print('PyMuPDF', pymupdf.__version__, 'OK')" 2>&1
if ($LASTEXITCODE -eq 0) {
    Write-Host "[OK] PDF Engine: $PdfCheck" -ForegroundColor Green
} else {
    Write-Host "[ERROR] PDF Engine check failed: $PdfCheck" -ForegroundColor Red
    exit 1
}

# 5. Check Tesseract OCR & English traineddata
$TessJson = & $PythonExe -c "import json, extractor; print(json.dumps(extractor.find_tesseract()))" 2>&1
if ($LASTEXITCODE -eq 0) {
    $Tess = $TessJson | ConvertFrom-Json
    if ($Tess.available -and $Tess.has_eng) {
        Write-Host "[OK] OCR: $($Tess.version) with eng.traineddata ($($Tess.cmd))" -ForegroundColor Green
    } elseif ($Tess.available -and -not $Tess.has_eng) {
        Write-Host "[WARN] OCR binary found at $($Tess.cmd), but eng.traineddata is missing." -ForegroundColor Yellow
        Write-Host "       Download eng.traineddata into: $($Tess.tessdata_dir)" -ForegroundColor Yellow
    } else {
        Write-Host "[WARN] OCR unavailable: $($Tess.error)" -ForegroundColor Yellow
        Write-Host "       Digital PDFs work normally. For scanned PDFs, install Tesseract OCR for Windows." -ForegroundColor Yellow
    }
} else {
    Write-Host "[WARN] Could not verify Tesseract OCR: $TessJson" -ForegroundColor Yellow
}

# 6. Check Gemini API key
if ($env:GEMINI_API_KEY) {
    Write-Host "[OK] GEMINI_API_KEY detected in environment (Gemini mode enabled)." -ForegroundColor Green
} else {
    Write-Host "[INFO] GEMINI_API_KEY not set (offline mode enabled; you can also paste a key inside the Dashboard)." -ForegroundColor DarkGray
}

# 7. Ensure data/papers.json exists from extracted_papers.json if available
if (-not (Test-Path (Join-Path $ProjectRoot "data\papers.json"))) {
    if (Test-Path (Join-Path $ProjectRoot "output\extracted_papers.json")) {
        Write-Host "[INFO] Seeding data\papers.json from output\extracted_papers.json..." -ForegroundColor Cyan
        & $PythonExe (Join-Path $ProjectRoot "extractor.py")
    }
}

if ($CheckOnly) {
    Write-Host ""
    Write-Host "[DONE] Environment check completed (CheckOnly mode)." -ForegroundColor Cyan
    exit 0
}

# 8. Pick first available port starting at PreferredPort
$Port = $PreferredPort
for ($i = 0; $i -lt 10; $i++) {
    $candidatePort = $PreferredPort + $i
    $inUse = Get-NetTCPConnection -LocalPort $candidatePort -State Listen -ErrorAction SilentlyContinue
    if (-not $inUse) {
        $Port = $candidatePort
        break
    }
}

Write-Host ""
Write-Host "Launching ResearchLens AI on http://localhost:$Port ..." -ForegroundColor Cyan
& $PythonExe -m streamlit run (Join-Path $ProjectRoot "app.py") --server.port $Port
