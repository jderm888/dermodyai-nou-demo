"""
Proposal Assistant Agent — FastAPI server
Run with: uvicorn main:app --reload
"""

import json
import os
from typing import Optional

from dotenv import load_dotenv
load_dotenv()

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import HTMLResponse, PlainTextResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi import Request
from starlette.concurrency import run_in_threadpool

import agent
from pdf_utils import extract_text_from_pdf_bytes, truncate_rfp
from setup_routes import router as setup_router

app = FastAPI(title="Proposal Assistant Agent", version="0.1.0")

app.include_router(setup_router)

templates = Jinja2Templates(directory=os.path.join(os.path.dirname(__file__), "templates"))


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    return templates.TemplateResponse(request, "index.html", {"company": agent.get_active()})


@app.get("/api/sample-rfp", response_class=PlainTextResponse)
async def sample_rfp():
    """Fictional sample RFP for demos."""
    path = os.path.join(os.path.dirname(__file__), "samples", "sample_rfp.txt")
    with open(path, encoding="utf-8") as f:
        return f.read()


@app.post("/api/analyze")
async def analyze(
    rfp_text: Optional[str] = Form(None),
    rfp_file: Optional[UploadFile] = File(None),
):
    """
    Step 1 + 2: Extract requirements from RFP and match to capabilities.
    Returns JSON with requirements + matched capabilities.
    Accepts either a text paste (rfp_text) or a PDF/txt file upload (rfp_file).
    """
    # --- Get raw text ---
    if rfp_file and rfp_file.filename:
        contents = await rfp_file.read()
        if rfp_file.filename.lower().endswith(".pdf"):
            try:
                raw_text = extract_text_from_pdf_bytes(contents)
            except Exception as e:
                raise HTTPException(status_code=422, detail=f"PDF extraction failed: {e}")
        else:
            raw_text = contents.decode("utf-8", errors="replace")
    elif rfp_text and rfp_text.strip():
        raw_text = rfp_text
    else:
        raise HTTPException(status_code=422, detail="Provide either rfp_text or rfp_file.")

    text, was_truncated = truncate_rfp(raw_text)
    if was_truncated:
        raise HTTPException(status_code=422, detail="Packet exceeds the analysis limit. Supply a complete smaller packet; silently truncating requirements is unsafe.")

    # --- Step 1: Extract requirements ---
    try:
        requirements = await run_in_threadpool(agent.extract_requirements, text)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Requirement extraction failed: {e}")

    if "parse_error" in requirements:
        raise HTTPException(
            status_code=500,
            detail=f"Could not parse requirements JSON: {requirements['parse_error'][:200]}",
        )

    # --- Step 2: Match capabilities ---
    try:
        matched = await run_in_threadpool(agent.match_capabilities, requirements)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Capability matching failed: {e}")

    if "parse_error" in matched:
        raise HTTPException(status_code=502, detail="Capability matching returned incomplete JSON; retry analysis.")

    return {
        "requirements": requirements,
        "matched": matched,
        "truncated": was_truncated,
        "char_count": len(text),
    }


@app.post("/api/draft")
async def draft(request: Request):
    """
    Step 3: Stream-generate the full proposal draft.
    Accepts JSON body: { "requirements": {...}, "matched": {...} }
    Returns SSE stream of text chunks.
    """
    body = await request.json()
    requirements = body.get("requirements")
    matched = body.get("matched")

    if not requirements or not matched:
        raise HTTPException(
            status_code=422, detail="Body must include 'requirements' and 'matched' keys."
        )

    async def event_stream():
        try:
            async for event in agent.stream_draft(requirements, matched):
                yield f"data: {json.dumps(event)}\n\n"
        except Exception as e:
            yield f"data: {json.dumps({'error': str(e)})}\n\n"
        yield "data: [DONE]\n\n"

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )
