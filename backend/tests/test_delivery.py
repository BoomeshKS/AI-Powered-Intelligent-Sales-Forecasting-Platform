from datetime import date, timedelta
from decimal import Decimal
import numpy as np

from backend.routers.scoring import _pipeline
from backend.services.conversion_evaluation import fit_chronologically


def test_product_edits_preserve_ledger_and_won_deals_do_not_book_sales(client,lead_id):
    product=client.post("/api/workspace/products",json=dict(sku="DEL-QA",name="Delivery",category="Service",unit_price="240.50",unit_cost="80"))
    assert product.status_code==201
    pid=product.json()["id"]
    data="reference,sold_on,sku,product,category,rep,quantity,unit_price,unit_cost,discount,currency\nQA-D,2026-04-01,DEL-QA,Delivery,Service,Isolated,2,240.50,80,1.00,INR"
    assert client.post("/api/workspace/import?commit=true",files={"file":("qa.csv",data)}).status_code==200
    assert client.patch(f"/api/workspace/products/{pid}",json={"unit_price":"999","unit_cost":"9"}).status_code==200
    deal=client.post("/api/workspace/deals",json=dict(title="Pilot",rep="Isolated",lead_id=lead_id,product_id=pid,
                     expected_close="2026-04-01",unit_price="240.50",quantity=2,win_probability=".4",discount="1"))
    assert deal.status_code==201,deal.text
    route="/api/workspace/report?rep=Isolated"
    r=client.get(route).json()
    assert r["pipeline"]==480 and r["weighted_pipeline"]==192
    assert r["summary"]["revenue"]==480 and r["summary"]["cost"]==160
    assert client.patch(f"/api/workspace/deals/{deal.json()['id']}?stage=Won").status_code==200
    assert client.post("/api/workspace/targets",json=dict(rep="Isolated",start="2026-04-01",end="2026-04-30",amount=500)).status_code==201
    r=client.get(route).json()
    assert r["won"]==1 and r["pipeline"]==0 and r["summary"]["revenue"]==480
    assert r["targets"][0]["actual"]==480
    assert client.get("/api/workspace/report?rep=Isolated&stage=Lost").json()["won"]==0


def test_real_training_calibration_path_on_generated_chronological_fixture():
    rng=np.random.default_rng(18)
    x=rng.normal(size=(1200,9))
    y=(x[:,0]+rng.normal(size=len(x))>0).astype(int)
    dates=[date(2018,1,1)+timedelta(days=i) for i in range(len(x))]
    model,results=fit_chronologically(_pipeline(),x,y,dates)
    assert model is not None and results["test_count"]==240
    assert 0<=results["brier_score"]<results["baseline_brier"]


def test_portable_upgrade_of_legacy_schema(tmp_path):
    import sqlite3
    from contextlib import closing
    from pathlib import Path
    from sqlalchemy import create_engine, text
    from backend.migrations import upgrade

    fixture = Path(__file__).parent / "fixtures" / "legacy_salesgenie.sql"
    dest = tmp_path / "baseline.db"
    with closing(sqlite3.connect(dest)) as baseline:
        baseline.executescript(fixture.read_text(encoding="utf-8"))
    engine=create_engine("sqlite:///"+str(dest))
    with engine.connect() as con:
        before=con.execute(text("SELECT lead_id,company_name FROM leads ORDER BY lead_id")).all()
        prob=con.scalar(text("SELECT conversion_probability FROM lead_scores ORDER BY score_id LIMIT 1"))
    upgrade(engine);upgrade(engine)
    with engine.connect() as con:
        assert con.execute(text("SELECT lead_id,company_name FROM leads ORDER BY lead_id")).all()==before
        assert prob == 72.5
        assert con.scalar(text("SELECT conversion_probability FROM lead_scores ORDER BY score_id LIMIT 1")) == prob / 100
        assert con.scalar(text("SELECT lead_id FROM company_insights WHERE insight_id=1")) == 4
        assert con.scalar(text("SELECT COUNT(*) FROM leads WHERE owner_id IS NULL"))==0
    engine.dispose()
