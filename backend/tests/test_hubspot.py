"""HubSpot contract tests. Every provider read is intercepted, no live contacts."""
from uuid import uuid4

import httpx
import pytest
from fastapi.testclient import TestClient

from backend import auth, models
from backend.accounts import LoginSession, User
from backend.database import SessionLocal
from backend.main import app
from backend.services.hubspot import CONTACTS_URL
from backend.services.hubspot_sessions import hubspot_sessions

CRM = "/api/integrations/crm"
HUBSPOT = CRM + "/hubspot"
PERSONAL = HUBSPOT + "/session"
LEGACY = "/api/integrations/hubspot"
PERSONAL_KEY = "mock-private-contact-token"
SERVER_KEY = "mock-admin-workspace-token"


@pytest.fixture(autouse=True)
def provider(monkeypatch):
    calls, responses = [], []

    async def read(_client, url, *, headers, params):
        assert url == CONTACTS_URL or url.startswith(CONTACTS_URL + "/")
        calls.append((url, headers["Authorization"], params))
        return responses.pop(0)

    monkeypatch.setattr(httpx.AsyncClient, "get", read)
    return calls, responses


def signed_in(role="salesperson", *, account=None, demo=False, local=False):
    if not account:
        account = {"email": f"{uuid4().hex}@example.test", "password": "mock-test-password"}
        with SessionLocal() as db:
            db.add(User(
                email=account["email"], name="Integration test", role=role, demo=demo,
                password_hash=auth.hasher.hash(account["password"]),
            ))
            db.commit()

    async def loopback(scope, receive, send):
        await app(dict(scope, client=("127.0.0.1", 51678)), receive, send)

    api = TestClient(
        loopback if local else app,
        base_url="http://localhost:5173" if local else "https://salesgenie.test",
        headers={"X-SalesGenie-Request": "1"},
    )
    login = api.post("/api/auth/login", json=account)
    assert login.status_code == 200
    api.headers["Authorization"] = "Bearer " + login.json()["access_token"]
    return api, account


def test_admin_status_read_and_import(client, provider, monkeypatch):
    calls, responses = provider
    api, _ = signed_in("admin")
    assert api.get(CRM + "/capabilities").json()["hubspot_access"] == "missing_token"
    assert api.get(HUBSPOT + "/status").status_code == 503
    monkeypatch.setenv("HUBSPOT_ACCESS_TOKEN", SERVER_KEY)
    assert api.get(CRM + "/capabilities").json()["hubspot_configured"]
    assert client.get(CRM + "/capabilities").json()["hubspot_access"] == "admin_required"
    for path in [HUBSPOT + "/status", HUBSPOT + "/contacts", LEGACY + "/contacts"]:
        assert client.get(path).status_code == 403
    assert client.post(HUBSPOT + "/pull").status_code == 403
    assert not calls

    responses.append(httpx.Response(200, json={"results": []}))
    assert api.get(HUBSPOT + "/status").json()["connected"]
    assert calls[-1][1] == "Bearer " + SERVER_KEY
    assert calls[-1][2]["limit"] == 1
    assert not api.get(CRM + "/logs").json()
    contact = {"id": "29", "properties": {"company": "Acme Creative"}}
    responses += [httpx.Response(200, json={"results": [contact]})] * 2
    assert api.post(HUBSPOT + "/pull").json()["sync_result"]["records_created"] == 1
    assert api.post(LEGACY + "/sync").json()["sync_result"]["records_updated"] == 1


def test_personal_read_with_pagination_and_safe_replay(client, provider, monkeypatch):
    calls, responses = provider
    monkeypatch.setenv("HUBSPOT_ACCESS_TOKEN", SERVER_KEY)
    api, _ = signed_in()
    responses.append(httpx.Response(200, json={"results": []}))
    assert api.post(PERSONAL, json={"access_token": PERSONAL_KEY}).json() == {"connected": True}
    assert api.get(CRM + "/capabilities").json()["hubspot_personal_connected"]
    assert not api.get(CRM + "/capabilities").json()["hubspot_configured"]
    assert api.get(HUBSPOT + "/contacts").status_code == 403
    assert api.get(PERSONAL + "/contacts?external_id=../bad").status_code == 422
    assert len(calls) == 1 and calls[0][2]["limit"] == 1

    with SessionLocal() as db:
        user = db.query(User).filter_by(email=api.get("/api/auth/me").json()["email"]).one()
        db.add(models.Lead(
            owner_id=user.id, company_name="Acme", lead_status="Closed Won",
            email="Pat@example.org", notes="Keep me", phone="12345",
        ))
        db.commit()
    contact = {"id": "210", "properties": {
        "firstname": "Pat", "email": "pat@example.org", "jobtitle": "Director", "phone": "",
    }}
    responses.append(httpx.Response(200, json={
        "results": [contact, {"id": "211", "properties": {}},
                    {"id": "212", "properties": {"email": "new@example.org"}}],
        "paging": {"next": {"after": "360"}},
    }))
    preview = api.get(PERSONAL + "/contacts")
    assert preview.headers["Cache-Control"] == "no-store"
    page = preview.json()
    assert page["skipped"] == 1 and page["next"] == "360"
    assert page["records"][0]["company_name"] == "Pat"
    assert page["records"][1]["company_name"] == "new@example.org"
    assert not api.get(CRM + "/logs").json()
    receipt = api.post(HUBSPOT + "/sync", json={"records": page["records"]}).json()
    assert receipt["records_created"] == receipt["records_updated"] == 1
    responses.append(httpx.Response(200, json={"results": []}))
    assert api.get(PERSONAL + "/contacts?after=360").json()["next"] is None
    assert calls[-1][2]["after"] == "360"
    responses.append(httpx.Response(200, json=contact))
    single = api.get(PERSONAL + "/contacts?external_id=210").json()
    assert calls[-1][0] == CONTACTS_URL + "/210"
    assert all(call[1] == "Bearer " + PERSONAL_KEY for call in calls)
    assert api.post(HUBSPOT + "/sync", json={"records": single["records"]}).json()["records_updated"] == 1
    with SessionLocal() as db:
        existing = db.query(models.Lead).filter_by(owner_id=user.id, company_name="Acme").one()
        assert (existing.lead_status, existing.notes, existing.phone) == ("Closed Won", "Keep me", "12345")
        assert existing.contact_title == "Director"
        new = db.query(models.Lead).filter_by(owner_id=user.id, email="new@example.org").one()
        assert new.lead_status == "New"
    assert api.delete(PERSONAL).status_code == 204
    assert api.get(PERSONAL + "/contacts").status_code == 409


def test_session_isolation_refresh_expiry_and_logout(client, provider, monkeypatch):
    _, responses = provider
    api, account = signed_in()
    other, _ = signed_in(account=account)
    responses += [httpx.Response(200, json={"results": []})] * 3
    body = {"access_token": PERSONAL_KEY}
    assert api.post(PERSONAL, json=body).status_code == 200
    assert other.get(PERSONAL + "/contacts").status_code == 409
    assert not client.get(CRM + "/capabilities").json()["hubspot_personal_connected"]
    refresh = api.post("/api/auth/refresh").json()
    api.headers["Authorization"] = "Bearer " + refresh["access_token"]
    assert api.get(CRM + "/capabilities").json()["hubspot_personal_connected"]
    with SessionLocal() as db:
        sid = db.query(LoginSession).filter_by(refresh_hash=auth.digest(api.cookies["sg_refresh"])).one().id
    with monkeypatch.context() as mp:
        mp.setattr("backend.services.hubspot_sessions.monotonic", lambda: float("inf"))
        assert api.get(PERSONAL + "/contacts").status_code == 409
    assert api.post(PERSONAL, json=body).status_code == 200
    assert api.post("/api/auth/logout").status_code == 204
    assert not hubspot_sessions.get(sid)
    assert api.get(PERSONAL + "/contacts").status_code == 401
    assert other.post(PERSONAL, json=body).status_code == 200
    with SessionLocal() as db:
        sid = db.query(LoginSession).filter_by(refresh_hash=auth.digest(other.cookies["sg_refresh"])).one().id
    assert other.post("/api/auth/password", json={
        "current_password": account["password"], "new_password": "test-new-password",
    }).status_code == 204
    assert not hubspot_sessions.get(sid)


def test_hubspot_id_collision_rolls_back_whole_batch(client):
    api, _ = signed_in()

    def save(*records):
        return api.post(HUBSPOT + "/sync", json={"records": list(records)})

    contact = {"external_id": "73", "company_name": "First Company"}
    assert save(contact).json()["records_created"] == 1
    known = dict(contact, email="known@example.org")
    assert save(known).json()["records_updated"] == 1
    assert save(dict(known, email="Known@example.org")).json()["records_updated"] == 1
    result = save(
        dict(contact, external_id="74", company_name="Must roll back"),
        dict(contact, email="someoneelse@example.org", company_name="Different portal"),
    )
    assert result.status_code == 422 and "HubSpot ID 73" in result.json()["detail"]
    assert len(api.get(CRM + "/mappings").json()) == 1
    assert len(api.get(CRM + "/logs").json()) == 3
    leads = api.get("/api/leads").json()
    assert len(leads) == 1 and leads[0]["email"] == "Known@example.org"
    assert leads[0]["company_name"] == "First Company"


def test_no_secret_echo_and_demo_local_only(client, provider, monkeypatch):
    calls, responses = provider
    body = {"access_token": PERSONAL_KEY}
    assert client.post(PERSONAL, json=body).status_code == 403  # insecure non-loopback
    api, _ = signed_in(demo=True)
    assert api.post(PERSONAL, json=body).status_code == 403
    local, _ = signed_in(demo=True, local=True)
    monkeypatch.setattr("backend.routers.crm.production", False)
    invalid = local.post(PERSONAL, json={"access_token": [PERSONAL_KEY]})
    assert invalid.status_code == 422 and PERSONAL_KEY not in invalid.text
    assert not calls
    for code, expected in [(401, 502), (403, 502), (429, 429), (500, 502), (200, 502)]:
        responses.append(httpx.Response(code, text=PERSONAL_KEY))
        result = local.post(PERSONAL, json=body)
        assert result.status_code == expected and PERSONAL_KEY not in result.text
        assert not local.get(CRM + "/capabilities").json()["hubspot_personal_connected"]
    responses.append(httpx.Response(200, json={"results": []}))
    assert local.post(PERSONAL, json=body).status_code == 200
    responses.append(httpx.Response(403, text=PERSONAL_KEY))
    revoked = local.get(PERSONAL + "/contacts")
    assert revoked.status_code == 409 and PERSONAL_KEY not in revoked.text
    assert not local.get(CRM + "/capabilities").json()["hubspot_personal_connected"]
    assert local.delete(PERSONAL).status_code == 204
