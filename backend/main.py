import os
from datetime import date, datetime, timezone
from backend import auth, product_catalog
from backend.routers import workspace
from fastapi import APIRouter
from sqlalchemy.exc import IntegrityError
from backend.database import ensure_schema

import csv
import io
from contextlib import asynccontextmanager
from typing import List, Optional
from backend.routers import hubspot
from fastapi import Depends, FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sqlalchemy import func, or_, update
from sqlalchemy.orm import Session

from backend import models
from backend import schemas
from backend.routers import outreach
from backend.routers import scoring
from backend.routers import crm, conversations, sales_dashboard

from backend.database import Base, SessionLocal, engine, get_db
from backend.intelligence import generate_insight


# =========================================================
# SAMPLE LEADS
# =========================================================

SEED = [
    dict(
        company_name="TechCorp Solutions",
        industry="Enterprise Software",
        contact_name="Sarah Johnson",
        contact_title="CTO",
        email="sarah.johnson@techcorp.com",
        company_size="250-500",
        annual_revenue="$45M - $60M",
        location="San Francisco, CA",
        funding_stage="Series C",
        tech_stack=[
            "AWS", "Python", "React", "Node.js",
            "Kubernetes", "PostgreSQL"
        ],
        lead_status="Qualified"
    ),
    dict(
        company_name="InnovateAI Labs",
        industry="Software",
        contact_name="Mark Chen",
        contact_title="VP Sales",
        email="mark@innovateai.io",
        company_size="50-100",
        annual_revenue="$8M - $12M",
        location="Austin, TX",
        funding_stage="Series A",
        tech_stack=["GCP", "Python", "Docker"],
        lead_status="Contacted"
    ),
    dict(
        company_name="DataFlow Systems",
        industry="Software",
        contact_name="Emily Davis",
        contact_title="CEO",
        email="emily@dataflow.dev",
        company_size="10-50",
        annual_revenue="$2M - $5M",
        location="Seattle, WA",
        funding_stage="Seed",
        tech_stack=["Azure", "Kafka", "Snowflake"],
        lead_status="New"
    ),
    dict(
        company_name="CloudScale Inc.",
        industry="Finance",
        contact_name="Robert Lee",
        contact_title="Head of IT",
        email="robert@cloudscale.com",
        company_size="1000+",
        annual_revenue="$200M+",
        location="New York, NY",
        funding_stage="Public",
        tech_stack=["AWS", "Terraform", "Docker"],
        lead_status="New"
    ),
]


# =========================================================
# REQUEST SCHEMAS FOR MILESTONE 2
# =========================================================

class TrainRequest(BaseModel):
    source: str = "auto"


class OutreachGenerateRequest(BaseModel):
    tone: str = "professional"
    goal: str = "intro"


class OutreachEditRequest(BaseModel):
    email_subject: Optional[str] = None
    email_content: Optional[str] = None


class EventRequest(BaseModel):
    event_type: str
    campaign_id: Optional[int] = None


# =========================================================
# APPLICATION LIFESPAN
# =========================================================

@asynccontextmanager
async def lifespan(app: FastAPI):
    ensure_schema()
    yield


# =========================================================
# FASTAPI APPLICATION
# =========================================================

app = FastAPI(
    title="SalesGenie AI",
    description=(
        "AI Sales Assistant and Lead Intelligence Platform "
        "with CRM Integration and Conversation Intelligence."
    ),
    version="4.0.0",
    lifespan=lifespan
)

_cors_env = os.getenv("CORS_ORIGINS", "")
allowed_origins = [
    origin.strip().rstrip("/")
    for origin in _cors_env.split(",")
    if origin.strip() and origin.strip() != "*"
]
if not allowed_origins and not auth.production:
    allowed_origins = [
        "http://localhost:5173",
        "http://127.0.0.1:5173"
    ]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)


# =========================================================
# MILESTONE 3 - ROUTER REGISTRATION
# =========================================================

 
private = APIRouter(dependencies=[Depends(auth.current_user)])
private.include_router(crm.router)
private.include_router(conversations.router)
private.include_router(sales_dashboard.router)
private.include_router(hubspot.router, dependencies=[Depends(auth.admin)])
app.include_router(auth.router)
app.include_router(workspace.router)
app.include_router(product_catalog.router)

@app.get("/health")
def health(db=Depends(get_db)):
    from sqlalchemy import text
    return {"status": "ok", "schema_version": db.scalar(text("SELECT MAX(version) FROM schema_versions"))}

# =========================================================
# COMMON HELPER FUNCTIONS
# =========================================================

def get_lead_or_404(
    db: Session,
    lead_id: int
) -> models.Lead:

    lead = db.get(models.Lead, lead_id)

    if not lead:
        raise HTTPException(
            status_code=404,
            detail="Lead not found"
        )

    return lead


def get_campaign_or_404(
    db: Session,
    campaign_id: int
) -> models.OutreachCampaign:

    campaign = db.get(
        models.OutreachCampaign,
        campaign_id
    )

    if campaign is None:
        raise HTTPException(
            status_code=404,
            detail="Outreach campaign not found"
        )

    return campaign


def check_status(status: str):

    if status not in models.STAGES:
        raise HTTPException(
            status_code=422,
            detail=f"lead_status must be one of {models.STAGES}"
        )


# =========================================================
# MILESTONE 1: BASIC ROUTES
# =========================================================

@private.get("/api/stages")
def stages():
    return models.STAGES


@private.get("/api/stats")
def stats(db: Session = Depends(get_db)):

    by_status = dict(
        db.query(
            models.Lead.lead_status,
            func.count()
        )
        .group_by(models.Lead.lead_status)
        .all()
    )

    leads = db.query(models.Lead).all()

    scores = [
        lead.latest_score
        for lead in leads
        if lead.latest_score is not None
    ]

    return {
        "total": len(leads),
        "by_status": by_status,
        "analyzed": len(scores),
        "avg_score": (
            round(sum(scores) / len(scores), 1)
            if scores else None
        ),
        "hot": sum(
            1 for lead in leads
            if lead.latest_priority == "Hot"
        )
    }


# =========================================================
# MILESTONE 1: LEAD MANAGEMENT
# =========================================================

@private.get(
    "/api/leads",
    response_model=List[schemas.LeadOut]
)
def list_leads(
    q: Optional[str] = None,
    status: Optional[str] = None,
    db: Session = Depends(get_db)
):

    query = db.query(models.Lead)

    if q:
        like = f"%{q}%"

        query = query.filter(
            or_(
                models.Lead.company_name.ilike(like),
                models.Lead.contact_name.ilike(like),
                models.Lead.industry.ilike(like),
                models.Lead.email.ilike(like)
            )
        )

    if status:
        query = query.filter(
            models.Lead.lead_status == status
        )

    return query.order_by(
        models.Lead.updated_at.desc()
    ).all()


@private.post(
    "/api/leads",
    response_model=schemas.LeadOut,
    status_code=201
)
def create_lead(
    payload: schemas.LeadCreate,
    db: Session = Depends(get_db)
):

    check_status(payload.lead_status)

    lead = models.Lead(
        **payload.model_dump()
    )

    if lead.lead_status not in ("Closed Won","Closed Lost"):
        lead.entry_features = scoring.extract_features(lead, {})
    else:
        lead.outcome_date = datetime.now(timezone.utc).date()
    db.add(lead)
    db.commit()
    db.refresh(lead)

    return lead


@private.get(
    "/api/leads/{lead_id}",
    response_model=schemas.LeadOut
)
def get_lead(
    lead_id: int,
    db: Session = Depends(get_db)
):

    return get_lead_or_404(db, lead_id)


@private.put(
    "/api/leads/{lead_id}",
    response_model=schemas.LeadOut
)
def update_lead(
    lead_id: int,
    payload: schemas.LeadCreate,
    db: Session = Depends(get_db)
):

    check_status(payload.lead_status)

    lead = get_lead_or_404(db, lead_id)

    if payload.lead_status != lead.lead_status:
        lead.outcome_date = datetime.now(timezone.utc).date() if payload.lead_status in ("Closed Won","Closed Lost") else None
    for key, value in payload.model_dump().items():
        setattr(lead, key, value)

    db.commit()
    db.refresh(lead)

    return lead


@private.delete(
    "/api/leads/{lead_id}",
    status_code=204
)
def delete_lead(
    lead_id: int,
    db: Session = Depends(get_db)
):

    lead = get_lead_or_404(db, lead_id)

    db.delete(lead)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "This lead has linked deals, CRM mappings or meetings. Retain it for history.")


# =========================================================
# MILESTONE 1: CSV IMPORT
# =========================================================

@private.post("/api/leads/import")
async def import_csv(
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):

    content = await file.read(4*1024*1024+1)
    if len(content)>4*1024*1024:
        raise HTTPException(413,"Maximum file size is 4 MiB.")
    raw = content.decode(
        "utf-8-sig",
        errors="replace"
    )

    imported = 0
    skipped = []

    for i, row in enumerate(
        csv.DictReader(io.StringIO(raw)),
        start=2
    ):

        row = {
            (key or "").strip().lower():
            (value or "").strip()
            for key, value in row.items()
        }

        if not row.get("company_name"):
            skipped.append({
                "row": i,
                "reason": "missing company_name"
            })
            continue

        status = row.get("lead_status") or "New"

        if status not in models.STAGES:
            status = "New"

        stack = [
            item.strip()
            for item in row.get(
                "tech_stack", ""
            ).replace(";", ",").split(",")
            if item.strip()
        ]

        fields = {
            column: row.get(column) or None
            for column in (
                "company_name",
                "industry",
                "contact_name",
                "contact_title",
                "email",
                "phone",
                "website",
                "company_size",
                "annual_revenue",
                "location",
                "funding_stage",
                "notes"
            )
        }

        db.add(
            models.Lead(
                **fields,
                tech_stack=stack,
                lead_status=status
            )
        )

        imported += 1

    db.commit()

    return {
        "imported": imported,
        "skipped": skipped
    }


# =========================================================
# MILESTONE 1: LEAD INTELLIGENCE
# =========================================================

@private.get(
    "/api/leads/{lead_id}/intelligence",
    response_model=schemas.IntelligenceOut
)
def get_intelligence(
    lead_id: int,
    db: Session = Depends(get_db)
):

    lead = get_lead_or_404(db, lead_id)

    return {
        "insight": (
            lead.insights[0]
            if lead.insights else None
        ),
        "score": (
            lead.scores[0]
            if lead.scores else None
        )
    }


# =========================================================
# MILESTONE 2: ML MODEL INFORMATION
# =========================================================

@private.get("/api/scoring/model")
def get_model_info(db=Depends(get_db)):

    try:
        return scoring.model_info(db)

    except (FileNotFoundError, RuntimeError):
        try:
            scoring.train(db, source="synthetic")
            return scoring.model_info(db)

        except Exception as exc:
            raise HTTPException(
                status_code=500,
                detail=str(exc)
            )


@private.post("/api/scoring/train", dependencies=[Depends(auth.manager)])
def train_scoring_model(
    payload: TrainRequest,
    db: Session = Depends(get_db)
):

    try:
        return scoring.train(
            db=db,
            source=payload.source
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc)
        )


# =========================================================
# MILESTONE 2: LEAD ANALYSIS
# =========================================================

@private.post("/api/leads/{lead_id}/analyze")
def analyze_lead(
    lead_id: int,
    db: Session = Depends(get_db)
):

    lead = get_lead_or_404(db, lead_id)

    try:
        insight_data = generate_insight(lead)

        insight = models.CompanyInsight(
            lead_id=lead.lead_id,
            **insight_data
        )

        db.add(insight)
        db.commit()
        db.refresh(insight)

        score = scoring.rescore(db, lead)
        db.refresh(score)

        return {
            "insight": insight,
            "score": score
        }

    except Exception as exc:
        db.rollback()

        raise HTTPException(
            status_code=500,
            detail=str(exc)
        )


# =========================================================
# MILESTONE 2: LEAD QUALIFICATION
# =========================================================

@private.get("/api/leads/{lead_id}/qualification")
def get_qualification(
    lead_id: int,
    db: Session = Depends(get_db)
):

    lead = get_lead_or_404(db, lead_id)

    score = (
        db.query(models.LeadScore)
        .filter(
            models.LeadScore.lead_id == lead_id
        )
        .order_by(
            models.LeadScore.generated_at.desc()
        )
        .first()
    )

    if score is None:
        score = scoring.rescore(db, lead)
        db.refresh(score)

    return {
        "lead_id": lead_id,
        "lead_score": score.lead_score,
        "conversion_probability": score.conversion_probability,
        "priority_level": score.priority_level,
        "qualification_status": score.qualification_status,
        "scoring_method": score.scoring_method,
        "ml_probability": score.ml_probability,
        "model_version": score.model_version,
        "model_drivers": score.model_drivers,
        "factors": score.factors
    }


# =========================================================
# MILESTONE 2: GENERATE OUTREACH EMAIL
# =========================================================

@private.post(
    "/api/leads/{lead_id}/outreach/generate",
    status_code=201
)
def generate_outreach(
    lead_id: int,
    payload: OutreachGenerateRequest = OutreachGenerateRequest(),
    db: Session = Depends(get_db)
):

    lead = get_lead_or_404(db, lead_id)

    try:
        generated = outreach.generate_email(
            lead,
            tone=payload.tone,
            goal=payload.goal
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc)
        )

    campaign = models.OutreachCampaign(
        lead_id=lead_id,
        channel="email",
        email_subject=generated["email_subject"],
        email_content=generated["email_content"],
        alt_subjects=generated.get("alt_subjects", []),
        tone=generated.get("tone", payload.tone),
        goal=generated.get("goal", payload.goal),
        source=generated.get("source", "template"),
        quality=generated.get("quality", {}),
        campaign_status="Draft"
    )

    db.add(campaign)
    db.commit()
    db.refresh(campaign)

    return campaign


# =========================================================
# MILESTONE 2: EDIT OUTREACH EMAIL
# =========================================================

@private.put("/api/outreach/{campaign_id}")
def edit_outreach(
    campaign_id: int,
    payload: OutreachEditRequest,
    db: Session = Depends(get_db)
):

    campaign = get_campaign_or_404(
        db,
        campaign_id
    )

    if campaign.campaign_status != "Draft":
        raise HTTPException(
            status_code=409,
            detail="Only draft campaigns can be edited"
        )

    updates = payload.model_dump(
        exclude_unset=True
    )

    for field, value in updates.items():
        setattr(campaign, field, value)

    db.commit()
    db.refresh(campaign)

    return campaign


# =========================================================
# MILESTONE 2: SEND OUTREACH EMAIL
# =========================================================

@private.post("/api/outreach/{campaign_id}/send")
def send_outreach(
    campaign_id: int,
    db: Session = Depends(get_db)
):

    campaign = get_campaign_or_404(
        db,
        campaign_id
    )

    lead = get_lead_or_404(
        db,
        campaign.lead_id
    )

    if campaign.campaign_status != "Draft":
        raise HTTPException(
            status_code=409,
            detail="Campaign has already been sent"
        )

    if not os.getenv("RESEND_API_KEY") and not os.getenv("SMTP_HOST"):
        raise HTTPException(409,"Email delivery is unavailable (configure RESEND_API_KEY or SMTP_HOST). The message remains a draft.")
    # Durably reserve delivery before contacting the mail provider, including across workers.
    claim=db.execute(update(models.OutreachCampaign).where(
        models.OutreachCampaign.campaign_id==campaign_id,
        models.OutreachCampaign.campaign_status=="Draft"
    ).values(campaign_status="Queued"))
    if claim.rowcount!=1:
        db.rollback()
        raise HTTPException(409,"This message is already processing.")
    db.commit()
    try:
        delivery=outreach.deliver(lead,campaign)
    except Exception:
        campaign.campaign_status="Failed"
        campaign.delivery="unconfirmed"
        db.commit()
        raise HTTPException(502,"Email delivery could not be confirmed. Check the mail provider before retrying.")
    if delivery not in ("smtp", "resend"):
        campaign.campaign_status="Draft"
        db.commit()
        raise HTTPException(409,"Email delivery is unavailable. The message remains a draft.")
    campaign.delivery=delivery
    outreach.record_event(db,lead,"sent",campaign)
    return campaign


# =========================================================
# MILESTONE 2: OUTREACH ANALYTICS
# Keep this route BEFORE /api/outreach/{campaign_id}
# =========================================================

@private.get("/api/outreach/analytics")
def get_outreach_analytics(
    db: Session = Depends(get_db)
):

    return outreach.analytics(db)


# =========================================================
# MILESTONE 2: GET ALL OUTREACH CAMPAIGNS FOR A LEAD
# =========================================================

@private.get("/api/leads/{lead_id}/outreach/campaigns")
def get_lead_campaigns(
    lead_id: int,
    db: Session = Depends(get_db)
):

    get_lead_or_404(db, lead_id)

    return (
        db.query(models.OutreachCampaign)
        .filter(
            models.OutreachCampaign.lead_id == lead_id
        )
        .order_by(
            models.OutreachCampaign.created_at.desc()
        )
        .all()
    )


# =========================================================
# MILESTONE 2: GET OUTREACH CAMPAIGN
# =========================================================

@private.get("/api/outreach/{campaign_id}")
def get_outreach(
    campaign_id: int,
    db: Session = Depends(get_db)
):

    return get_campaign_or_404(
        db,
        campaign_id
    )


# =========================================================
# MILESTONE 2: ENGAGEMENT EVENT TRACKING
# =========================================================

@private.post(
    "/api/leads/{lead_id}/events",
    status_code=201
)
def create_engagement_event(
    lead_id: int,
    payload: EventRequest,
    db: Session = Depends(get_db)
):

    lead = get_lead_or_404(db, lead_id)

    if payload.event_type not in models.EVENT_TYPES:
        raise HTTPException(
            status_code=422,
            detail=f"event_type must be one of {models.EVENT_TYPES}"
        )

    campaign = None

    if payload.campaign_id is not None:

        campaign = get_campaign_or_404(
            db,
            payload.campaign_id
        )

        if campaign.lead_id != lead_id:
            raise HTTPException(
                status_code=422,
                detail="Campaign does not belong to this lead"
            )

        if payload.event_type == "sent" and (campaign.sent_at or campaign.campaign_status!="Draft"):
            raise HTTPException(409,"Delivery already recorded.")
        if payload.event_type == "sent":
            campaign.delivery = "manual-confirmed"
        if not campaign.sent_at and payload.event_type != "sent":
            raise HTTPException(
                status_code=409,
                detail="Cannot track engagement before sending"
            )

    elif payload.event_type != "sent":
        raise HTTPException(
            status_code=422,
            detail="campaign_id is required for this event"
        )

    try:
        event = outreach.record_event(
            db,
            lead,
            payload.event_type,
            campaign
        )

        scoring.rescore(db, lead)

        db.refresh(event)

        return event

    except Exception as exc:
        db.rollback()

        raise HTTPException(
            status_code=500,
            detail=str(exc)
        )


# =========================================================
# MILESTONE 2: ENGAGEMENT SUMMARY
# =========================================================

@private.get("/api/leads/{lead_id}/engagement")
def get_lead_engagement(
    lead_id: int,
    db: Session = Depends(get_db)
):

    lead = get_lead_or_404(
        db,
        lead_id
    )

    return outreach.engagement_summary(lead)


# =========================================================
# MILESTONE 2: NEXT BEST ACTION
# =========================================================

@private.get("/api/leads/{lead_id}/recommendation")
def get_lead_recommendation(
    lead_id: int,
    db: Session = Depends(get_db)
):

    lead = get_lead_or_404(
        db,
        lead_id
    )

    return outreach.recommend_next_step(lead)


app.include_router(private)

# Production serves Vite assets and nested client routes from the same origin.
from pathlib import Path
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

dist = Path(__file__).resolve().parents[1] / "frontend" / "dist"
if (dist / "index.html").is_file():
    app.mount("/assets", StaticFiles(directory=dist / "assets"), name="assets")
    if (dist / "templates").is_dir():
        app.mount("/templates", StaticFiles(directory=dist / "templates"), name="templates")

    @app.get("/{path:path}", include_in_schema=False)
    def workspace_page(path: str):
        if path == "api" or path.startswith("api/") or "." in path.rsplit("/",1)[-1]:
            raise HTTPException(404,"Page unavailable.")
        return FileResponse(dist / "index.html",headers={"Cache-Control":"no-cache"})
