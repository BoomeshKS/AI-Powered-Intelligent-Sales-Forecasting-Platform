
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


# CRM Lead Request Schema

class CRMLeadPayload(BaseModel):

    external_id: str = Field(
        min_length=1,
        max_length=200
    )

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
    lead_status: Optional[str] = None
    notes: Optional[str] = None
    company_name_inferred: bool = False


# CRM Synchronization Request

class CRMSyncRequest(BaseModel):

    records: List[CRMLeadPayload] = Field(
        default_factory=list, max_length=2000
    )


# Conversation Creation Request

class ConversationCreate(BaseModel):

    lead_id: int

    title: Optional[str] = None

    meeting_type: str = "meeting"

    transcript: str = Field(
        min_length=20, max_length=18000
    )

    source: str = "manual"


# Conversation Response Schema

class ConversationOut(BaseModel):

    conversation_id: int
    lead_id: int
    title: Optional[str]
    meeting_type: str
    summary: Optional[str]

    key_points: List[Any]
    action_items: List[Any]

    sentiment: Optional[str]
    outcome: Optional[str]

    source: str
    created_at: Any
