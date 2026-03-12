"""
Safety Analyst Monitoring Routes
Role: safety_analyst — can monitor ALL signals, reports, and follow-ups
but cannot manage users (that is admin-only).
"""

from fastapi import APIRouter, Depends
from datetime import datetime
from app.models.user import User
from app.services.auth_service import RequireRole
from app.database.mongodb import get_database

router = APIRouter(prefix="/safety-analyst", tags=["Safety Analyst"])

SA_ROLES = ["safety_analyst", "admin"]


@router.get("/monitor/overview")
async def full_system_overview(current_user: User = Depends(RequireRole(SA_ROLES))):
    """
    Complete real-time monitoring overview for Safety Analysts.
    Covers: signals, reports, follow-ups, high-risk counts.
    """
    db = get_database()

    # ── Reports summary ──────────────────────────────────────
    total_reports    = await db["reports"].count_documents({})
    complete_reports = await db["reports"].count_documents({"status": "complete"})
    incomplete       = await db["reports"].count_documents({"status": "incomplete"})
    critical_reports = await db["reports"].count_documents({"severity": "Critical"})

    # ── Follow-ups ───────────────────────────────────────────
    total_followups  = await db["followups"].count_documents({})
    pending_followups = await db["followups"].count_documents({"status": "pending"})
    closed_followups  = await db["followups"].count_documents({"status": "completed"})

    # ── Signals ──────────────────────────────────────────────
    total_signals = await db["signals"].count_documents({})
    high_signals  = await db["signals"].count_documents({"risk_level": "High"})
    med_signals   = await db["signals"].count_documents({"risk_level": "Medium"})
    low_signals   = await db["signals"].count_documents({"risk_level": "Low"})

    # ── Recent high-risk signals ─────────────────────────────
    sig_cursor = db["signals"].find({"risk_level": "High"}).sort("cases", -1).limit(5)
    top_signals = []
    async for s in sig_cursor:
        top_signals.append({
            "drug":        s.get("drug"),
            "reaction":    s.get("reaction"),
            "cases":       s.get("cases"),
            "risk_level":  s.get("risk_level"),
            "detected_at": str(s.get("detected_at", ""))
        })

    # ── Most reported drugs ──────────────────────────────────
    drug_pipeline = [
        {"$group": {"_id": "$drug_name", "count": {"$sum": 1}}},
        {"$sort": {"count": -1}},
        {"$limit": 5},
        {"$project": {"_id": 0, "drug": "$_id", "count": 1}}
    ]
    drug_cursor = db["reports"].aggregate(drug_pipeline)
    top_drugs = await drug_cursor.to_list(length=5)

    # ── Severity breakdown ───────────────────────────────────
    sev_pipeline = [
        {"$group": {"_id": "$severity", "count": {"$sum": 1}}}
    ]
    sev_cursor = db["reports"].aggregate(sev_pipeline)
    severity = {doc["_id"]: doc["count"] for doc in await sev_cursor.to_list(length=10)}

    return {
        "monitored_at": datetime.utcnow().isoformat(),
        "reports": {
            "total":    total_reports,
            "complete": complete_reports,
            "incomplete": incomplete,
            "critical": critical_reports,
            "completion_rate_pct": round((complete_reports / total_reports) * 100, 1) if total_reports else 0
        },
        "followups": {
            "total":   total_followups,
            "pending": pending_followups,
            "closed":  closed_followups,
            "completion_rate_pct": round((closed_followups / total_followups) * 100, 1) if total_followups else 0
        },
        "signals": {
            "total":  total_signals,
            "high":   high_signals,
            "medium": med_signals,
            "low":    low_signals,
        },
        "top_high_risk_signals": top_signals,
        "top_reported_drugs": top_drugs,
        "severity_distribution": severity
    }


@router.get("/monitor/signals/all")
async def all_signals_detailed(current_user: User = Depends(RequireRole(SA_ROLES))):
    """Full signal list with all metadata for safety analyst review."""
    db = get_database()
    cursor = db["signals"].find().sort("cases", -1)
    signals = []
    async for s in cursor:
        signals.append({
            "drug":       s.get("drug"),
            "reaction":   s.get("reaction"),
            "cases":      s.get("cases"),
            "risk_level": s.get("risk_level"),
            "severities": s.get("severities", []),
            "report_ids": s.get("report_ids", []),
            "detected_at": str(s.get("detected_at", ""))
        })
    return {"total": len(signals), "signals": signals}


@router.get("/monitor/critical-reports")
async def critical_reports(current_user: User = Depends(RequireRole(SA_ROLES))):
    """All Critical severity ADR reports for immediate safety review."""
    db = get_database()
    pipeline = [
        {"$match": {"severity": "Critical"}},
        {"$sort": {"created_at": -1}},
        {"$project": {
            "_id": 0,
            "report_id":    {"$toString": "$_id"},
            "doctor_id":    1,
            "drug_name":    1,
            "reaction":     1,
            "patient_age":  1,
            "outcome":      1,
            "status":       1,
            "created_at":   1
        }}
    ]
    cursor = db["reports"].aggregate(pipeline)
    results = await cursor.to_list(length=200)
    return {"total": len(results), "critical_reports": results}


@router.get("/monitor/pending-followups")
async def pending_followups(current_user: User = Depends(RequireRole(SA_ROLES))):
    """All open follow-up requests — useful for monitoring data completeness."""
    db = get_database()
    pipeline = [
        {"$match": {"status": "pending"}},
        {"$sort": {"created_at": -1}},
        {"$project": {
            "_id": 0,
            "followup_id": {"$toString": "$_id"},
            "report_id":   1,
            "doctor_id":   1,
            "questions":   1,
            "created_at":  1
        }}
    ]
    cursor = db["followups"].aggregate(pipeline)
    results = await cursor.to_list(length=200)
    return {"total": len(results), "pending_followups": results}
