"""Shared backend package initialization.

Load backend/.env before submodules read configuration.
Precedence: OS env vars / InstaBox Organization Secrets > backend/.env > code defaults.
"""
from pathlib import Path
from dotenv import load_dotenv

_BACKEND_ENV = Path(__file__).resolve().parent / ".env"
load_dotenv(_BACKEND_ENV, override=False)
