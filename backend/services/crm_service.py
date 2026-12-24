
from datetime import datetime
from sqlalchemy import func
from backend import models

SUPPORTED_CRM = {
    "salesforce",
    "hubspot",
    "generic"
}


def sync_contacts(db, platform: str, records: list) -> dict:

    if platform not in SUPPORTED_CRM:
        raise ValueError(
            f"Unsupported CRM platform. Choose one of {sorted(SUPPORTED_CRM)}"
        )

    created = 0
    updated = 0

    seen=set()
    for item in records:

        data = (
            item.model_dump()
            if hasattr(item, "model_dump")
            else dict(item)
        )

        external_id = str(data.pop("external_id"))

        if external_id in seen:
            raise ValueError(f"Duplicate CRM identifier: {external_id}")
        seen.add(external_id)
        status = data.get("lead_status")

        if status and status not in models.STAGES:
            raise ValueError(f"Unknown lead stage for {external_id}.")

        mappings = db.query(models.CRMContactMapping).filter_by(
            crm_platform=platform,
            external_id=external_id
        )
        leads = db.query(models.Lead)
        # A manager can view other representatives' records. A personal HubSpot
        # contact ID is only meaningful among the importing user's mappings.
        user = db.info.get("user")
        if platform == "hubspot" and user:
            mappings = mappings.filter_by(owner_id=user.id)
            leads = leads.filter_by(owner_id=user.id)
        mapping = mappings.first()

        lead = (
            db.get(models.Lead, mapping.lead_id)
            if mapping else None
        )

        email = (data.get("email") or "").strip()
        if platform == "hubspot" and lead and lead.email and email:
            current_email = lead.email.strip()
            if current_email and current_email.casefold() != email.casefold():
                raise ValueError(
                    f"HubSpot ID {external_id} is linked to a different email. "
                    "Check the HubSpot account or verify and edit the lead's email before syncing again."
                )

        if lead is None:
            if email:
                matches = leads.filter(
                    func.lower(func.trim(models.Lead.email)) == email.lower()
                ).limit(2).all()
                if len(matches) > 1:
                    raise ValueError(f"Several leads match the email for {external_id}. Resolve duplicates first.")
                lead = matches[0] if matches else None

            if lead:
                updated += 1

            else:
                lead = models.Lead(
                    company_name=data["company_name"]
                )
                db.add(lead)
                created += 1

        else:
            updated += 1

        fields = [
            "company_name",
            "industry",
            "contact_name",
            "contact_title",
            "email",
            "phone",
            "website",
            "notes"
        ]

        for key in fields:
            if key == "company_name" and lead.lead_id and data.get("company_name_inferred"):
                continue
            value = data.get(key)
            if value and value.strip():
                setattr(lead, key, value.strip())

        status = status or lead.lead_status or "New"
        if lead.lead_status != status:
            lead.outcome_date = datetime.utcnow().date() if status in ("Closed Won","Closed Lost") else None
        if lead.lead_id is None and status not in ("Closed Won","Closed Lost"):
            from backend.routers.scoring import extract_features
            lead.entry_features=extract_features(lead,{})
        lead.lead_status = status

        db.flush()

        if mapping is None:

            mapping = models.CRMContactMapping(
                lead_id=lead.lead_id,
                crm_platform=platform,
                external_id=external_id
            )

            db.add(mapping)

        else:
            mapping.lead_id = lead.lead_id
            mapping.last_synced_at = datetime.utcnow()
            mapping.sync_status = "synced"

    log = models.CRMSyncLog(
        crm_platform=platform,
        direction="inbound",
        status="success",
        records_received=len(records),
        records_created=created,
        records_updated=updated
    )

    db.add(log)
    db.commit()

    return {
        "platform": platform,
        "status": "success",
        "records_received": len(records),
        "records_created": created,
        "records_updated": updated,
        "sync_id": log.sync_id
    }
