"""Async HubSpot CRM integration service."""

import os
import re

import httpx
from fastapi import HTTPException

from backend.services.crm_service import sync_contacts

HUBSPOT_BASE_URL = "https://api.hubapi.com"
CONTACTS_URL = f"{HUBSPOT_BASE_URL}/crm/v3/objects/contacts"
CONTACT_PROPERTIES = "firstname,lastname,email,phone,company,jobtitle,website"
_EXTERNAL_ID_RE = re.compile(r"^[A-Za-z0-9_-]{1,64}$")


class HubSpotAccessError(Exception):
    """Raised when a personal HubSpot token is rejected or revoked."""

    def __init__(self, detail: str):
        super().__init__(detail)
        self.detail = detail


def server_token() -> str | None:
    """Return the workspace-level HubSpot token from the environment, if set."""
    token = os.getenv("HUBSPOT_ACCESS_TOKEN", "").strip()
    return token or None


class HubSpotService:
    """Read-only HubSpot contact client supporting workspace and personal tokens."""

    def __init__(self, access_token: str | None = None):
        self._access_token = (access_token or "").strip() or None

    def _headers(self) -> dict[str, str]:
        if not self._access_token:
            raise HTTPException(
                status_code=503,
                detail="HubSpot access token is not configured on the server.",
            )
        return {
            "Authorization": f"Bearer {self._access_token}",
            "Content-Type": "application/json",
        }

    async def _get(self, url: str, params: dict, *, personal_read: bool = False) -> dict:
        headers = self._headers()
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.get(url, headers=headers, params=params)
        except httpx.HTTPError:
            raise HTTPException(
                status_code=502,
                detail="Unable to reach HubSpot right now. Try again shortly.",
            ) from None

        if response.status_code in (401, 403):
            if personal_read:
                raise HubSpotAccessError("HubSpot rejected the access token or contact read permission.")
            raise HTTPException(
                status_code=502,
                detail="HubSpot rejected the access token or contact read permission.",
            )

        if response.status_code == 429:
            raise HTTPException(
                status_code=429,
                detail="HubSpot rate limit reached. Wait a moment and try again.",
            )

        if response.status_code >= 400:
            raise HTTPException(
                status_code=502,
                detail="HubSpot returned an unexpected error.",
            )

        try:
            payload = response.json()
        except ValueError:
            raise HTTPException(
                status_code=502,
                detail="HubSpot returned an unreadable response.",
            ) from None

        if not isinstance(payload, dict):
            raise HTTPException(
                status_code=502,
                detail="HubSpot returned an unexpected payload.",
            )
        return payload

    async def get_status(self) -> dict:
        """Verify token connectivity and contact read permission without importing data."""
        payload = await self._get(CONTACTS_URL, {"limit": 1})
        if not isinstance(payload.get("results"), list):
            raise HTTPException(
                status_code=502,
                detail="HubSpot returned an unexpected status response.",
            )
        return {
            "configured": True,
            "connected": True,
            "message": "HubSpot connected successfully",
        }

    def normalize_contact(self, contact: dict) -> dict | None:
        """Convert a raw HubSpot contact into SalesGenie sync format, or None if empty."""
        if not isinstance(contact, dict) or contact.get("id") is None:
            return None
        properties = contact.get("properties") or {}
        if not isinstance(properties, dict):
            properties = {}

        first_name = (properties.get("firstname") or "").strip()
        last_name = (properties.get("lastname") or "").strip()
        full_name = f"{first_name} {last_name}".strip()
        company = (properties.get("company") or "").strip()
        email = (properties.get("email") or "").strip()

        if not company and not full_name and not email:
            return None

        inferred = False
        if not company:
            company = full_name or email
            inferred = True

        return {
            "external_id": str(contact["id"]),
            "company_name": company,
            "company_name_inferred": inferred,
            "contact_name": full_name or None,
            "contact_title": (properties.get("jobtitle") or "").strip() or None,
            "email": email or None,
            "phone": (properties.get("phone") or "").strip() or None,
            "website": (properties.get("website") or "").strip() or None,
            "lead_status": None,
            "notes": None,
        }

    async def preview(self, after: str | None = None, external_id: str | None = None, limit: int = 100) -> dict:
        """Preview normalized HubSpot contacts without writing to the database."""
        if external_id is not None:
            ext = external_id.strip()
            if not _EXTERNAL_ID_RE.match(ext):
                raise HTTPException(status_code=422, detail="Invalid HubSpot contact identifier.")
            contact = await self._get(
                f"{CONTACTS_URL}/{ext}",
                {"properties": CONTACT_PROPERTIES},
                personal_read=True,
            )
            normalized = self.normalize_contact(contact)
            return {
                "records": [normalized] if normalized else [],
                "skipped": 0 if normalized else 1,
                "next": None,
            }

        page_size = min(max(int(limit), 1), 100)
        params = {"limit": page_size, "properties": CONTACT_PROPERTIES}
        if after:
            params["after"] = str(after)
        payload = await self._get(CONTACTS_URL, params, personal_read=True)
        raw_contacts = payload.get("results")
        if not isinstance(raw_contacts, list):
            raise HTTPException(
                status_code=502,
                detail="HubSpot returned an unexpected contacts response.",
            )

        records = []
        skipped = 0
        for contact in raw_contacts:
            normalized = self.normalize_contact(contact)
            if normalized:
                records.append(normalized)
            else:
                skipped += 1

        paging = payload.get("paging") or {}
        next_page = (paging.get("next") or {}).get("after") if isinstance(paging, dict) else None
        return {"records": records, "skipped": skipped, "next": next_page}

    async def get_contacts(self, limit: int = 100) -> list[dict]:
        """Fetch raw contacts from HubSpot."""
        page_size = min(max(int(limit), 1), 100)
        payload = await self._get(
            CONTACTS_URL,
            {"limit": page_size, "properties": CONTACT_PROPERTIES},
        )
        results = payload.get("results")
        if not isinstance(results, list):
            raise HTTPException(
                status_code=502,
                detail="HubSpot returned an unexpected contacts response.",
            )
        return results

    async def pull_contacts(self, db, limit: int = 100) -> dict:
        """Fetch HubSpot contacts and synchronize them with the database."""
        contacts = await self.get_contacts(limit)
        normalized_records = []
        for contact in contacts:
            normalized = self.normalize_contact(contact)
            if normalized:
                normalized_records.append(normalized)
        result = sync_contacts(db, "hubspot", normalized_records)
        return {
            "crm_platform": "hubspot",
            "contacts_fetched": len(contacts),
            "sync_result": result,
        }
