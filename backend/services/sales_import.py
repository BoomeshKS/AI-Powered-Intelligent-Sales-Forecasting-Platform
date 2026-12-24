import csv
import hashlib
import io
from datetime import date, datetime, timezone
from decimal import Decimal, InvalidOperation

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from fastapi import HTTPException

from backend.ledger import ImportBatch, Product, Sale

FIELDS = ["reference","sold_on","sku","product","category","rep","quantity","unit_price","unit_cost","discount","currency"]
LIMIT = 4 * 1024 * 1024


def number(value, field):
    try:
        result = Decimal(value)
        if not result.is_finite() or result < 0 or result > Decimal("999999999.99") or result != result.quantize(Decimal(".01")):
            raise ValueError
        return result
    except (InvalidOperation, TypeError, ValueError):
        raise ValueError(f"{field} must be a nonnegative amount with at most two decimals.")


def parse_sales(raw, mapping):
    if len(raw) > LIMIT:
        raise HTTPException(413, "Maximum CSV size is 4 MiB.")
    try:
        reader = csv.DictReader(io.StringIO(raw.decode("utf-8-sig")), strict=True)
        headers = reader.fieldnames or []
        names = {field: mapping.get(field, field) for field in FIELDS}
        missing = [f for f,h in names.items() if h not in headers and f not in ("discount","unit_cost")]
        if missing or len(headers) != len(set(headers)):
            raise HTTPException(422, "Check column mapping and unique headers. Required: " + ", ".join(missing))
        records, errors, seen, products = [], [], set(), {}
        for line, source in enumerate(reader, 2):
            if line > 10001:
                raise HTTPException(413, "Maximum batch size is 10,000 rows.")
            row = {f: (source.get(h) or "").strip() for f,h in names.items()}
            try:
                if None in source:
                    raise ValueError("Unexpected extra column.")
                for field, limit in (("reference",100),("sku",80),("product",160),("category",100),("rep",100)):
                    if not 0 < len(row[field]) <= limit:
                        raise ValueError(f"{field} is required (max {limit} characters).")
                if row["currency"] != "INR":
                    raise ValueError("Use INR. Convert other currencies before import.")
                day = date.fromisoformat(row["sold_on"])
                if day.isoformat() != row["sold_on"] or day > datetime.now(timezone.utc).date():
                    raise ValueError("Expected a historical YYYY-MM-DD date.")
                qty = int(row["quantity"])
                if not 0 < abs(qty) <= 100000:
                    raise ValueError("Quantity must be a nonzero integer between -100000 and 100000.")
                price = number(row["unit_price"], "unit_price")
                cost = number(row["unit_cost"], "unit_cost") if row["unit_cost"] else None
                discount = number(row["discount"] or "0", "discount")
                if discount > abs(qty)*price:
                    raise ValueError("Discount exceeds gross line value.")
                if row["reference"] in seen:
                    raise ValueError("Repeated transaction reference.")
                identity = (row["product"],row["category"])
                if products.setdefault(row["sku"], identity) != identity:
                    raise ValueError("Inconsistent name or category for this SKU.")
                seen.add(row["reference"])
                row.update(csv_row=line,sold_on=day, quantity=qty, unit_price=price, unit_cost=cost, discount=discount if qty>0 else -discount)
                records.append(row)
            except (ValueError, InvalidOperation) as exc:
                errors.append({"row":line, "reason":str(exc)})
        if not records and not errors:
            errors.append({"row":1,"reason":"CSV contains no transactions."})
        return records, errors
    except (UnicodeError, csv.Error) as exc:
        raise HTTPException(422, "Expected a valid UTF-8 CSV file.") from exc


def import_sales(db, raw, filename, mapping, commit):
    records, errors = parse_sales(raw, mapping)
    owner = db.info["user"].id
    checksum = hashlib.sha256(raw).hexdigest()
    batch = db.scalar(select(ImportBatch).where(ImportBatch.owner_id == owner, ImportBatch.checksum == checksum))
    if batch:
        raise HTTPException(409, f"Already imported in batch {batch.id}.")
    existing = set(db.scalars(select(Sale.reference).where(Sale.owner_id == owner)))
    catalog = {p.sku:p for p in db.scalars(select(Product).where(Product.owner_id == owner))}
    for row in records:
        i=row["csv_row"]
        if row["reference"] in existing:
            errors.append({"row":i, "reason":"Reference already imported: " + row["reference"]})
        p = catalog.get(row["sku"])
        if p and (p.name,p.category) != (row["product"],row["category"]):
            errors.append({"row":i, "reason":"SKU conflicts with the existing catalog."})
    result = {"rows":len(records), "error_count":len(errors), "errors":errors[:50], "preview":records[:5], "imported":0}
    if not commit:
        return result
    if errors:
        raise HTTPException(422, errors[:50])
    try:
        batch = ImportBatch(filename=filename[:200],checksum=checksum,row_count=len(records))
        db.add(batch)
        db.flush()
        for row in records:
            sku = row["sku"]
            if sku not in catalog:
                catalog[sku] = Product(sku=sku,name=row["product"],category=row["category"],
                                      unit_price=row["unit_price"],unit_cost=row["unit_cost"])
                db.add(catalog[sku])
                db.flush()
            values = {k:row[k] for k in ("reference","sold_on","rep","quantity","unit_price","unit_cost","discount","currency")}
            db.add(Sale(product_id=catalog[sku].id,batch_id=batch.id,**values))
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Another import used this reference, SKU or file. Preview again.")
    return dict(result, imported=len(records), batch_id=batch.id)
