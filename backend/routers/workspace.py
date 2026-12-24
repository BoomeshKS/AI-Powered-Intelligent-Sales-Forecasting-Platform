import json
from collections import defaultdict
from datetime import date, datetime, timezone, timedelta
from decimal import Decimal
from typing import Literal

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from backend.auth import current_user
from backend.database import get_db
from backend.ledger import Deal, FollowUp, ForecastRun, ImportBatch, Product, Sale, Target
from backend.models import Lead
from backend.services.ledger_forecast import forecast
from backend.services.chart_data import sales_charts
from backend.services.sales_import import LIMIT, import_sales

router = APIRouter(prefix="/api/workspace", tags=["Sales and performance"], dependencies=[Depends(current_user)])


class Filters(BaseModel):
    start: date | None = None
    end: date | None = None
    rep: str = ""
    sku: str = ""
    category: str = ""
    stage: str = ""
    source: str = ""


def window(day, f):
    return day is not None and (not f.start or day>=f.start) and (not f.end or day<=f.end)


def transactions(db, f):
    query = select(Sale, Product).join(Product, Product.id == Sale.product_id)
    for value, col in ((f.rep,Sale.rep),(f.sku,Product.sku),(f.category,Product.category)):
        if value:
            query = query.where(col == value)
    if f.start:
        query = query.where(Sale.sold_on >= f.start)
    if f.end:
        query = query.where(Sale.sold_on <= f.end)
    return query.order_by(Sale.sold_on.desc(), Sale.id.desc())


def totals(rows):
    net = sum((s.revenue for s,p in rows), Decimal(0))
    complete = all(s.cost is not None for s,p in rows)
    cost = sum((s.cost for s,p in rows), Decimal(0)) if complete else None
    profit = net-cost if complete else None
    return dict(revenue=net,cost=cost,profit=profit,margin=profit/net if complete and net>0 else None,
                units=sum(s.quantity for s,p in rows),lines=len(rows))


def grouped(rows, key):
    groups = defaultdict(list)
    for sale, product in rows:
        groups[key(sale,product)].append((sale,product))
    result = [dict(name=k, **totals(v)) for k,v in groups.items()]
    result.sort(key=lambda row:(-row["revenue"],row["name"]))
    rank = 0
    previous = None
    for row in result:
        if previous != row["revenue"]:
            rank += 1
        row["rank"] = rank
        previous = row["revenue"]
    return result


def deal_rows(db, f):
    query = select(Deal,Lead,Product).join(Lead,Lead.lead_id==Deal.lead_id).join(Product,Product.id==Deal.product_id)
    for value,col in ((f.rep,Deal.rep),(f.sku,Product.sku),(f.category,Product.category),(f.stage,Deal.stage),(f.source,Lead.source)):
        if value:
            query = query.where(col==value)
    return [(d,l,p) for d,l,p in db.execute(query) if window(d.closed_on or d.expected_close,f)]


@router.get("/report")
def report(f: Filters=Depends(), db=Depends(get_db), charts: bool=False):
    if f.start and f.end and f.start>f.end:
        raise HTTPException(422,"Start date must be on or before end date.")
    rows = db.execute(transactions(db,f)).all()
    summary = totals(rows)
    start = f.start or (rows[-1][0].sold_on if rows else datetime.now(timezone.utc).date())
    end = f.end or (rows[0][0].sold_on if rows else datetime.now(timezone.utc).date())
    prior = f.model_copy(update={"end":start-timedelta(days=1),"start":start-timedelta(days=max(1,(end-start).days+1))})
    previous = totals(db.execute(transactions(db,prior)).all())
    products = grouped(rows, lambda s,p:p.sku)
    prior_products = {r["name"]:r for r in grouped(db.execute(transactions(db,prior)).all(), lambda s,p:p.sku)}
    for item in products:
        baseline = prior_products.get(item["name"],{}).get("revenue")
        item["growth"] = (item["revenue"]-baseline)/baseline if baseline and baseline>0 else None
    deals = deal_rows(db,f)
    open_deals = [d for d,l,p in deals if d.stage=="Open"]
    leads = [l for l in db.scalars(select(Lead)) if window(l.created_at.date(),f) and (not f.source or l.source==f.source)]
    wins = sum(l.lead_status=="Closed Won" for l in leads)
    targets = list(db.scalars(select(Target).order_by(Target.start.desc())))
    target_rows = []
    for t in targets:
        if (f.rep and t.rep!=f.rep) or (f.start and t.end<f.start) or (f.end and t.start>f.end):
            continue
        actual = totals([(s,p) for s,p in rows if s.rep==t.rep and t.start<=s.sold_on<=t.end])["revenue"]
        target_rows.append(dict(id=t.id,rep=t.rep,start=t.start,end=t.end,amount=t.amount,actual=actual))
    today=datetime.now(timezone.utc).date()
    open_cohort=[l for l in leads if l.entry_features and l.lead_status not in ("Closed Won","Closed Lost")
                 and (today-l.created_at.date()).days<90]
    expected=None
    from backend.routers.scoring import _model_path, get_bundle
    if open_cohort and _model_path(db).is_file():
        bundle=get_bundle(db)
        if bundle.get("calibrator") is not None and bundle["metrics"]["brier_score"]<bundle["metrics"]["baseline_brier"]:
            logits=bundle["pipeline"].decision_function([l.entry_features for l in open_cohort]).reshape(-1,1)
            expected=round(float(bundle["calibrator"].predict_proba(logits)[:,1].sum()),2)
    opportunities=sorted(open_deals,key=lambda d:(d.expected_close,-(d.unit_price*d.quantity-d.discount)))[:4]
    attention=[dict(lead_id=d.lead_id,title=d.title,detail=f"Open opportunity · {d.rep}",value=d.unit_price*d.quantity-d.discount,
                    deadline=d.expected_close,action="Confirm the decision date" if d.expected_close<=today else "Review next steps") for d in opportunities]
    cooling=[l for l in leads if l.lead_status in ("Contacted","Qualified","Negotiation","Proposal")
             and l.updated_at and (today-l.updated_at.date()).days>=14]
    for l in sorted(cooling,key=lambda lead:lead.updated_at)[:3]:
        attention.append(dict(lead_id=l.lead_id,title=l.company_name,detail=f"{(today-l.updated_at.date()).days} days since lead update",
                              value=None,deadline=today,action="Review the contact history"))
    return {"currency":"INR","from":start,"to":end,"summary":summary,"previous":previous,"prior_start":prior.start,"prior_end":prior.end,
        **({"charts":sales_charts(rows)} if charts else {}),
        "last_import":db.scalar(select(ImportBatch.created).order_by(ImportBatch.created.desc()).limit(1)),
        "products":products,"reps":grouped(rows,lambda s,p:s.rep),"targets":target_rows,
        "monthly":sorted(grouped(rows,lambda s,p:s.sold_on.strftime("%Y-%m")),key=lambda r:r["name"]),
        "won":sum(d.stage=="Won" for d,l,p in deals),
        "pipeline":sum(d.quantity*d.unit_price-d.discount for d in open_deals),
        "weighted_pipeline":sum((d.quantity*d.unit_price-d.discount)*d.win_probability for d in open_deals) if all(d.win_probability is not None for d in open_deals) else None,
        "cohort":len(leads),"converted":wins,"expected_conversions":expected,"open_cohort":len(open_cohort),"attention":attention,
        "deals":[dict(id=d.id,title=d.title,rep=d.rep,stage=d.stage,close=d.closed_on or d.expected_close,
                      value=d.quantity*d.unit_price-d.discount,win_probability=d.win_probability,
                      lead_id=l.lead_id,company=l.company_name,product=p.name) for d,l,p in deals],
        "tasks":list(db.scalars(select(FollowUp).where(FollowUp.status=="open",FollowUp.due<=datetime.now(timezone.utc).date()).order_by(FollowUp.due).limit(20)))}


@router.get("/catalog")
def catalog(db=Depends(get_db)):
    return {"products":list(db.scalars(select(Product).order_by(Product.name))),
            "reps":sorted(set(db.scalars(select(Sale.rep))) | set(db.scalars(select(Deal.rep)))),
            "sources":sorted(s for s in set(db.scalars(select(Lead.source))) if s),
            "imports":list(db.scalars(select(ImportBatch).order_by(ImportBatch.id.desc()).limit(30)))}


@router.get("/transactions")
def records(f: Filters=Depends(),offset:int=Query(0,ge=0),limit:int=Query(100,ge=1,le=1000),db=Depends(get_db)):
    return [dict(reference=s.reference,date=s.sold_on,sku=p.sku,product=p.name,category=p.category,rep=s.rep,units=s.quantity,
                 unit_price=s.unit_price,unit_cost=s.unit_cost,discount=s.discount,revenue=s.revenue,cost=s.cost,currency=s.currency)
            for s,p in db.execute(transactions(db,f).offset(offset).limit(limit))]


@router.post("/import")
async def upload(file: UploadFile=File(...),mapping:str=Form("{}"),commit:bool=False,db=Depends(get_db)):
    try:
        names=json.loads(mapping)
        if not isinstance(names,dict) or not all(isinstance(v,str) for v in names.values()):
            raise ValueError
    except ValueError:
        raise HTTPException(422,"Column mapping must be a JSON object of header names.")
    raw=await file.read(LIMIT+1)
    return import_sales(db,raw,file.filename or "sales.csv",names,commit)


@router.post("/forecasts")
def generate(f: Filters=Depends(), weeks:int=Query(4,ge=1,le=8),metric:Literal["revenue","profit","units","wins"]="revenue",db=Depends(get_db)):
    if weeks not in (1,4,8):
        raise HTTPException(422,"Supported horizons are 1, 4 and 8 weeks.")
    if metric=="wins":
        dated = [(d.closed_on,1) for d,l,p in deal_rows(db,f) if d.stage=="Won" and d.closed_on]
    else:
        dated = []
        for s,p in db.execute(transactions(db,f)):
            value = {"revenue":s.revenue,"units":s.quantity,"profit":s.revenue-s.cost if s.cost is not None else None}[metric]
            dated.append((s.sold_on,value))
    result = forecast(dated,weeks,metric)
    if result["status"]=="ready":
        run = ForecastRun(cutoff=date.fromisoformat(result["cutoff"]),dataset=result["dataset"],horizon=weeks,result=dict(result,filters=f.model_dump(mode="json")))
        db.add(run)
        db.commit()
        result["id"] = run.id
    return result


@router.get("/forecasts")
def runs(db=Depends(get_db)):
    return list(db.scalars(select(ForecastRun).order_by(ForecastRun.id.desc()).limit(20)))


Money = Decimal
class DealInput(BaseModel):
    title:str=Field(min_length=1,max_length=160)
    lead_id:int
    product_id:int
    rep:str=Field(min_length=1,max_length=100)
    quantity:int=Field(gt=0,le=100000)
    unit_price:Money=Field(ge=0,max_digits=12,decimal_places=2)
    discount:Money=Field(default=0,ge=0,max_digits=12,decimal_places=2)
    win_probability:Decimal | None=Field(default=None,ge=0,le=1,decimal_places=4)
    expected_close:date


@router.post("/deals",status_code=201)
def new_deal(payload:DealInput,db=Depends(get_db)):
    if not db.get(Lead,payload.lead_id) or not db.get(Product,payload.product_id):
        raise HTTPException(404,"Lead or product unavailable.")
    if payload.discount > payload.quantity*payload.unit_price:
        raise HTTPException(422,"Discount exceeds the deal value.")
    deal=Deal(**payload.model_dump())
    db.add(deal)
    db.commit()
    db.refresh(deal)
    return deal


@router.patch("/deals/{deal_id}")
def update_deal(deal_id:int,stage:Literal["Open","Won","Lost"],db=Depends(get_db)):
    deal=db.get(Deal,deal_id)
    if not deal:
        raise HTTPException(404,"Deal unavailable.")
    if deal.stage!=stage:
        deal.stage=stage
        deal.closed_on=None if stage=="Open" else datetime.now(timezone.utc).date()
        db.commit()
    return {"id":deal.id,"stage":deal.stage}


class TargetInput(BaseModel):
    rep:str=Field(min_length=1,max_length=100)
    start:date
    end:date
    amount:Decimal=Field(gt=0,max_digits=14,decimal_places=2)


@router.post("/targets",status_code=201)
def target(payload:TargetInput,db=Depends(get_db)):
    if payload.start>payload.end:
        raise HTTPException(422,"Choose an end date after the start.")
    row=Target(**payload.model_dump())
    db.add(row)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409,"A target already exists for this rep and period.")
    return {"id":row.id}


@router.patch("/tasks/{task_id}")
def resolve(task_id:int,action:Literal["complete","dismiss","snooze"],db=Depends(get_db)):
    task=db.get(FollowUp,task_id)
    if not task:
        raise HTTPException(404,"Task unavailable.")
    if action=="snooze":
        task.due=datetime.now(timezone.utc).date()+timedelta(days=7)
    else:
        task.status=action
    db.commit()
    return {"status":task.status,"due":task.due}
