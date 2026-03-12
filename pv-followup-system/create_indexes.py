"""
VigiSense MongoDB Index Initialiser
------------------------------------
Creates all required indexes for the pharmacovigilance_db collections.
Run once during project setup or deployment:

    python create_indexes.py
"""

import asyncio
from motor.motor_asyncio import AsyncIOMotorClient

MONGO_URI     = "mongodb://localhost:27017"
DATABASE_NAME = "pharmacovigilance_db"


async def create_indexes():
    client = AsyncIOMotorClient(MONGO_URI)
    db     = client[DATABASE_NAME]

    print(f"Connected to '{DATABASE_NAME}'. Creating indexes...\n")

    # ── users ──────────────────────────────────────────────────
    await db["users"].create_index("email",       unique=True,  name="idx_users_email_unique")
    await db["users"].create_index("role",                      name="idx_users_role")
    await db["users"].create_index("hospital_id",               name="idx_users_hospital")
    print("[users]     3 indexes created")

    # ── reports ────────────────────────────────────────────────
    await db["reports"].create_index("doctor_id",               name="idx_reports_doctor")
    await db["reports"].create_index("drug_name",               name="idx_reports_drug")
    await db["reports"].create_index("status",                  name="idx_reports_status")
    await db["reports"].create_index("severity",                name="idx_reports_severity")
    await db["reports"].create_index("created_at",              name="idx_reports_created")
    # Compound: analysts query by drug + reaction frequently
    await db["reports"].create_index(
        [("drug_name", 1), ("reaction", 1)],
        name="idx_reports_drug_reaction"
    )
    # Compound: safety signal detection pipeline uses drug + status together
    await db["reports"].create_index(
        [("drug_name", 1), ("status", 1)],
        name="idx_reports_drug_status"
    )
    print("[reports]   7 indexes created")

    # ── followups ──────────────────────────────────────────────
    await db["followups"].create_index("report_id",             name="idx_followups_report")
    await db["followups"].create_index("doctor_id",             name="idx_followups_doctor")
    await db["followups"].create_index("status",                name="idx_followups_status")
    await db["followups"].create_index("created_at",            name="idx_followups_created")
    # Compound: used in duplicate-pending-check query
    await db["followups"].create_index(
        [("report_id", 1), ("status", 1)],
        name="idx_followups_report_status"
    )
    print("[followups] 5 indexes created")

    # ── signals ────────────────────────────────────────────────
    await db["signals"].create_index("risk_level",              name="idx_signals_risk")
    await db["signals"].create_index("cases",                   name="idx_signals_cases")
    await db["signals"].create_index("detected_at",             name="idx_signals_detected")
    # Compound unique: prevent duplicate drug+reaction signal documents
    await db["signals"].create_index(
        [("drug", 1), ("reaction", 1)],
        unique=True,
        name="idx_signals_drug_reaction_unique"
    )
    print("[signals]   4 indexes created")

    client.close()
    print("\nAll indexes created successfully.")


if __name__ == "__main__":
    asyncio.run(create_indexes())
