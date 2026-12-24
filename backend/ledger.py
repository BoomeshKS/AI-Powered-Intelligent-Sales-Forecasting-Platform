from datetime import datetime

from sqlalchemy import CheckConstraint, Column, Date, DateTime, ForeignKey, Integer, JSON, Numeric, String, UniqueConstraint
from backend.accounts import Owned
from backend.database import Base

money = Numeric(18, 2)


class Product(Owned, Base):
    __tablename__ = "products"
    __table_args__ = (UniqueConstraint("owner_id", "sku"),)
    id = Column(Integer, primary_key=True)
    sku = Column(String(80), nullable=False)
    name = Column(String(160), nullable=False)
    category = Column(String(100), nullable=False)
    unit_price = Column(money)
    unit_cost = Column(money)
    currency = Column(String(3), default="INR", nullable=False)


class ImportBatch(Owned, Base):
    __tablename__ = "import_batches"
    __table_args__ = (UniqueConstraint("owner_id", "checksum"),)
    id = Column(Integer, primary_key=True)
    filename = Column(String(200), nullable=False)
    checksum = Column(String(64), nullable=False)
    row_count = Column(Integer, nullable=False)
    created = Column(DateTime, default=datetime.utcnow, nullable=False)


class Sale(Owned, Base):
    __tablename__ = "sales"
    __table_args__ = (UniqueConstraint("owner_id", "reference"), CheckConstraint("quantity <> 0"),)
    id = Column(Integer, primary_key=True)
    reference = Column(String(100), nullable=False)
    sold_on = Column(Date, nullable=False, index=True)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False, index=True)
    batch_id = Column(Integer, ForeignKey("import_batches.id"), nullable=False, index=True)
    rep = Column(String(100), nullable=False, index=True)
    quantity = Column(Integer, nullable=False)
    unit_price = Column(money, nullable=False)
    unit_cost = Column(money)
    discount = Column(money, nullable=False, default=0)
    currency = Column(String(3), nullable=False, default="INR")

    @property
    def revenue(self):
        return self.quantity * self.unit_price - self.discount

    @property
    def cost(self):
        return None if self.unit_cost is None else self.quantity * self.unit_cost


class Deal(Owned, Base):
    __tablename__ = "deals"
    __table_args__ = (CheckConstraint("stage IN ('Open','Won','Lost')"), CheckConstraint("quantity > 0"),)
    id = Column(Integer, primary_key=True)
    lead_id = Column(Integer, ForeignKey("leads.lead_id"), nullable=False, index=True)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False)
    title = Column(String(160), nullable=False)
    rep = Column(String(100), nullable=False)
    quantity = Column(Integer, nullable=False)
    unit_price = Column(money, nullable=False)
    discount = Column(money, nullable=False, default=0)
    currency = Column(String(3), nullable=False, default="INR")
    stage = Column(String(12), nullable=False, default="Open")
    win_probability = Column(Numeric(5,4))
    expected_close = Column(Date, nullable=False, index=True)
    closed_on = Column(Date)


class Target(Owned, Base):
    __tablename__ = "targets"
    __table_args__ = (UniqueConstraint("owner_id","rep","start","end"),)
    id = Column(Integer, primary_key=True)
    rep = Column(String(100), nullable=False)
    start = Column(Date, nullable=False)
    end = Column(Date, nullable=False)
    amount = Column(money, nullable=False)
    currency = Column(String(3), nullable=False, default="INR")


class ForecastRun(Owned, Base):
    __tablename__ = "forecast_runs"
    id = Column(Integer, primary_key=True)
    created = Column(DateTime, default=datetime.utcnow, nullable=False)
    cutoff = Column(Date, nullable=False)
    dataset = Column(String(64), nullable=False)
    horizon = Column(Integer, nullable=False)
    result = Column(JSON, nullable=False)


class FollowUp(Owned, Base):
    __tablename__ = "followups"
    id = Column(Integer, primary_key=True)
    lead_id = Column(Integer, ForeignKey("leads.lead_id", ondelete="CASCADE"), index=True, nullable=False)
    title = Column(String(500), nullable=False)
    evidence = Column(String(500), nullable=False)
    due = Column(Date, nullable=False, index=True)
    status = Column(String(12), nullable=False, default="open")
