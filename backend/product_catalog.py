from decimal import Decimal
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.exc import IntegrityError

from backend.auth import current_user
from backend.database import get_db
from backend.ledger import Product

router=APIRouter(prefix="/api/workspace/products",tags=["Product catalog"],dependencies=[Depends(current_user)])


class Pricing(BaseModel):
    unit_price: Decimal=Field(ge=0,max_digits=12,decimal_places=2)
    unit_cost: Decimal | None=Field(default=None,ge=0,max_digits=12,decimal_places=2)


class NewProduct(Pricing):
    sku:str=Field(min_length=1,max_length=80)
    name:str=Field(min_length=1,max_length=160)
    category:str=Field(min_length=1,max_length=100)


@router.post("",status_code=201)
def create(payload:NewProduct,db=Depends(get_db)):
    row=Product(**payload.model_dump())
    db.add(row)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409,"This SKU already exists.")
    return {"id":row.id}


@router.patch("/{product_id}")
def pricing(product_id:int,payload:Pricing,db=Depends(get_db)):
    row=db.get(Product,product_id)
    if not row:
        raise HTTPException(404,"Product unavailable.")
    row.unit_price=payload.unit_price
    row.unit_cost=payload.unit_cost
    db.commit()
    return {"id":row.id}
