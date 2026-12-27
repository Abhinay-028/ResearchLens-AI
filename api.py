from datetime import datetime, timezone
import hashlib
import os
from typing import Any

from fastapi import FastAPI, File, Header, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from starlette.concurrency import run_in_threadpool

from analysis_engine import analyze_papers
from extractor import extract_batch

MAX_FILE_BYTES = 20 * 1024 * 1024  # 20 MB per PDF
MAX_FILES = 10

raw_origins = os.getenv("ALLOWED_ORIGINS", "*").strip()
allowed_origins = (
    ["*"]
    if raw_origins == "*"
    else [o.strip() for o in raw_origins.split(",") if o.strip()]
)

app = FastAPI(title="ResearchLens AI API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type", "X-Gemini-Api-Key"],
)


class AnalyzeRequest(BaseModel):
    papers: list[dict[str, Any]] = Field(..., min_length=2)


@app.get("/health")
def health() -> dict[str, Any]:
    return {
        "success": True,
        "message": "Server is healthy",
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@app.post("/extract")
async def extract_endpoint(
    files: list[UploadFile] = File(...),
    x_gemini_api_key: str | None = Header(default=None),
) -> dict[str, Any]:
    if not files:
        raise HTTPException(status_code=400, detail="Upload at least one PDF file.")
    if len(files) > MAX_FILES:
        raise HTTPException(
            status_code=400, detail=f"Maximum {MAX_FILES} PDFs per request."
        )

    staged_files: list[dict[str, Any]] = []
    for idx, upload in enumerate(files):
        filename = upload.filename or f"paper_{idx + 1}.pdf"
        if not filename.lower().endswith(".pdf"):
            raise HTTPException(
                status_code=400, detail=f"Only PDF files are supported: {filename}"
            )

        data = await upload.read()
        if not data:
            raise HTTPException(status_code=400, detail=f"Empty file: {filename}")
        if len(data) > MAX_FILE_BYTES:
            raise HTTPException(
                status_code=413, detail=f"{filename} exceeds the 20 MB limit."
            )

        digest = hashlib.sha256(data).hexdigest()
        staged_files.append(
            {
                "id": f"{digest[:10]}_{idx}_{filename}",
                "name": filename,
                "size": len(data),
                "sha256": digest,
                "data": data,
                "matches_existing": False,
            }
        )

    api_key = x_gemini_api_key.strip() if x_gemini_api_key else None
    new_papers, report = await run_in_threadpool(
        extract_batch,
        staged_files,
        existing_papers=[],
        enable_ocr=False,
        api_key=api_key,
    )
    return {"papers": new_papers, "report": report}


@app.post("/analyze")
async def analyze_endpoint(
    payload: AnalyzeRequest,
    x_gemini_api_key: str | None = Header(default=None),
) -> dict[str, Any]:
    api_key = x_gemini_api_key.strip() if x_gemini_api_key else None
    try:
        return await run_in_threadpool(
            analyze_papers,
            payload.papers,
            api_key=api_key,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
