"""
Safety Signal Detection Service for Pharmacovigilance.

Logic:
- Groups ADR reports by (drug_name, reaction)
- Counts occurrences across the reports collection
- If count >= threshold, generates a safety signal with a risk level
- Stores/upserts signals into MongoDB collection: signals

Risk level thresholds:
  >= 10  → High
  >= 5   → Medium
  >= 2   → Low
"""

from datetime import datetime

# ── Configurable thresholds ──────────────────────────────────────
HIGH_RISK_THRESHOLD   = 10
MEDIUM_RISK_THRESHOLD = 5
LOW_RISK_THRESHOLD    = 2   # Minimum to be considered a signal at all

RISK_LEVELS = [
    (HIGH_RISK_THRESHOLD,   "High"),
    (MEDIUM_RISK_THRESHOLD, "Medium"),
    (LOW_RISK_THRESHOLD,    "Low"),
]


def compute_risk_level(count: int) -> str:
    """Map a case count to a risk level string."""
    for threshold, level in RISK_LEVELS:
        if count >= threshold:
            return level
    return "None"


async def detect_signals(db) -> list[dict]:
    """
    Scan the 'reports' collection, group by (drug_name, reaction),
    count occurrences, compute risk level, upsert signals into 'signals',
    and return the list of detected signals.

    Args:
        db: AsyncIOMotor database instance.

    Returns:
        list[dict]: All detected signals that meet the minimum threshold.
    """
    pipeline = [
        # Normalise to lowercase so "Ibuprofen" and "ibuprofen" merge
        {
            "$group": {
                "_id": {
                    "drug":     {"$toLower": "$drug_name"},
                    "reaction": {"$toLower": "$reaction"}
                },
                # Keep an original-case sample for display
                "drug_display":     {"$first": "$drug_name"},
                "reaction_display": {"$first": "$reaction"},
                "cases":            {"$sum": 1},
                "severities":       {"$push": "$severity"},
                "report_ids":       {"$push": {"$toString": "$_id"}}
            }
        },
        # Only keep groups that meet the minimum threshold
        {"$match": {"cases": {"$gte": LOW_RISK_THRESHOLD}}},
        {"$sort": {"cases": -1}}
    ]

    cursor = db["reports"].aggregate(pipeline)
    groups = await cursor.to_list(length=1000)

    detected = []
    for g in groups:
        count      = g["cases"]
        risk_level = compute_risk_level(count)
        drug       = g["drug_display"]
        reaction   = g["reaction_display"]

        signal = {
            "drug":        drug,
            "reaction":    reaction,
            "cases":       count,
            "risk_level":  risk_level,
            "severities":  g["severities"],
            "report_ids":  g["report_ids"],
            "detected_at": datetime.utcnow()
        }

        # Upsert into signals collection (keyed by normalised drug+reaction)
        await db["signals"].update_one(
            {
                "drug":     {"$regex": f"^{drug}$", "$options": "i"},
                "reaction": {"$regex": f"^{reaction}$", "$options": "i"}
            },
            {"$set": signal},
            upsert=True
        )

        detected.append(signal)

    return detected
