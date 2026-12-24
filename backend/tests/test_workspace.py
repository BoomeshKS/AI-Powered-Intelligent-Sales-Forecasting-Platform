from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta, datetime, timezone
from decimal import Decimal
import sqlite3
import jwt
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, inspect, select, text

from backend import auth
from backend.accounts import User
from backend.database import SessionLocal
from backend.main import app
from backend.migrations import upgrade
from backend.seed import fixture
from backend.services.ledger_forecast import forecast
from backend.services.sales_import import FIELDS

HEADER = ",".join(FIELDS)+"\n"
ROWS = ["INV-A,2026-09-01,QA,Consulting,Services,A,2,100.20,30.10,5.00,INR",
        "INV-B,2026-09-08,QA,Consulting,Services,A,-1,100.20,30.10,2.50,INR",
        "INV-C,2026-09-12,QB,Licensing,Software,B,1,50,,0,INR"]


def post_file(c, content, commit=False, mapping="{}"):
    return c.post("/api/workspace/import",params={"commit":commit},data={"mapping":mapping},
                  files={"file":("history.csv",content,"text/csv")})


def test_ledger_arithmetic_and_atomic_import(client):
    starting_count=client.get("/api/workspace/report").json()["summary"]["lines"]
    good=HEADER+"\n".join(ROWS)
    preview=post_file(client,good).json()
    assert preview["rows"]==3 and preview["error_count"]==0
    assert post_file(client,good,True).json()["imported"]==3
    assert post_file(client,good,True).status_code==409
    assert post_file(client,good+"\n",True).status_code==422
    base="/api/workspace/report"
    data=client.get(base,params={"rep":"A","charts":"true"}).json()
    total=data["summary"]
    assert total==dict(revenue=97.7,cost=30.1,profit=67.6,margin=float(Decimal("67.6")/Decimal("97.7")),units=1,lines=2)
    assert data["reps"][0]["name"]=="A"
    charts=data["charts"]
    assert charts["categories"]==[dict(name="Services",category="Services",revenue=97.7,months=[97.7])]
    assert charts["months"]==["2026-09"] and charts["costed_lines"]==2
    assert [p["reference"] for p in charts["points"]]==["INV-B","INV-A"]
    assert charts["points"][0]["profit"]<0
    without_cost=client.get(base,params={"rep":"B","charts":"true"}).json()["charts"]
    assert without_cost["missing_cost_lines"]==1 and not without_cost["points"]
    assert client.get(base).json()["summary"]["profit"] is None
    assert client.get(base,params={"rep":"missing"}).json()["summary"]["margin"] is None
    details=client.get("/api/workspace/transactions?rep=A").json()
    assert sum(Decimal(str(x["revenue"])) for x in details)==Decimal("97.70")
    invalid=HEADER+"\n".join([ROWS[0].replace("INV-A","NEW"),ROWS[1].replace("INR","USD")])
    assert post_file(client,invalid,True).status_code==422
    assert client.get("/api/workspace/report").json()["summary"]["lines"]==starting_count+3
    for bad in ("Infinity","-1","1.333"):
        assert post_file(client,HEADER+ROWS[0].replace("100.20",bad)).json()["error_count"]>0
    assert post_file(client,b"x"*(4*1024*1024+1)).status_code==413
    assert post_file(client,HEADER+ROWS[0].replace("2026-09-01","01/09/2026")).json()["error_count"]>0


def test_concurrent_imports_are_atomic(client):
    content=HEADER+ROWS[0].replace("INV-A","RACE").replace(",QA,",",RACE,")
    with ThreadPoolExecutor(max_workers=2) as pool:
        codes=list(pool.map(lambda _:post_file(client,content,True).status_code,range(2)))
    assert sorted(codes)[0]==200 and sorted(codes)[1] in (409,422)
    assert len(client.get("/api/workspace/transactions?sku=RACE").json())==1


def test_forecast_storage_and_validation(client):
    assert post_file(client,fixture(),True).json()["imported"]==182
    response=client.post("/api/workspace/forecasts?weeks=4&category=Analytics").json()
    assert len(response["points"])==4 and response["interval"] is None
    assert date.fromisoformat(response["points"][0]["week"])>date.fromisoformat(response["cutoff"])
    stored=client.get("/api/workspace/forecasts").json()[0]
    assert stored["result"]["points"]==response["points"]
    assert stored["result"]["filters"]["category"]=="Analytics"
    assert client.post("/api/workspace/forecasts?weeks=2").status_code==422
    assert client.post("/api/workspace/forecasts?rep=ghost").json()["status"]=="insufficient"


def test_horizon_matched_chronological_baseline():
    start=date(2025,1,6)
    records=[(start+timedelta(days=i),10) for i in range(140)]
    result=forecast(records,4)
    assert result["model"]=="Last observed week"
    assert result["metrics"][result["model"]]["mae"]==0
    assert all(p["value"]==70 for p in result["points"])
    assert result==forecast(list(reversed(records)),4)
    assert forecast(records[:20],4)["status"]=="insufficient"
    assert forecast(records+[(start+timedelta(days=30),None)],4)["status"]=="insufficient"


def test_role_and_session_isolation(client,lead_id):
    campaign=client.post(f"/api/leads/{lead_id}/outreach/generate").json()
    with TestClient(app,headers={"X-SalesGenie-Request":"1"}) as other:
        data={"email":"private@example.net","password":"correct-password"}
        assert other.post("/api/auth/register",json=dict(data,name="Private",role="admin")).status_code==422
        assert other.post("/api/auth/register",json=dict(data,name="Private")).status_code==201
        assert other.post("/api/auth/login",json=dict(data,password="wrong")).status_code==401
        login=other.post("/api/auth/login",json=data)
        first=login.json()["access_token"]
        other.headers["Authorization"]="Bearer "+first
        assert other.get("/api/auth/me").json()["role"]=="salesperson"
        original = client.get("/api/auth/me").json()
        assert other.patch("/api/auth/me",json={"name":"   "}).status_code == 422
        assert other.patch("/api/auth/me",json={"name":"Private","role":"manager"}).status_code == 422
        assert other.patch("/api/auth/me",json={"name":"  Sam Lee  "}).json()["name"] == "Sam Lee"
        assert other.get("/api/auth/me").json()["name"] == "Sam Lee"
        assert client.get("/api/auth/me").json() == original
        assert other.get(f"/api/leads/{lead_id}").status_code==404
        assert other.get(f"/api/outreach/{campaign['campaign_id']}").status_code==404
        assert other.get("/api/stats").json()["by_status"]=={}
        assert other.get("/api/workspace/report").json()["summary"]["lines"]==0
        assert other.get("/api/workspace/catalog").json()["imports"]==[]
        assert other.post("/api/scoring/train",json={"source":"synthetic"}).status_code==403
        assert other.get("/api/integrations/hubspot/contacts").status_code==403
        previous=other.cookies.get("sg_refresh")
        assert other.post("/api/auth/refresh").status_code==200
        assert other.cookies.get("sg_refresh")!=previous
        assert other.post("/api/auth/refresh",headers={"X-SalesGenie-Request":""}).status_code==403
        assert other.post("/api/auth/logout").status_code==204
        assert other.get("/api/auth/me").status_code==401
        assert other.post("/api/auth/refresh").status_code==401
    token=client.headers["Authorization"].split()[1]
    claims=jwt.decode(token,auth.secret,algorithms=["HS256"],audience=auth.audience)
    for forged in (jwt.encode(claims,"different-signing-material-that-is-long-enough",algorithm="HS256"),
                   jwt.encode(dict(claims,exp=datetime.now(timezone.utc)-timedelta(seconds=1)),auth.secret,algorithm="HS256")):
        assert client.get("/api/leads",headers={"Authorization":"Bearer "+forged}).status_code==401


def test_crm_replay_and_meeting_tasks(client):
    record={"external_id":"external-901","company_name":"Integration QA","email":"integration@example.test"}
    endpoint="/api/integrations/crm/generic/sync"
    assert client.post(endpoint,json={"records":[record]}).json()["records_created"]==1
    assert client.post(endpoint,json={"records":[record]}).json()["records_updated"]==1
    assert client.post(endpoint.replace("sync","webhook"),json={"records":[record]}).status_code==403
    lead=client.get("/api/leads?q=Integration QA").json()[0]["lead_id"]
    created=client.post("/api/conversations/summarize",json={"lead_id":lead,"transcript":"I will send the specification. We need a product demonstration."})
    assert created.status_code==201
    draft=client.post(f"/api/conversations/{created.json()['conversation_id']}/draft")
    assert draft.status_code==201 and draft.json()["campaign_status"]=="Draft"
    tasks=client.get("/api/workspace/report").json()["tasks"]
    task=next(t for t in tasks if t["lead_id"]==lead)
    assert client.patch(f"/api/workspace/tasks/{task['id']}?action=complete").status_code==200
    assert task["id"] not in [t["id"] for t in client.get("/api/workspace/report").json()["tasks"]]


def test_legacy_upgrade_preserves_evidence_and_owner(tmp_path):
    engine=create_engine("sqlite:///"+str(tmp_path/"legacy.db"))
    with engine.begin() as conn:
        conn.exec_driver_sql("CREATE TABLE leads (lead_id INTEGER PRIMARY KEY, company_name VARCHAR(200))")
        conn.exec_driver_sql("INSERT INTO leads VALUES(42,'Original customer')")
        conn.exec_driver_sql("CREATE TABLE lead_scores(score_id INTEGER PRIMARY KEY,lead_id INTEGER,lead_score INTEGER,conversion_probability FLOAT)")
        conn.exec_driver_sql("INSERT INTO lead_scores VALUES(99,42,71,0.8)")
    upgrade(engine);upgrade(engine)
    with engine.connect() as conn:
        row=conn.execute(text("SELECT company_name,owner_id FROM leads WHERE lead_id=42")).one()
        assert row.company_name=="Original customer" and row.owner_id
        assert conn.scalar(text("SELECT active FROM users WHERE id=:id"),{"id":row.owner_id})==0
        assert conn.scalar(text("SELECT conversion_probability FROM lead_scores"))==.008
        assert conn.scalar(text("SELECT owner_id FROM lead_scores"))==row.owner_id
