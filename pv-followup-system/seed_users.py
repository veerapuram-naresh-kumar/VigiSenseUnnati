# -*- coding: utf-8 -*-
"""
Seed VigiSense MongoDB with demo users for all 3 roles.
Run once: python seed_users.py

Users created:
  DOCTORS  (3 users)
  ANALYSTS / PV Officers (2 users)
  ADMINS   (1 user)
"""

import sys
import asyncio
import bcrypt
from motor.motor_asyncio import AsyncIOMotorClient
from datetime import datetime

# Force UTF-8 output on Windows
if sys.stdout.encoding != 'utf-8':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

MONGO_URI     = "mongodb://localhost:27017"
DATABASE_NAME = "pharmacovigilance_db"

USERS = [
    # DOCTORS
    {
        "name":        "Dr. Arjun Sharma",
        "email":       "arjun.sharma@hospital.com",
        "password":    "doctor123",
        "role":        "doctor",
        "hospital_id": "HOSP-001",
        "department":  "Internal Medicine",
        "phone":       "+91-9800000001",
    },
    {
        "name":        "Dr. Priya Nair",
        "email":       "priya.nair@hospital.com",
        "password":    "doctor123",
        "role":        "doctor",
        "hospital_id": "HOSP-001",
        "department":  "Cardiology",
        "phone":       "+91-9800000002",
    },
    {
        "name":        "Dr. Ravi Mehta",
        "email":       "ravi.mehta@hospital.com",
        "password":    "doctor123",
        "role":        "doctor",
        "hospital_id": "HOSP-002",
        "department":  "Neurology",
        "phone":       "+91-9800000003",
    },
    # PV ANALYSTS / OFFICERS
    {
        "name":        "Ananya PV Officer",
        "email":       "ananya@pv.gov.in",
        "password":    "analyst123",
        "role":        "analyst",
        "hospital_id": "PVUNIT-01",
        "department":  "Pharmacovigilance",
        "phone":       "+91-9800000004",
    },
    {
        "name":        "Kiran PV Officer",
        "email":       "kiran@pv.gov.in",
        "password":    "analyst123",
        "role":        "analyst",
        "hospital_id": "PVUNIT-01",
        "department":  "Drug Safety",
        "phone":       "+91-9800000005",
    },
    # ADMIN
    {
        "name":        "Super Admin",
        "email":       "admin@vigisense.com",
        "password":    "admin123",
        "role":        "admin",
        "hospital_id": "HQ",
        "department":  "Administration",
        "phone":       "+91-9800000000",
    },
]


async def seed():
    client = AsyncIOMotorClient(MONGO_URI)
    db     = client[DATABASE_NAME]
    col    = db["users"]

    print(f"\nConnected to '{DATABASE_NAME}'")
    print("=" * 56)

    created = 0
    skipped = 0

    for u in USERS:
        existing = await col.find_one({"email": u["email"]})
        if existing:
            print(f"  SKIP  [{u['role'].upper():8}] {u['email']} (already exists)")
            skipped += 1
            continue

        hashed = bcrypt.hashpw(u["password"].encode(), bcrypt.gensalt()).decode()
        doc = {
            "name":            u["name"],
            "email":           u["email"],
            "hashed_password": hashed,
            "role":            u["role"],
            "hospital_id":     u["hospital_id"],
            "department":      u["department"],
            "phone":           u["phone"],
            "created_at":      datetime.now(),
            "is_active":       True,
        }
        await col.insert_one(doc)
        print(f"  OK    [{u['role'].upper():8}] {u['name']:<28} -> {u['email']}")
        created += 1

    print("=" * 56)
    print(f"  Done: {created} created, {skipped} skipped\n")

    print("LOGIN CREDENTIALS")
    print("=" * 56)
    for u in USERS:
        print(f"  [{u['role'].upper():8}]  {u['email']:<38}  pw: {u['password']}")
    print("=" * 56)

    client.close()


if __name__ == "__main__":
    asyncio.run(seed())
