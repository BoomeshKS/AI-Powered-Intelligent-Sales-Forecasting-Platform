
import os
import requests

from dotenv import load_dotenv
from services.crm_service import sync_contacts

load_dotenv()

HUBSPOT_BASE_URL = "https://api.hubapi.com"


class HubSpotService:

    def get_headers(self):
        """Load and validate the HubSpot access token."""

        access_token = os.getenv("HUBSPOT_ACCESS_TOKEN")

        if not access_token:
            raise ValueError(
                "HUBSPOT_ACCESS_TOKEN is missing from .env"
            )

        return {
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json"
        }

    def get_status(self):
        """Check whether HubSpot is connected."""

        try:
            response = requests.get(
                f"{HUBSPOT_BASE_URL}/crm/v3/objects/contacts",
                headers=self.get_headers(),
                params={"limit": 1},
                timeout=30
            )

            if response.status_code == 401:
                raise RuntimeError(
                    "HubSpot token is invalid or expired."
                )

            if response.status_code == 403:
                raise RuntimeError(
                    "HubSpot token does not have contact read permission."
                )

            response.raise_for_status()

            return {
                "configured": True,
                "connected": True,
                "message": "HubSpot connected successfully"
            }

        except requests.RequestException as exc:
            raise RuntimeError(
                f"HubSpot connection error: {exc}"
            ) from exc

    def get_contacts(self, limit=100):
        """Fetch contacts from HubSpot."""

        limit = min(max(int(limit), 1), 100)

        try:
            response = requests.get(
                f"{HUBSPOT_BASE_URL}/crm/v3/objects/contacts",
                headers=self.get_headers(),
                params={
                    "limit": limit,
                    "properties": (
                        "firstname,lastname,email,phone,"
                        "company,jobtitle,website"
                    )
                },
                timeout=30
            )

            if response.status_code == 401:
                raise RuntimeError(
                    "HubSpot authentication failed."
                )

            if response.status_code == 403:
                raise RuntimeError(
                    "Missing HubSpot contact read permission."
                )

            response.raise_for_status()

            return response.json().get("results", [])

        except requests.RequestException as exc:
            raise RuntimeError(
                f"Unable to fetch HubSpot contacts: {exc}"
            ) from exc

    def normalize_contact(self, contact):
        """Convert HubSpot contact into SalesGenie CRM format."""

        properties = contact.get("properties", {})

        first_name = properties.get("firstname") or ""
        last_name = properties.get("lastname") or ""

        return {
            "external_id": str(contact["id"]),
            "company_name": (
                properties.get("company") or "Unknown Company"
            ),
            "contact_name": (
                f"{first_name} {last_name}".strip() or None
            ),
            "contact_title": properties.get("jobtitle"),
            "email": properties.get("email"),
            "phone": properties.get("phone"),
            "website": properties.get("website"),
            "lead_status": "New",
            "notes": "Imported from HubSpot"
        }

    def pull_contacts(self, db, limit=100):
        """Fetch HubSpot contacts and synchronize with PostgreSQL."""

        contacts = self.get_contacts(limit)

        normalized_records = [
            self.normalize_contact(contact)
            for contact in contacts
        ]

        result = sync_contacts(
            db,
            "hubspot",
            normalized_records
        )

        return {
            "crm_platform": "hubspot",
            "contacts_fetched": len(contacts),
            "sync_result": result
        }


hubspot_service = HubSpotService()
