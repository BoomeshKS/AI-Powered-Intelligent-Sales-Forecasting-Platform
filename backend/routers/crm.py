import json
import os
import secrets
from datetime import datetime
from urllib.parse import urlsplit

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.accounts import LoginSession
from backend.auth import admin, check_browser, current_user, production
from backend.database import get_db
from backend import models

from backend.schemas_m3 import CRMSyncRequest
from backend.services.crm_service import sync_contacts
from backend.services.hubspot import HubSpotAccessError, HubSpotService, server_token
from backend.services.hubspot_sessions import hubspot_sessions


router = APIRouter(
    prefix="/api/integrations/crm",
    tags=["Milestone 3 - CRM Integration"]
)


# Generic CRM synchronization

@router.post("/{platform}/sync")
def sync_crm(
    platform: str,
    payload: CRMSyncRequest,
    db: Session = Depends(get_db)
):
    try:
        return sync_contacts(
            db,
            platform.lower(),
            payload.records
        )

    except ValueError as exc:
        db.rollback()
        raise HTTPException(status_code=422, detail=str(exc))

    except Exception as exc:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="CRM sync could not be saved. Check the record identifiers and retry."
        )


@router.post("/{platform}/webhook")
def crm_webhook(
    platform: str,
    payload: CRMSyncRequest,
    x_webhook_key: str = Header(default=""),
    db: Session = Depends(get_db)
):
    key=os.getenv("CRM_WEBHOOK_KEY")
    if not key or not secrets.compare_digest(key,x_webhook_key):
        raise HTTPException(403,"Invalid webhook credentials.")
    return sync_crm(platform, payload, db)


# HubSpot connection status

@router.get("/hubspot/status", dependencies=[Depends(admin)])
async def hubspot_status():
    return await HubSpotService(server_token()).get_status()


# Import HubSpot contacts into SalesGenie

@router.post("/hubspot/pull", dependencies=[Depends(admin)])
async def pull_hubspot_contacts(
    limit: int = Query(default=100, ge=1, le=100),
    db: Session = Depends(get_db)
):
    return await HubSpotService(server_token()).pull_contacts(db, limit)


# CRM synchronization logs

@router.get("/logs")
def crm_sync_logs(
    limit: int = 50,
    db: Session = Depends(get_db)
):
    limit = max(1, min(limit, 200))

    return db.query(
        models.CRMSyncLog
    ).order_by(
        models.CRMSyncLog.created_at.desc()
    ).limit(limit).all()


# CRM contact mappings

@router.get("/mappings/{lead_id}")
def lead_crm_mappings(
    lead_id: int,
    db: Session = Depends(get_db)
):
    if db.get(models.Lead, lead_id) is None:
        raise HTTPException(
            status_code=404,
            detail="Lead not found"
        )

    return db.query(
        models.CRMContactMapping
    ).filter_by(
        lead_id=lead_id
    ).all()


@router.get("/capabilities")
def capabilities(response: Response, user=Depends(current_user), db: Session = Depends(get_db)):
    response.headers["Cache-Control"] = "no-store"
    access = "admin_required"
    if user.role == "admin":
        access = "configured" if server_token() else "missing_token"
    return {
        "hubspot_access": access,
        "hubspot_configured": access == "configured",
        "hubspot_personal_connected": bool(hubspot_sessions.get(db.info["session_id"])),
        "transcription_configured": bool(os.getenv("GROQ_API_KEY", "").strip()),
    }


@router.get("/hubspot/contacts", dependencies=[Depends(admin)])
async def preview_contacts(response: Response, after: str = None, external_id: str = None):
    response.headers["Cache-Control"] = "no-store"
    return await HubSpotService(server_token()).preview(after=after, external_id=external_id)


def personal_access(request: Request, user=Depends(current_user)):
    loopback = {"localhost", "127.0.0.1", "::1"}
    origin = request.headers.get("origin")
    try:
        local = (
            not production and request.client and request.client.host in loopback
            and request.url.hostname in loopback
            and (not origin or urlsplit(origin).hostname in loopback)
        )
    except ValueError:
        local = False
    if user.demo and not local:
        raise HTTPException(403, "Use a private SalesGenie account to connect HubSpot outside local development.")
    if not local and request.url.scheme != "https":
        raise HTTPException(403, "Connect HubSpot over HTTPS or on localhost in development.")


@router.post("/hubspot/session", dependencies=[Depends(personal_access), Depends(check_browser)])
async def connect_hubspot(request: Request, response: Response, db: Session = Depends(get_db)):
    # Parse the small secret body explicitly. Default validation errors can echo input.
    response.headers["Cache-Control"] = "no-store"
    if request.headers.get("content-type", "").split(";")[0].strip().lower() != "application/json":
        raise HTTPException(415, "Send the HubSpot token in a JSON body.")
    body = bytearray()
    async for chunk in request.stream():
        if len(body) + len(chunk) > 4096:
            raise HTTPException(413, "HubSpot connection request is too large.")
        body.extend(chunk)
    try:
        payload = json.loads(body)
    except (ValueError, RecursionError):
        raise HTTPException(422, "Invalid HubSpot connection request.") from None
    token = payload.get("access_token") if isinstance(payload, dict) else None
    token = token.strip() if isinstance(token, str) else ""
    if not token or not token.isascii() or not token.isprintable() or " " in token:
        raise HTTPException(422, "Enter a valid HubSpot private app token.")
    await HubSpotService(token).get_status()
    session_id = db.info["session_id"]
    if not db.scalar(select(LoginSession.id).where(
        LoginSession.id == session_id, LoginSession.expires > datetime.utcnow()
    )):
        raise HTTPException(401, "Please sign in to continue.")
    hubspot_sessions.connect(session_id, token)
    return {"connected": True}


@router.delete("/hubspot/session", status_code=204, dependencies=[Depends(check_browser)])
def disconnect_hubspot(db: Session = Depends(get_db)):
    hubspot_sessions.disconnect(db.info["session_id"])


@router.get("/hubspot/session/contacts", dependencies=[Depends(personal_access)])
async def personal_contacts(
    response: Response, after: str = None, external_id: str = None, db: Session = Depends(get_db)
):
    response.headers["Cache-Control"] = "no-store"
    session_id = db.info["session_id"]
    token = hubspot_sessions.get(session_id)
    if not token:
        raise HTTPException(409, "Reconnect HubSpot to preview contacts for this session.")
    try:
        return await HubSpotService(token).preview(after=after, external_id=external_id)
    except HubSpotAccessError as exc:
        hubspot_sessions.disconnect(session_id, expected_token=token)
        raise HTTPException(409, f"{exc.detail} Reconnect HubSpot to continue.") from None


@router.get("/mappings")
def contact_mappings(db: Session = Depends(get_db)):
    return db.query(models.CRMContactMapping).order_by(
        models.CRMContactMapping.last_synced_at.desc()
    ).all()
