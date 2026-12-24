"""Trusted operator CLI for workspace membership and role assignment."""
import argparse
from getpass import getpass
from sqlalchemy import select
from backend.accounts import User
from backend.auth import hasher
from backend.database import SessionLocal, ensure_schema

if __name__ == "__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("email")
    parser.add_argument("--name", required=True)
    parser.add_argument("--role",choices=["salesperson","manager","admin"],default="salesperson")
    parser.add_argument("--workspace-of", help="Email of an existing member, including the disabled legacy owner")
    args=parser.parse_args()
    password=getpass("New password (10+ characters): ")
    if not 10<=len(password)<=128:
        parser.error("Password must have 10–128 characters.")
    ensure_schema()
    with SessionLocal() as db:
        email=args.email.strip().lower()
        if db.scalar(select(User).where(User.email==email)):
            parser.error("This account exists.")
        user=User(email=email,name=args.name,role=args.role,password_hash=hasher.hash(password))
        if args.workspace_of:
            other=db.scalar(select(User).where(User.email==args.workspace_of.lower()))
            if not other:
                parser.error("Workspace member not found.")
            user.workspace=other.workspace
        db.add(user)
        db.commit()
        print("Account created.")
