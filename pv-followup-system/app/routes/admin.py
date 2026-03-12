from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from datetime import datetime
from bson import ObjectId

from app.models.user import User
from app.services.auth_service import RequireRole
from app.database.mongodb import get_database

router = APIRouter(prefix="/admin", tags=["Admin"])

admin_only = RequireRole(["admin"])


# ── Input schemas ────────────────────────────────────────────
class RoleUpdateRequest(BaseModel):
    role: str   # "doctor" | "analyst" | "admin"


# ── GET /admin/users — list all users ────────────────────────
@router.get("/users")
async def list_all_users(current_user: User = Depends(admin_only)):
    """Return all registered users (passwords excluded)."""
    db = get_database()
    cursor = db["users"].find({}, {"hashed_password": 0})
    users = await cursor.to_list(length=500)
    for u in users:
        u["id"] = str(u.pop("_id"))
    return {"total": len(users), "users": users}


# ── GET /admin/users/{user_id} — single user detail ──────────
@router.get("/users/{user_id}")
async def get_user(user_id: str, current_user: User = Depends(admin_only)):
    if not ObjectId.is_valid(user_id):
        raise HTTPException(status_code=400, detail="Invalid user_id")
    db = get_database()
    user = await db["users"].find_one({"_id": ObjectId(user_id)}, {"hashed_password": 0})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    user["id"] = str(user.pop("_id"))
    return user


# ── PATCH /admin/users/{user_id}/role — change a user's role ─
@router.patch("/users/{user_id}/role")
async def update_user_role(
    user_id: str,
    body: RoleUpdateRequest,
    current_user: User = Depends(admin_only)
):
    if not ObjectId.is_valid(user_id):
        raise HTTPException(status_code=400, detail="Invalid user_id")
    if body.role not in ("doctor", "analyst", "admin"):
        raise HTTPException(status_code=400, detail="Role must be doctor, analyst, or admin")
    db = get_database()
    result = await db["users"].update_one(
        {"_id": ObjectId(user_id)},
        {"$set": {"role": body.role}}
    )
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="User not found")
    return {"message": f"Role updated to '{body.role}'", "user_id": user_id}


# ── DELETE /admin/users/{user_id} — remove a user ───────────
@router.delete("/users/{user_id}", status_code=status.HTTP_200_OK)
async def delete_user(user_id: str, current_user: User = Depends(admin_only)):
    if not ObjectId.is_valid(user_id):
        raise HTTPException(status_code=400, detail="Invalid user_id")
    if user_id == current_user.id:
        raise HTTPException(status_code=400, detail="You cannot delete your own account")
    db = get_database()
    result = await db["users"].delete_one({"_id": ObjectId(user_id)})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="User not found")
    return {"message": "User deleted", "user_id": user_id}


# ── GET /admin/overview — system-wide stats ──────────────────
@router.get("/overview")
async def admin_overview(current_user: User = Depends(admin_only)):
    """High-level system statistics for the admin panel."""
    db = get_database()

    users_by_role_pipeline = [
        {"$group": {"_id": "$role", "count": {"$sum": 1}}}
    ]
    role_cursor = db["users"].aggregate(users_by_role_pipeline)
    roles = {doc["_id"]: doc["count"] for doc in await role_cursor.to_list(length=10)}

    total_reports    = await db["reports"].count_documents({})
    complete_reports = await db["reports"].count_documents({"status": "complete"})
    total_followups  = await db["followups"].count_documents({})
    open_followups   = await db["followups"].count_documents({"status": "pending"})
    total_signals    = await db["signals"].count_documents({})
    high_signals     = await db["signals"].count_documents({"risk_level": "High"})

    return {
        "users": {
            "total": sum(roles.values()),
            "by_role": roles
        },
        "reports": {
            "total": total_reports,
            "complete": complete_reports,
            "incomplete": total_reports - complete_reports,
            "completion_rate_pct": round((complete_reports / total_reports) * 100, 1) if total_reports else 0
        },
        "followups": {
            "total": total_followups,
            "open": open_followups,
            "closed": total_followups - open_followups
        },
        "signals": {
            "total": total_signals,
            "high_risk": high_signals
        },
        "generated_at": datetime.utcnow().isoformat()
    }


# ── DELETE /admin/reports/{report_id} — hard delete a report ─
@router.delete("/reports/{report_id}")
async def delete_report(report_id: str, current_user: User = Depends(admin_only)):
    """Permanently remove a report and its associated follow-ups."""
    if not ObjectId.is_valid(report_id):
        raise HTTPException(status_code=400, detail="Invalid report_id")
    db = get_database()
    result = await db["reports"].delete_one({"_id": ObjectId(report_id)})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Report not found")
    # Cascade: remove associated follow-ups
    await db["followups"].delete_many({"report_id": report_id})
    return {"message": "Report and associated follow-ups deleted", "report_id": report_id}
