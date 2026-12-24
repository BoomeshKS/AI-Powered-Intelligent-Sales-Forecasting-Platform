
import os
import sys
import tempfile

# Create a temporary directory for testing
_tmp = tempfile.mkdtemp()

# Use a separate SQLite database for tests
os.environ["DATABASE_URL"] = os.environ.get("SALESGENIE_TEST_DATABASE_URL", f"sqlite:///{_tmp}/test.db")

# Store ML models in a temporary folder
os.environ["MODEL_DIR"] = f"{_tmp}/models"

# Disable external AI and email services during testing
os.environ["APP_ENV"] = "development"
os.environ["LLM_PROVIDER"] = "none"
for key in (
    "SMTP_HOST", "RESEND_API_KEY", "RESEND_FROM",
    "GEMINI_API_KEY", "OPENAI_API_KEY", "GROQ_API_KEY", "HUBSPOT_ACCESS_TOKEN",
    "CORS_ORIGINS", "COOKIE_SAMESITE", "COOKIE_SECURE",
):
    os.environ[key] = ""

# Add the backend folder to Python's import path
sys.path.insert(
    0,
    os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
)

import pytest
from fastapi.testclient import TestClient

from backend.main import app


# Create a reusable FastAPI test client
@pytest.fixture(scope="session")
def client():
    with TestClient(app) as c:
        c.headers["X-SalesGenie-Request"] = "1"
        data = {"email":"test@example.org","name":"Test Manager","password":"test-password-2026"}
        assert c.post("/api/auth/register",json=data).status_code == 201
        from backend.accounts import User
        from backend.database import SessionLocal
        with SessionLocal() as db:
            db.query(User).filter_by(email=data["email"]).update({"role":"manager"})
            db.commit()
        login=c.post("/api/auth/login",json={k:data[k] for k in ("email","password")})
        assert login.status_code == 200, login.text
        c.headers["Authorization"]="Bearer "+login.json()["access_token"]
        yield c


# Create a sample lead for API tests
@pytest.fixture()
def lead_id(client):
    response = client.post(
        "/api/leads",
        json={
            "company_name": "Acme Robotics",
            "industry": "Manufacturing",
            "contact_name": "Dana Whit",
            "contact_title": "VP Operations",
            "email": "dana@acme.example",
            "company_size": "500-1000",
            "annual_revenue": "$90M",
            "funding_stage": "Series B",
            "tech_stack": ["AWS", "Python", "Docker"]
        }
    )

    assert response.status_code == 201

    return response.json()["lead_id"]
