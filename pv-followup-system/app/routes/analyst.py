from fastapi import APIRouter, Depends, Query
from app.models.signal import Signal
from app.models.user import User
from app.services.auth_service import RequireRole
from app.database.mongodb import get_database

router = APIRouter(prefix="/analyst", tags=["Analyst"])

analyst_or_admin = RequireRole(["analyst", "safety_analyst", "admin"])


# ─────────────────────────────────────────────────────────────
# GET /analyst/signals
# All safety signals sorted by case count (highest risk first)
# ─────────────────────────────────────────────────────────────
@router.get("/signals", response_model=list[Signal])
async def get_signals(
    risk_level: str | None = Query(None, description="Filter by risk level: Low, Medium, High"),
    current_user: User = Depends(analyst_or_admin)
):
    """
    Returns all detected safety signals from the signals collection.
    Optionally filter by risk_level (Low / Medium / High).
    """
    db = get_database()

    match_filter = {}
    if risk_level:
        match_filter["risk_level"] = risk_level.capitalize()

    pipeline = [
        {"$match": match_filter},
        {"$sort": {"cases": -1}},
        {"$addFields": {"id": {"$toString": "$_id"}}}
    ]

    cursor = db["signals"].aggregate(pipeline)
    raw = await cursor.to_list(length=500)
    for s in raw:
        s["id"] = str(s["_id"])
    return [Signal(**s) for s in raw]


# ─────────────────────────────────────────────────────────────
# GET /analyst/reports/incomplete
# All ADR reports where status = "incomplete", with missing fields
# ─────────────────────────────────────────────────────────────
@router.get("/reports/incomplete")
async def get_incomplete_reports(
    current_user: User = Depends(analyst_or_admin)
):
    """
    Returns all ADR reports that are still marked as incomplete,
    along with which fields are missing for easy follow-up targeting.
    """
    db = get_database()

    pipeline = [
        {"$match": {"status": "incomplete"}},
        {"$sort": {"created_at": -1}},
        {
            "$project": {
                "_id": 0,
                "report_id": {"$toString": "$_id"},
                "doctor_id": 1,
                "drug_name": 1,
                "reaction": 1,
                "severity": 1,
                "patient_age": 1,
                "missing_fields": 1,
                "created_at": 1
            }
        }
    ]

    cursor = db["reports"].aggregate(pipeline)
    results = await cursor.to_list(length=500)
    return {
        "total": len(results),
        "incomplete_reports": results
    }


# ─────────────────────────────────────────────────────────────
# GET /analyst/reports/by-drug
# Report count grouped by drug name + severity breakdown
# ─────────────────────────────────────────────────────────────
@router.get("/reports/by-drug")
async def get_reports_by_drug(
    current_user: User = Depends(analyst_or_admin)
):
    """
    Aggregates ADR reports grouped by drug name.
    Returns total cases per drug and a breakdown of severity levels.
    """
    db = get_database()

    pipeline = [
        {
            "$group": {
                "_id": "$drug_name",
                "total_cases": {"$sum": 1},
                "severity_breakdown": {
                    "$push": "$severity"
                },
                "complete_count": {
                    "$sum": {"$cond": [{"$eq": ["$status", "complete"]}, 1, 0]}
                },
                "incomplete_count": {
                    "$sum": {"$cond": [{"$eq": ["$status", "incomplete"]}, 1, 0]}
                }
            }
        },
        {"$sort": {"total_cases": -1}},
        {
            "$project": {
                "_id": 0,
                "drug_name": "$_id",
                "total_cases": 1,
                "complete_count": 1,
                "incomplete_count": 1,
                # Count occurrences of each severity level
                "mild_count": {
                    "$size": {
                        "$filter": {
                            "input": "$severity_breakdown",
                            "as": "s",
                            "cond": {"$eq": ["$$s", "Mild"]}
                        }
                    }
                },
                "moderate_count": {
                    "$size": {
                        "$filter": {
                            "input": "$severity_breakdown",
                            "as": "s",
                            "cond": {"$eq": ["$$s", "Moderate"]}
                        }
                    }
                },
                "severe_count": {
                    "$size": {
                        "$filter": {
                            "input": "$severity_breakdown",
                            "as": "s",
                            "cond": {"$eq": ["$$s", "Severe"]}
                        }
                    }
                },
                "critical_count": {
                    "$size": {
                        "$filter": {
                            "input": "$severity_breakdown",
                            "as": "s",
                            "cond": {"$eq": ["$$s", "Critical"]}
                        }
                    }
                }
            }
        }
    ]

    cursor = db["reports"].aggregate(pipeline)
    results = await cursor.to_list(length=500)
    return {
        "total_drugs": len(results),
        "reports_by_drug": results
    }


# ─────────────────────────────────────────────────────────────
# GET /analyst/reports/statistics
# Overall PV dashboard statistics
# ─────────────────────────────────────────────────────────────
@router.get("/reports/statistics")
async def get_report_statistics(
    current_user: User = Depends(analyst_or_admin)
):
    """
    Returns high-level statistics across the entire ADR reports collection:
    - Total reports, complete vs incomplete counts
    - Severity distribution
    - Top 5 most reported drugs
    - Follow-up completion rate
    - Signal risk distribution (from signals collection)
    """
    db = get_database()

    # ── 1. Overall counts ──
    overall_pipeline = [
        {
            "$group": {
                "_id": None,
                "total_reports": {"$sum": 1},
                "complete": {"$sum": {"$cond": [{"$eq": ["$status", "complete"]}, 1, 0]}},
                "incomplete": {"$sum": {"$cond": [{"$eq": ["$status", "incomplete"]}, 1, 0]}}
            }
        }
    ]
    overall_cursor = db["reports"].aggregate(overall_pipeline)
    overall_list = await overall_cursor.to_list(length=1)
    overall = overall_list[0] if overall_list else {"total_reports": 0, "complete": 0, "incomplete": 0}

    # ── 2. Severity distribution ──
    severity_pipeline = [
        {"$group": {"_id": "$severity", "count": {"$sum": 1}}},
        {"$sort": {"count": -1}}
    ]
    sev_cursor = db["reports"].aggregate(severity_pipeline)
    severity_dist = {doc["_id"]: doc["count"] for doc in await sev_cursor.to_list(length=20)}

    # ── 3. Top 5 drugs by case count ──
    top_drugs_pipeline = [
        {"$group": {"_id": "$drug_name", "count": {"$sum": 1}}},
        {"$sort": {"count": -1}},
        {"$limit": 5},
        {"$project": {"_id": 0, "drug": "$_id", "count": 1}}
    ]
    top_cursor = db["reports"].aggregate(top_drugs_pipeline)
    top_drugs = await top_cursor.to_list(length=5)

    # ── 4. Follow-up completion rate ──
    total_followups = await db["followups"].count_documents({})
    completed_followups = await db["followups"].count_documents({"status": "completed"})
    followup_rate = (
        round((completed_followups / total_followups) * 100, 1)
        if total_followups > 0 else 0
    )

    # ── 5. Signal risk distribution ──
    signal_pipeline = [
        {"$group": {"_id": "$risk_level", "count": {"$sum": 1}}}
    ]
    sig_cursor = db["signals"].aggregate(signal_pipeline)
    signal_dist = {doc["_id"]: doc["count"] for doc in await sig_cursor.to_list(length=10)}

    return {
        "overview": {
            "total_reports": overall.get("total_reports", 0),
            "complete_reports": overall.get("complete", 0),
            "incomplete_reports": overall.get("incomplete", 0),
            "completion_rate_pct": round(
                (overall.get("complete", 0) / overall.get("total_reports", 1)) * 100, 1
            ) if overall.get("total_reports", 0) > 0 else 0
        },
        "severity_distribution": severity_dist,
        "top_5_drugs": top_drugs,
        "followup_stats": {
            "total_followups": total_followups,
            "completed": completed_followups,
            "pending": total_followups - completed_followups,
            "completion_rate_pct": followup_rate
        },
        "signal_risk_distribution": signal_dist
    }
