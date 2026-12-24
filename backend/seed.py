"""Explicit development-only demo seed. Run from the repository root."""
import csv
import io
import os
from datetime import date, timedelta
from pathlib import Path

from sqlalchemy import select
from backend.accounts import User
from backend.auth import hasher
from backend.database import SessionLocal, ensure_schema
from backend.ledger import Deal, FollowUp, ForecastRun, Product, Target
from backend.main import SEED
from backend.models import Lead
from backend.routers.workspace import Filters, generate
from backend.services.sales_import import FIELDS, import_sales

DEMO_EMAIL = "demo@salesgenie.example"
DEMO_PASSWORD = "SalesGenie-Demo-2026"
CATALOG = [("ATLAS","Atlas analytics","Analytics",7400,2900),("RELAY","Relay workspace","Collaboration",4100,1700),("PULSE","Pulse reporting","Analytics",2900,1100)]
REPS = ["Mira Shah","Dev Rao","Asha Iyer"]


def fixture():
    output = io.StringIO()
    writer = csv.writer(output,lineterminator="\n")
    writer.writerow(FIELDS)
    for i in range(182):
        day = date(2026,5,4)+timedelta(days=i)
        sku, product, category, price, cost = CATALOG[(i+i//7)%3]
        writer.writerow([f"DEMO-{i+1:04}",day,sku,product,category,REPS[i%3],1+(i*3+i//7)%5,price,cost,(i%4)*50,"INR"])
    return output.getvalue().encode()


def seed():
    if os.getenv("APP_ENV")=="production":
        raise SystemExit("Demo seeding is restricted to development.")
    ensure_schema()
    with SessionLocal() as db:
        existing = db.scalar(select(User).where(User.email==DEMO_EMAIL))
        if existing:
            if not existing.demo:
                raise SystemExit("The demo address is already in use.")
            print("Demo account already exists. Existing records were preserved.")
            return
        user=User(name="Mira Shah",email=DEMO_EMAIL,password_hash=hasher.hash(DEMO_PASSWORD),role="manager",demo=True)
        db.add(user)
        db.flush()
        db.info["user"]=user
        leads=[Lead(**row,source="Demo referral") for row in SEED]
        db.add_all(leads)
        import_sales(db,fixture(),"demo-history.csv",{},True)
        products=list(db.scalars(select(Product).order_by(Product.id)))
        for i,lead in enumerate(leads):
            db.add(Deal(title=lead.company_name+" pilot",lead_id=lead.lead_id,product_id=products[i%3].id,
                        quantity=i+1,unit_price=CATALOG[i%3][3],rep=REPS[i%3],expected_close=date(2026,10,29),
                        win_probability=.4+i*.1,stage="Won" if i==2 else "Open",closed_on=date(2026,10,29) if i==2 else None))
        db.add(Target(rep=REPS[0],start=date(2026,5,4),end=date(2026,11,1),amount=1200000))
        db.add(FollowUp(lead_id=leads[0].lead_id,title="Confirm the pilot scope",evidence="Demo opportunity · TechCorp Solutions pilot",
                        due=date(2026,11,2)))
        db.commit()
        generate(Filters(),4,"revenue",db)
        print("Created isolated demo workspace with 182 sales lines, four leads and four deals.")


if __name__=="__main__":
    seed()
