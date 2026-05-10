#!/usr/bin/env python3
"""
seed_admin.py — Create an admin account for IntelliBlood.

Usage:
    python seed_admin.py
    python seed_admin.py --email admin@example.com --password MySecret123
"""

import sys
import os
import argparse

# Ensure project root is on path
sys.path.insert(0, os.path.dirname(__file__))

from database import init_db, get_user_by_email, create_user
from backend.auth import hash_password


def main():
    parser = argparse.ArgumentParser(description="Seed an IntelliBlood admin account")
    parser.add_argument("--email",    default="admin@intelliblood.com")
    parser.add_argument("--password", default="Admin@123")
    parser.add_argument("--name",     default="Admin")
    args = parser.parse_args()

    init_db()

    if get_user_by_email(args.email):
        print(f"⚠️  User '{args.email}' already exists.")
        return

    uid = create_user(
        name          = args.name,
        email         = args.email,
        password_hash = hash_password(args.password),
        role          = "admin",
    )
    print(f"✅ Admin created:")
    print(f"   ID:       {uid}")
    print(f"   Name:     {args.name}")
    print(f"   Email:    {args.email}")
    print(f"   Password: {args.password}")
    print(f"\n   ⚠️  Change this password after first login!")


if __name__ == "__main__":
    main()
