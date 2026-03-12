from fastapi import APIRouter, Depends
from app.models.signal import Signal
from app.models.user import User
from app.services.auth_service import RequireRole
from app.services.signal_detection import detect_signals
from app.database.mongodb import get_database

router = APIRouter(prefix="/signals", tags=["Safety Signals"])

SIGNAL_ROLES  = ["analyst", "safety_analyst", "admin"]
MONITOR_ROLES = ["analyst", "safety_analyst", "admin", "doctor"]


@router.post("/detect", response_model=list[Signal])
async def run_signal_detection(
    current_user: User = Depends(RequireRole(SIGNAL_ROLES))
):
    """Trigger safety signal detection. Analyst, Safety Analyst, Admin only."""
    db = get_database()
    signals = await detect_signals(db)
    for s in signals:
        s.pop("_id", None)
    return [Signal(**s) for s in signals]


@router.get("/", response_model=list[Signal])
async def get_all_signals(
    current_user: User = Depends(RequireRole(MONITOR_ROLES))
):
    """Retrieve all detected safety signals."""
    db = get_database()
    cursor = db["signals"].find().sort("cases", -1)
    raw = await cursor.to_list(length=500)
    for s in raw:
        s["id"] = str(s["_id"])
    return [Signal(**s) for s in raw]


@router.get("/high-risk", response_model=list[Signal])
async def get_high_risk_signals(
    current_user: User = Depends(RequireRole(MONITOR_ROLES))
):
    """Return only High risk signals."""
    db = get_database()
    cursor = db["signals"].find({"risk_level": "High"}).sort("cases", -1)
    raw = await cursor.to_list(length=500)
    for s in raw:
        s["id"] = str(s["_id"])
    return [Signal(**s) for s in raw]

    """
    Trigger safety signal detection across all ADR reports.
    Groups by drug+reaction, counts occurrences, assigns risk levels,
    and upserts results into the 'signals' collection.
    Only accessible to analysts and admins.
    """
    db = get_database()
    signals = await detect_signals(db)
    # Return the detected signals (may be empty if not enough reports yet)
    for s in signals:
        s.pop("_id", None)   # Remove raw Mongo id if present
    return [Signal(**s) for s in signals]


@router.get("/", response_model=list[Signal])
async def get_all_signals(
    current_user: User = Depends(RequireRole(["analyst", "admin", "doctor"]))
):
    """
    Retrieve all previously detected safety signals from the 'signals' collection.
    """
    db = get_database()
    cursor = db["signals"].find().sort("cases", -1)
    raw = await cursor.to_list(length=500)
    result = []
    for s in raw:
        s["id"] = str(s["_id"])
        result.append(Signal(**s))
    return result


@router.get("/high-risk", response_model=list[Signal])
async def get_high_risk_signals(
    current_user: User = Depends(RequireRole(["analyst", "admin", "doctor"]))
):
    """Return only signals classified as High risk."""
    db = get_database()
    cursor = db["signals"].find({"risk_level": "High"}).sort("cases", -1)
    raw = await cursor.to_list(length=500)
    result = []
    for s in raw:
        s["id"] = str(s["_id"])
        result.append(Signal(**s))
    return result
