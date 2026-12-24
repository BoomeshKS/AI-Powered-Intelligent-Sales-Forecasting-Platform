
from datetime import datetime

from sqlalchemy import (
    Column,
    Integer,
    String,
    Float,
    Text,
    DateTime,
    ForeignKey,
    JSON
)
from sqlalchemy.orm import relationship

from backend.database import Base
from backend.accounts import Owned
from sqlalchemy import UniqueConstraint, Date, Index


# --------------------------------------------------
# CONSTANTS
# --------------------------------------------------

STAGES = [
    "New",
    "Contacted",
    "Qualified",
    "Proposal",
    "Negotiation",
    "Closed Won",
    "Closed Lost"
]

CAMPAIGN_STATUSES = [
    "Draft",
    "Sent",
    "Opened",
    "Clicked",
    "Replied",
    "Bounced"
]

EVENT_TYPES = [
    "sent",
    "opened",
    "clicked",
    "replied",
    "bounced"
]


# ==================================================
# MILESTONE 1 - LEAD MANAGEMENT
# ==================================================


# --------------------------------------------------
# LEAD MODEL
# --------------------------------------------------

class Lead(Owned, Base):
    __tablename__ = "leads"

    lead_id = Column(Integer, primary_key=True, index=True)

    source = Column(String(100), default="Direct")
    outcome_date = Column(Date)
    entry_features = Column(JSON)
    first_won_on = Column(Date)

    company_name = Column(String(200), nullable=False, index=True)

    industry = Column(String(120))
    contact_name = Column(String(120))
    contact_title = Column(String(120))
    email = Column(String(200))
    phone = Column(String(50))
    website = Column(String(200))

    company_size = Column(String(50))
    annual_revenue = Column(String(60))
    location = Column(String(120))
    funding_stage = Column(String(50))

    tech_stack = Column(JSON, default=list)
    notes = Column(Text)

    lead_status = Column(
        String(30),
        default="New",
        index=True
    )

    created_at = Column(DateTime, default=datetime.utcnow)

    updated_at = Column(
        DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow
    )

    insights = relationship(
        "CompanyInsight",
        back_populates="lead",
        cascade="all, delete-orphan",
        order_by="CompanyInsight.insight_id.desc()"
    )

    scores = relationship(
        "LeadScore",
        back_populates="lead",
        cascade="all, delete-orphan",
        order_by="LeadScore.score_id.desc()"
    )

    campaigns = relationship(
        "OutreachCampaign",
        back_populates="lead",
        cascade="all, delete-orphan",
        order_by="OutreachCampaign.campaign_id.desc()"
    )

    events = relationship(
        "EngagementEvent",
        back_populates="lead",
        cascade="all, delete-orphan",
        order_by="EngagementEvent.event_id"
    )

    @property
    def latest_score(self):
        return self.scores[0].lead_score if self.scores else None

    @property
    def latest_priority(self):
        return (
            self.scores[0].priority_level
            if self.scores else None
        )

    @property
    def latest_qualification(self):
        return (
            self.scores[0].qualification_status
            if self.scores else None
        )


# --------------------------------------------------
# COMPANY INSIGHT MODEL
# --------------------------------------------------

class CompanyInsight(Owned, Base):
    __tablename__ = "company_insights"

    insight_id = Column(Integer, primary_key=True)

    lead_id = Column(
        Integer,
        ForeignKey("leads.lead_id"),
        nullable=False,
        index=True
    )

    business_needs = Column(JSON, default=list)
    opportunities = Column(JSON, default=list)
    industry_analysis = Column(Text)
    highlights = Column(JSON, default=list)

    source = Column(String(20), default="rules")

    generated_at = Column(
        DateTime,
        default=datetime.utcnow
    )

    lead = relationship(
        "Lead",
        back_populates="insights"
    )


# ==================================================
# MILESTONE 2 - LEAD SCORING
# ==================================================


# --------------------------------------------------
# LEAD SCORING MODEL
# --------------------------------------------------

class LeadScore(Owned, Base):
    __tablename__ = "lead_scores"

    score_id = Column(Integer, primary_key=True)

    lead_id = Column(
        Integer,
        ForeignKey("leads.lead_id"),
        nullable=False,
        index=True
    )

    lead_score = Column(Integer, nullable=False)

    conversion_probability = Column(Float, nullable=False)

    priority_level = Column(String(10))

    factors = Column(JSON, default=list)

    generated_at = Column(
        DateTime,
        default=datetime.utcnow
    )

    # Milestone 2 additional fields

    qualification_status = Column(String(30))

    scoring_method = Column(String(20))

    ml_probability = Column(Float)

    model_version = Column(String(40))

    model_drivers = Column(JSON)

    lead = relationship(
        "Lead",
        back_populates="scores"
    )


# --------------------------------------------------
# OUTREACH CAMPAIGN MODEL
# --------------------------------------------------

class OutreachCampaign(Owned, Base):
    __tablename__ = "outreach_campaigns"

    campaign_id = Column(Integer, primary_key=True)

    lead_id = Column(
        Integer,
        ForeignKey("leads.lead_id"),
        nullable=False,
        index=True
    )

    channel = Column(String(20), default="email")

    email_subject = Column(String(300))

    email_content = Column(Text, nullable=False)

    alt_subjects = Column(JSON, default=list)

    tone = Column(String(20))

    goal = Column(String(30))

    source = Column(String(20), default="template")

    quality = Column(JSON, default=dict)

    campaign_status = Column(
        String(20),
        default="Draft",
        index=True
    )

    delivery = Column(String(20))

    created_at = Column(
        DateTime,
        default=datetime.utcnow
    )

    sent_at = Column(DateTime)
    opened_at = Column(DateTime)
    clicked_at = Column(DateTime)
    replied_at = Column(DateTime)

    lead = relationship(
        "Lead",
        back_populates="campaigns"
    )

    events = relationship(
        "EngagementEvent",
        back_populates="campaign",
        cascade="all, delete-orphan",
        order_by="EngagementEvent.event_id"
    )


# --------------------------------------------------
# ENGAGEMENT EVENT MODEL
# --------------------------------------------------

class EngagementEvent(Owned, Base):
    __tablename__ = "engagement_events"

    event_id = Column(Integer, primary_key=True)

    lead_id = Column(
        Integer,
        ForeignKey("leads.lead_id"),
        nullable=False,
        index=True
    )

    campaign_id = Column(
        Integer,
        ForeignKey("outreach_campaigns.campaign_id"),
        index=True
    )

    event_type = Column(String(20), nullable=False)

    occurred_at = Column(
        DateTime,
        default=datetime.utcnow
    )

    lead = relationship(
        "Lead",
        back_populates="events"
    )

    campaign = relationship(
        "OutreachCampaign",
        back_populates="events"
    )


# ==================================================
# MILESTONE 3 - CRM INTEGRATION
# ==================================================


# --------------------------------------------------
# CRM SYNC LOG MODEL
# --------------------------------------------------

class CRMSyncLog(Owned, Base):
    __tablename__ = "crm_sync_logs"

    sync_id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    crm_platform = Column(
        String(50),
        nullable=False
    )

    direction = Column(
        String(20),
        default="inbound"
    )

    status = Column(
        String(30),
        default="pending"
    )

    records_received = Column(
        Integer,
        default=0
    )

    records_created = Column(
        Integer,
        default=0
    )

    records_updated = Column(
        Integer,
        default=0
    )

    error_message = Column(Text)

    created_at = Column(
        DateTime,
        default=datetime.utcnow
    )


# --------------------------------------------------
# CRM CONTACT MAPPING MODEL
# --------------------------------------------------

class CRMContactMapping(Owned, Base):
    __tablename__ = "crm_contact_mappings"

    __table_args__ = (UniqueConstraint("owner_id", "crm_platform", "external_id"),)

    mapping_id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    lead_id = Column(
        Integer,
        ForeignKey("leads.lead_id"),
        nullable=False,
        index=True
    )

    crm_platform = Column(
        String(50),
        nullable=False
    )

    external_id = Column(
        String(200),
        nullable=False
    )

    sync_status = Column(
        String(30),
        default="synced"
    )

    last_synced_at = Column(
        DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow
    )

    created_at = Column(
        DateTime,
        default=datetime.utcnow
    )


# ==================================================
# MILESTONE 3 - CONVERSATION INTELLIGENCE
# ==================================================


# --------------------------------------------------
# SALES CONVERSATION MODEL
# --------------------------------------------------

class SalesConversation(Owned, Base):
    __tablename__ = "sales_conversations"

    conversation_id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    lead_id = Column(
        Integer,
        ForeignKey("leads.lead_id"),
        nullable=False,
        index=True
    )

    title = Column(String(250))

    meeting_type = Column(
        String(50),
        default="meeting"
    )

    transcript = Column(
        Text,
        nullable=False
    )

    summary = Column(Text)

    key_points = Column(
        JSON,
        default=list
    )

    action_items = Column(
        JSON,
        default=list
    )

    sentiment = Column(String(30))

    outcome = Column(Text)

    source = Column(
        String(50),
        default="manual"
    )

    created_at = Column(
        DateTime,
        default=datetime.utcnow
    )
