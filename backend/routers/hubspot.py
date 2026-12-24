"""Legacy administrator routes. See crm.py for session-scoped previews."""
from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.services.hubspot import HubSpotService, server_token

router = APIRouter(
    prefix="/api/integrations/hubspot",
    tags=["Milestone 3 - HubSpot Integration"]
)


@router.get("/status")
async def check_hubspot_connection():
    return await HubSpotService(server_token()).get_status()


@router.get("/contacts")
async def get_hubspot_contacts(response: Response, limit: int = Query(default=100, ge=1, le=100)):
    response.headers["Cache-Control"] = "no-store"
    contacts = await HubSpotService(server_token()).get_contacts(limit)
    return {"platform": "hubspot", "total_contacts": len(contacts), "contacts": contacts}


@router.post("/sync")
async def sync_hubspot_contacts(
    limit: int = Query(default=100, ge=1, le=100),
    db: Session = Depends(get_db)
):
    return await HubSpotService(server_token()).pull_contacts(db, limit)
