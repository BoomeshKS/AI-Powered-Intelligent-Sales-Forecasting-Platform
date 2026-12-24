
from backend import intelligence
from backend.routers import outreach
from backend.routers import scoring


# Test seniority detection
def test_seniority_word_boundaries():
    assert intelligence.seniority_level("Sales Coordinator") == 0
    assert intelligence.seniority_level("Director of Operations") == 2
    assert intelligence.seniority_level("CTO") == 3
    assert intelligence.seniority_level("Head of IT") == 2
    assert intelligence.seniority_level("Engineering Manager") == 1


# Test revenue parsing
def test_revenue_parsing():
    assert scoring.revenue_musd("$45M - $60M") == 52.5
    assert scoring.revenue_musd("$2B") == 2000
    assert scoring.revenue_musd("$500K") == 0.5
    assert scoring.revenue_musd("") == 0


# Test ML model accuracy using synthetic data
def test_model_meets_target_on_bootstrap_data(client):
    info = client.get("/api/scoring/model").json()

    assert info["trained_on"] == "synthetic"
    assert info["metrics"]["accuracy"] >= 0.85
    assert "synthetic" in info["note"].lower()


# Test CRM training validation
def test_crm_training_requires_enough_outcomes(client):
    response = client.post(
        "/api/scoring/train",
        json={"source": "crm"}
    )

    assert response.status_code == 422

    assert client.post(
        "/api/scoring/train",
        json={"source": "bogus"}
    ).status_code == 422


# Test lead analysis and qualification
def test_analyze_returns_qualification(client, lead_id):
    response = client.post(
        f"/api/leads/{lead_id}/analyze"
    )

    assert response.status_code == 200

    score = response.json()["score"]

    assert 1 <= score["lead_score"] <= 99

    assert score["qualification_status"] in (
        "Sales Qualified",
        "Marketing Qualified",
        "Unqualified"
    )

    assert score["scoring_method"] == "hybrid-ml"
    assert score["model_drivers"]

    qualification = client.get(
        f"/api/leads/{lead_id}/qualification"
    ).json()

    assert qualification["qualification_status"] == score["qualification_status"]


# Test email generation, editing and sending
def test_generate_edit_send_flow(client, lead_id):
    response = client.post(
        f"/api/leads/{lead_id}/outreach/generate",
        json={"tone": "friendly", "goal": "intro"}
    )

    assert response.status_code == 201

    campaign = response.json()

    assert campaign["campaign_status"] == "Draft"
    assert campaign["source"] == "template"

    assert "Dana" in campaign["email_content"]
    assert "Acme Robotics" in campaign["email_content"]

    assert campaign["quality"]["has_cta"]
    assert campaign["quality"]["personalised"]

    assert client.post(
        f"/api/leads/{lead_id}/outreach/generate",
        json={"tone": "x"}
    ).status_code == 422

    edit = client.put(
        f"/api/outreach/{campaign['campaign_id']}",
        json={"email_subject": "Hello Dana"}
    )

    assert edit.json()["email_subject"] == "Hello Dana"

    path = f"/api/outreach/{campaign['campaign_id']}"
    assert client.post(path+"/send").status_code == 409
    unsent = client.get(path).json()
    assert unsent["campaign_status"] == "Draft" and unsent["sent_at"] is None
    assert client.post(f"/api/leads/{lead_id}/events",json={"event_type":"sent","campaign_id":campaign["campaign_id"]}).status_code == 201
    assert client.get(path).json()["delivery"] == "manual-confirmed"
    assert client.put(path,json={"email_content":"x"}).status_code == 409


# Test engagement tracking and score updates
def test_engagement_raises_score_and_updates_recommendation(client, lead_id):
    campaign = client.post(
        f"/api/leads/{lead_id}/outreach/generate"
    ).json()

    campaign_id = campaign["campaign_id"]

    assert client.post(
        f"/api/leads/{lead_id}/events",
        json={"event_type": "opened", "campaign_id": campaign_id}
    ).status_code == 409

    client.post(f"/api/leads/{lead_id}/events",json={"event_type":"sent","campaign_id":campaign_id})

    before = client.get(
        f"/api/leads/{lead_id}/qualification"
    ).json()["lead_score"]

    assert client.post(
        f"/api/leads/{lead_id}/events",
        json={"event_type": "bogus"}
    ).status_code == 422

    for event_type in ("opened", "clicked", "replied"):
        response = client.post(
            f"/api/leads/{lead_id}/events",
            json={
                "event_type": event_type,
                "campaign_id": campaign_id
            }
        )

        assert response.status_code == 201

    after = client.get(
        f"/api/leads/{lead_id}/qualification"
    ).json()["lead_score"]

    assert after > before

    engagement = client.get(
        f"/api/leads/{lead_id}/engagement"
    ).json()

    assert engagement["counts"]["replied"] == 1
    assert engagement["reply_rate"] == 1.0

    assert client.get(
        f"/api/outreach/{campaign_id}"
    ).json()["campaign_status"] == "Replied"

    recommendation = client.get(
        f"/api/leads/{lead_id}/recommendation"
    ).json()

    assert "meeting" in recommendation["action"].lower()
    assert recommendation["urgency"] == "high"


# Test bounced email recommendation and lead protection
def test_bounce_recommendation_and_cross_lead_guard(client, lead_id):
    campaign_id = client.post(
        f"/api/leads/{lead_id}/outreach/generate"
    ).json()["campaign_id"]

    client.post(f"/api/leads/{lead_id}/events",json={"event_type":"sent","campaign_id":campaign_id})

    client.post(
        f"/api/leads/{lead_id}/events",
        json={
            "event_type": "bounced",
            "campaign_id": campaign_id
        }
    )

    recommendation = client.get(
        f"/api/leads/{lead_id}/recommendation"
    ).json()

    assert "verify" in recommendation["action"].lower()

    other = client.post(
        "/api/leads",
        json={"company_name": "Other Co"}
    ).json()["lead_id"]

    response = client.post(
        f"/api/leads/{other}/events",
        json={
            "event_type": "opened",
            "campaign_id": campaign_id
        }
    )

    assert response.status_code == 422


# Test handling of unknown IDs
def test_unknown_ids_404(client):
    assert client.post(
        "/api/leads/99999/outreach/generate"
    ).status_code == 404

    assert client.get(
        "/api/outreach/99999"
    ).status_code == 404

    assert client.get(
        "/api/leads/99999/recommendation"
    ).status_code == 404


# Test email quality checker
def test_analytics_and_quality_checker():
    class L:
        contact_name = "Sam Lee"
        company_name = "Zed"

    quality = outreach.quality_check(
        L(),
        "Act now",
        "Free guarantee"
    )

    assert quality["score"] < 60
    assert quality["spam_words"]
    assert not quality["has_cta"]


# Test outreach analytics endpoint
def test_analytics_endpoint(client):
    analytics = client.get(
        "/api/outreach/analytics"
    ).json()

    assert analytics["sent"] >= 1
    assert analytics["reply_rate"] is not None


# Test migration from Milestone 1 database to Milestone 2
def test_m1_database_upgrades_in_place(tmp_path):
    import sqlite3
    from sqlalchemy import create_engine, inspect
    from backend import database

    path = tmp_path / "old.db"

    connection = sqlite3.connect(path)

    connection.execute(
        "CREATE TABLE leads (lead_id INTEGER PRIMARY KEY, company_name VARCHAR(200) NOT NULL)"
    )

    connection.execute(
        "CREATE TABLE lead_scores (score_id INTEGER PRIMARY KEY, lead_id INTEGER NOT NULL, "
        "lead_score INTEGER NOT NULL, conversion_probability FLOAT NOT NULL, "
        "priority_level VARCHAR(10), factors JSON, generated_at DATETIME)"
    )

    connection.commit()
    connection.close()

    old_engine = database.engine

    try:
        database.engine = create_engine(f"sqlite:///{path}")

        database.ensure_schema()

        inspector = inspect(database.engine)

        assert "outreach_campaigns" in inspector.get_table_names()

        assert "qualification_status" in {
            column["name"]
            for column in inspector.get_columns("lead_scores")
        }

        assert "industry" in {
            column["name"]
            for column in inspector.get_columns("leads")
        }

    finally:
        database.engine = old_engine
