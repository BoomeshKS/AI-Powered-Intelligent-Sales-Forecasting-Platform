
from fastapi import HTTPException
from sqlalchemy.orm import Session

from backend import models


# Fetch a lead using its ID.
# If the lead does not exist, return HTTP 404.
def get_lead_or_404(db: Session, lead_id: int) -> models.Lead:
    lead = db.get(models.Lead, lead_id)

    if not lead:
        raise HTTPException(
            status_code=404,
            detail="Lead not found"
        )

    return lead


# Fetch an outreach campaign using its ID.
# If the campaign does not exist, return HTTP 404.
def get_campaign_or_404(
    db: Session,
    campaign_id: int
) -> models.OutreachCampaign:

    campaign = db.get(models.OutreachCampaign, campaign_id)

    if not campaign:
        raise HTTPException(
            status_code=404,
            detail="Campaign not found"
        )

    return campaign
