from datetime import datetime
from uuid import uuid4

from sqlalchemy import Boolean, CheckConstraint, Column, DateTime, ForeignKey, Integer, String
from backend.database import Base


class User(Base):
    __tablename__ = "users"
    __table_args__ = (CheckConstraint("role IN ('salesperson','manager','admin')"),)
    id = Column(Integer, primary_key=True)
    workspace = Column(String(50), nullable=False, index=True, default=lambda: uuid4().hex)
    email = Column(String(254), unique=True, nullable=False)
    name = Column(String(100), nullable=False)
    password_hash = Column(String(256), nullable=False)
    role = Column(String(16), nullable=False, default="salesperson")
    active = Column(Boolean, nullable=False, default=True)
    demo = Column(Boolean, nullable=False, default=False)
    theme = Column(String(10), nullable=False, default="system")


class LoginSession(Base):
    __tablename__ = "login_sessions"
    id = Column(String(64), primary_key=True, default=lambda: uuid4().hex)
    user_id = Column(Integer, ForeignKey("users.id"), index=True, nullable=False)
    refresh_hash = Column(String(64), unique=True, nullable=False)
    expires = Column(DateTime, nullable=False)
    created = Column(DateTime, nullable=False, default=datetime.utcnow)


class Owned:
    owner_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
