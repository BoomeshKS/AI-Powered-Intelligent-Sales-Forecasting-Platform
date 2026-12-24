from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from backend.database import get_db
from backend import models
from backend.schemas_m3 import ConversationCreate
from backend.services.conversation_service import summarize_transcript
from backend.services.transcription_service import transcribe_audio, transcription_configured
from backend.services.followup_service import generate_followup

router = APIRouter(prefix="/api/conversations", tags=["Milestone 3 - Conversation Intelligence"])


class DealPredictionRequest(BaseModel):
    lead_id: int
    transcript: str = Field(min_length=20, max_length=18000)



@router.get("/capabilities")
def conversation_capabilities():
    """Capabilities consumed by the existing frontend Meeting Intake screen."""
    return {"transcription_configured": transcription_configured()}


@router.post("/transcribe")
async def transcribe_recording(file: UploadFile = File(...)):
    try:
        content = await file.read(24*1024*1024+1)
        return transcribe_audio(file.filename or "recording", content)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    finally:
        await file.close()


@router.post("/summarize", status_code=201)
def create_summary(payload: ConversationCreate, db: Session = Depends(get_db)):
    if db.get(models.Lead, payload.lead_id) is None:
        raise HTTPException(status_code=404, detail="Lead not found")
    try:
        result = summarize_transcript(payload.transcript)
        conversation = models.SalesConversation(
            lead_id=payload.lead_id, title=payload.title, meeting_type=payload.meeting_type,
            transcript=payload.transcript, summary=result["summary"],
            key_points=result["key_points"], action_items=result["action_items"],
            sentiment=result["sentiment"], outcome=result["outcome"], source=result["source"]
        )
        db.add(conversation)
        from datetime import datetime, timezone
        from backend.ledger import FollowUp
        actions = result.get("action_items") or [{"task":"Review the meeting and confirm the next step."}]
        for action in actions[:8]:
            title = action.get("task") if isinstance(action,dict) else str(action)
            if title:
                db.add(FollowUp(lead_id=payload.lead_id,title=title[:500],due=datetime.now(timezone.utc).date(),
                                evidence=f"Meeting: {payload.title or 'Sales conversation'}"))
        db.commit()
        db.refresh(conversation)
        return conversation
    except ValueError as exc:
        db.rollback()
        raise HTTPException(status_code=422, detail=str(exc))
    except Exception as exc:
        db.rollback()
        raise HTTPException(status_code=500, detail="The meeting could not be saved.")


@router.get("")
def list_conversations(lead_id: int = None, limit: int = 50, db: Session = Depends(get_db)):
    query = db.query(models.SalesConversation)
    if lead_id is not None:
        query = query.filter(models.SalesConversation.lead_id == lead_id)
    return query.order_by(models.SalesConversation.created_at.desc()).limit(max(1, min(limit, 200))).all()


@router.get("/{conversation_id}/followup")
def conversation_followup(conversation_id: int, db: Session = Depends(get_db)):
    item = db.get(models.SalesConversation, conversation_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return generate_followup(item)


@router.post("/predict-deal")
def predict_deal_from_conversation(payload: DealPredictionRequest, db: Session = Depends(get_db)):
    """Combine the existing lead conversion score with transcript intelligence.

    The probability is the existing lead model score; transcript sentiment and
    objections are contextual evidence, not inputs to a separately trained model.
    """
    lead = db.get(models.Lead, payload.lead_id)
    if lead is None:
        raise HTTPException(status_code=404, detail="Lead not found")
    if lead.latest_score is None:
        raise HTTPException(status_code=409, detail="Score this lead first to generate a conversion probability.")
    try:
        conversation = summarize_transcript(payload.transcript)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    base_score = max(0.0, min(100.0, float(lead.latest_score)))
    sentiment = conversation.get("sentiment", "neutral")
    objections = [x for x in conversation.get("key_points", []) if x.startswith("Concern / objection:")]
    actions = conversation.get("action_items", [])
    # Transparent heuristic overlay: it is deliberately NOT described as a calibrated probability.
    sentiment_adjustment = {"positive": 5.0, "neutral": 0.0, "mixed": -3.0, "negative": -8.0}.get(sentiment, 0.0)
    objection_adjustment = min(15.0, len(objections) * 5.0)
    action_adjustment = min(5.0, len(actions) * 1.5)
    readiness = max(0.0, min(100.0, base_score + sentiment_adjustment - objection_adjustment + action_adjustment))
    return {
        "lead_id": lead.lead_id,
        "company_name": lead.company_name,
        "lead_model_score": round(base_score, 1),
        "predicted_deal_readiness_score": round(readiness, 1),
        "prediction_label": "Higher readiness" if readiness >= 70 else "Moderate readiness" if readiness >= 40 else "Lower readiness",
        "transcript_sentiment": sentiment,
        "conversation_summary": conversation.get("summary", ""),
        "concerns_objections": objections,
        "action_items": actions,
        "transcript_analysis_source": conversation.get("source", "unknown"),
        "score_method": "transparent heuristic overlay on the existing lead score",
        "score_factors": {"sentiment_adjustment": sentiment_adjustment, "objection_adjustment": -objection_adjustment, "action_item_adjustment": action_adjustment},
        "limitations": "This readiness score is a heuristic, not a trained transcript-to-deal probability. It is not calibrated against closed-won/closed-lost outcomes and must not be presented as a validated probability."
    }


@router.get("/{conversation_id}")
def get_conversation(conversation_id: int, db: Session = Depends(get_db)):
    item = db.get(models.SalesConversation, conversation_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return item

@router.post("/{conversation_id}/draft", status_code=201)
def draft_follow_up(conversation_id: int, db: Session = Depends(get_db)):
    meeting = get_conversation(conversation_id, db)
    lead = db.get(models.Lead, meeting.lead_id)
    if lead is None:
        raise HTTPException(404, "The linked lead is no longer available.")
    tasks = [item.get("task") if isinstance(item, dict) else item
             for item in (meeting.action_items or [])]
    next_steps = "\n".join(f"- {task}" for task in tasks if isinstance(task, str) and task.strip())
    name = (lead.contact_name or "").split()
    body = f"Hi {name[0] if name else 'there'},\n\nThanks for taking the time to meet.\n\n{meeting.summary or ''}"
    if next_steps:
        body += f"\n\nNext steps we discussed:\n{next_steps}"
    body += "\n\nPlease let me know if I missed anything."
    draft = models.OutreachCampaign(
        lead_id=lead.lead_id, channel="email", campaign_status="Draft",
        email_subject=f"Follow-up on {meeting.title or 'our meeting'}"[:300],
        email_content=body, goal="follow_up", source="meeting", tone="professional",
    )
    db.add(draft)
    db.commit()
    db.refresh(draft)
    return draft
