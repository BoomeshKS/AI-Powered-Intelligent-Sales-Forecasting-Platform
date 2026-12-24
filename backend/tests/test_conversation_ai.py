"""Focused tests for the SalesGenie AI module (run with pytest)."""
import os
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))

import backend.services.conversation_service as conversation_service
import backend.services.transcription_service as transcription_service
import backend.services.followup_service as followup_service


def test_conversation_analysis_maps_structured_fields():
    fake = {
        "summary": "Customer wants a demo but raised a pricing concern.",
        "requirements": ["Product demonstration"],
        "interests": ["Automation features"],
        "concerns_objections": ["Pricing is high"],
        "key_points": ["Decision depends on budget approval"],
        "action_items": [{"task": "Send demo invitation", "owner": "Alex", "due_date": "Friday"}],
        "sentiment": "mixed", "outcome": "Demo requested"
    }
    with patch.object(conversation_service.llm, "generate_json", return_value=(fake, "gemini")):
        result = conversation_service.summarize_transcript("Customer: We need a product demo. Pricing is high.")
    assert result["sentiment"] == "mixed"
    assert any(x.startswith("Requirement:") for x in result["key_points"])
    assert result["action_items"][0]["owner"] == "Alex"


def test_action_items_not_invented_on_fallback():
    with patch.object(conversation_service.llm, "generate_json", return_value=(None, "none")):
        result = conversation_service.summarize_transcript("Customer and salesperson discussed the product and its features.")
    assert result["action_items"] == []
    assert result["source"] == "extractive-fallback"


def test_transcription_requires_api_key(monkeypatch):
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    try:
        transcription_service.transcribe_audio("call.wav", b"audio")
        assert False, "Expected configuration error"
    except RuntimeError as exc:
        assert "GROQ_API_KEY" in str(exc)


def test_followup_has_safe_fallback():
    meeting = SimpleNamespace(conversation_id=7, title="Discovery", meeting_type="Discovery",
        summary="Customer requested information.", key_points=[], action_items=[], transcript="Customer requested more information.")
    with patch.object(followup_service.llm, "generate_json", return_value=(None, "none")):
        result = followup_service.generate_followup(meeting)
    assert result["conversation_id"] == 7
    assert result["source"] == "template-fallback"
    assert result["next_action"]


def test_conversation_api_workflow(client):
    lead_response = client.post("/api/leads", json={"company_name": "Conversation Test Co"})
    assert lead_response.status_code == 201
    lead_id = lead_response.json()["lead_id"]

    created = client.post("/api/conversations/summarize", json={
        "lead_id": lead_id,
        "title": "Discovery call",
        "meeting_type": "Discovery",
        "transcript": "Customer: We need a product demonstration. Salesperson: I will send the product guide."
    })
    assert created.status_code == 201
    conversation_id = created.json()["conversation_id"]
    assert created.json()["summary"]

    assert client.get("/api/conversations").status_code == 200
    assert client.get(f"/api/conversations/{conversation_id}").status_code == 200
    followup = client.get(f"/api/conversations/{conversation_id}/followup")
    assert followup.status_code == 200
    assert followup.json()["next_action"]
    assert client.get("/api/conversations/capabilities").status_code == 200
