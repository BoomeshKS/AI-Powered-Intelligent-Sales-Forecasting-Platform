
import os
from dotenv import load_dotenv
from pathlib import Path

from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import sessionmaker, declarative_base

# Load environment variables
load_dotenv(Path(__file__).resolve().parents[1] / ".env")

# Select database from environment
# Defaults to SQLite if DATABASE_URL is not configured
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "sqlite:///./backend/salesgenie.db"
)

# Configure database connection
connect_args = {}

if DATABASE_URL.startswith("sqlite"):
    connect_args = {"check_same_thread": False}

elif not DATABASE_URL.startswith(
    ("postgresql://", "postgresql+psycopg2://")
):
    raise ValueError("Unsupported database URL")


# Create database engine
engine = create_engine(
    DATABASE_URL,
    connect_args=connect_args,
    pool_pre_ping=True
)


# Create database sessions
SessionLocal = sessionmaker(
    bind=engine,
    autocommit=False,
    expire_on_commit=False,
    autoflush=False
)


# SQLAlchemy base class
Base = declarative_base()


# Web routes share the scoped database session created by authentication.
def get_db():
    with SessionLocal() as db:
        yield db


def ensure_schema():
    from backend.migrations import upgrade
    upgrade(engine)


if engine.dialect.name == "sqlite":
    from sqlalchemy import event

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(connection, _):
        connection.execute("PRAGMA foreign_keys=ON")
        connection.execute("PRAGMA busy_timeout=10000")
