"""
Company setup page and profile API, mounted by both agents:

    from setup_routes import router as setup_router
    app.include_router(setup_router)

Both agents read the same saved profiles, so a change on either app's /setup page
applies to both.
"""

from pathlib import Path

import anthropic
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel
from starlette.concurrency import run_in_threadpool

import company_profiles as cp
from profile_drafter import draft_profile

router = APIRouter()
templates = Jinja2Templates(directory=str(Path(__file__).resolve().parent / "templates"))


class SaveRequest(BaseModel):
    profile: dict
    profile_id: str | None = None  # keep the id when editing an existing profile
    activate: bool = True


class DraftRequest(BaseModel):
    text: str


@router.get("/setup", response_class=HTMLResponse)
async def setup_page(request: Request):
    return templates.TemplateResponse(request, "setup.html", {"company": cp.get_active()})


@router.get("/api/profiles")
async def profiles():
    return {"active": cp.active_profile_id(), "profiles": cp.list_profiles()}


@router.get("/api/profiles/{profile_id}")
async def profile(profile_id: str):
    try:
        return cp.get_profile(profile_id)
    except (KeyError, ValueError):
        raise HTTPException(status_code=404, detail="Profile not found.")


@router.post("/api/profiles")
async def save(req: SaveRequest):
    try:
        profile_id = cp.save_profile(req.profile, req.profile_id)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    if req.activate:
        cp.set_active(profile_id)
    return {"id": profile_id, "active": cp.active_profile_id()}


@router.post("/api/profiles/draft")
async def draft(req: DraftRequest):
    try:
        return await run_in_threadpool(draft_profile, req.text)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except anthropic.APIError as e:
        raise HTTPException(status_code=502, detail=f"Claude API error: {e}")


@router.post("/api/profiles/{profile_id}/activate")
async def activate(profile_id: str):
    try:
        cp.set_active(profile_id)
    except (KeyError, ValueError):
        raise HTTPException(status_code=404, detail="Profile not found.")
    return {"active": profile_id}


@router.delete("/api/profiles/{profile_id}")
async def delete(profile_id: str):
    try:
        cp.delete_profile(profile_id)
    except (KeyError, ValueError):
        raise HTTPException(status_code=404, detail="Only saved profiles can be deleted.")
    return {"active": cp.active_profile_id()}
