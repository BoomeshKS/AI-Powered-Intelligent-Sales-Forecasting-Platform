from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field


# =========================================================
# LEAD SCHEMAS
# =========================================================

class LeadBase(BaseModel):

    source: str = Field(default="Direct", min_length=1,max_length=100)
    company_name: str = Field(
        min_length=1,
        max_length=200
    )

    industry: Optional[str] = None
    contact_name: Optional[str] = None
    contact_title: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    website: Optional[str] = None
    company_size: Optional[str] = None
    annual_revenue: Optional[str] = None
    location: Optional[str] = None
    funding_stage: Optional[str] = None

    tech_stack: List[str] = Field(
        default_factory=list
    )

    notes: Optional[str] = None
    lead_status: str = "New"


class LeadCreate(LeadBase):
    pass


class LeadOut(LeadBase):

    model_config = ConfigDict(
        protected_namespaces=(),        from_attributes=True
    )

    lead_id: int
    created_at: datetime
    updated_at: Optional[datetime] = None

    latest_score: Optional[int] = None
    latest_priority: Optional[str] = None


# =========================================================
# COMPANY INTELLIGENCE SCHEMA
# =========================================================

class InsightOut(BaseModel):

    model_config = ConfigDict(
        protected_namespaces=(),        from_attributes=True
    )

    insight_id: int
    lead_id: int

    business_needs: List[str] = Field(
        default_factory=list
    )

    opportunities: List[str] = Field(
        default_factory=list
    )

    industry_analysis: Optional[str] = None

    highlights: List[dict] = Field(
        default_factory=list
    )

    source: str = "rules"
    generated_at: datetime


# =========================================================
# MILESTONE 2: ML SCORE SCHEMA
# =========================================================

class ScoreOut(BaseModel):

    model_config = ConfigDict(
        protected_namespaces=(),        from_attributes=True
    )

    score_id: int
    lead_id: int

    lead_score: int
    conversion_probability: float

    priority_level: Optional[str] = None

    factors: List[dict] = Field(
        default_factory=list
    )

    # Milestone 2 fields
    qualification_status: Optional[str] = None
    scoring_method: Optional[str] = None
    ml_probability: Optional[float] = None
    model_version: Optional[str] = None

    model_drivers: Optional[List[dict]] = None

    generated_at: datetime


# =========================================================
# COMBINED INTELLIGENCE RESPONSE
# =========================================================

class IntelligenceOut(BaseModel):

    insight: Optional[InsightOut] = None
    score: Optional[ScoreOut] = None