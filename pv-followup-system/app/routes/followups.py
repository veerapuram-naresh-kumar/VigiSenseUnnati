from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from datetime import datetime
from bson import ObjectId

from app.models.followup import (
    Followup, FollowupCreateRequest, FollowupResponse,
    FollowupStatusEnum, FollowupQuestion
)
from app.models.user import User
from app.services.auth_service import RequireRole
from app.services.report_checker import detect_missing_fields, COMPLETE_STATUS
from app.services.followup_service import generate_followup_questions
from app.database.mongodb import get_database

router = APIRouter(prefix="/followups", tags=["Follow-Ups"])

# ──────────────────────────────────────────────────
# Input schema for follow-up submission
# ──────────────────────────────────────────────────
class FollowupSubmitRequest(BaseModel):
    report_id: str
    # Keys are field names (e.g. "dosage"), values are the doctor's answers
    answers: dict[str, str]


# ──────────────────────────────────────────────────
# POST /followups/generate
# Analyst / Admin triggers follow-up generation
# ──────────────────────────────────────────────────
@router.post("/generate", response_model=FollowupResponse, status_code=status.HTTP_201_CREATED)
async def generate_followup(
    request: FollowupCreateRequest,
    current_user: User = Depends(RequireRole(["analyst", "admin"]))
):
    """
    Analyst or Admin triggers follow-up generation for an incomplete ADR report.
    Looks up the report, finds missing fields, generates questions, and stores in 'followups'.
    """
    db = get_database()

    if not ObjectId.is_valid(request.report_id):
        raise HTTPException(status_code=400, detail="Invalid report_id format")

    report = await db["reports"].find_one({"_id": ObjectId(request.report_id)})
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")

    missing = detect_missing_fields(report)
    if not missing:
        raise HTTPException(
            status_code=400,
            detail="Report is already complete. No follow-up questions needed."
        )

    questions_raw = generate_followup_questions(missing, report)
    questions = [FollowupQuestion(**q) for q in questions_raw]

    # Avoid duplicate pending follow-ups for the same report
    existing = await db["followups"].find_one({
        "report_id": request.report_id,
        "status": "pending"
    })
    if existing:
        raise HTTPException(
            status_code=409,
            detail=f"A pending follow-up already exists (id: {str(existing['_id'])}). Complete it before generating a new one."
        )

    followup_doc = {
        "report_id": request.report_id,
        "doctor_id": report["doctor_id"],
        "questions": [q.model_dump() for q in questions],
        "status": FollowupStatusEnum.pending.value,
        "created_at": datetime.utcnow(),
        "completed_at": None
    }

    result = await db["followups"].insert_one(followup_doc)

    return FollowupResponse(
        followup_id=str(result.inserted_id),
        report_id=request.report_id,
        doctor_id=report["doctor_id"],
        questions=questions,
        status=FollowupStatusEnum.pending,
        message=f"Follow-up generated with {len(questions)} question(s) for doctor {report['doctor_id']}."
    )


# ──────────────────────────────────────────────────
# POST /followups/submit
# Doctor answers follow-up questions
# ──────────────────────────────────────────────────
@router.post("/submit", status_code=status.HTTP_200_OK)
async def submit_followup_answers(
    request: FollowupSubmitRequest,
    current_user: User = Depends(RequireRole(["doctor"]))
):
    """
    Doctor submits answers to follow-up questions for one of their reports.
    - Validates ownership (only the doctor who created the report can respond)
    - Applies answered fields back to the report document
    - Re-runs completeness check and marks report COMPLETE if all fields are now filled
    - Marks the associated pending followup as completed
    """
    db = get_database()

    if not ObjectId.is_valid(request.report_id):
        raise HTTPException(status_code=400, detail="Invalid report_id format")

    # Fetch the original report
    report = await db["reports"].find_one({"_id": ObjectId(request.report_id)})
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")

    # Ownership check — only the doctor who submitted the report can answer follow-ups
    if report["doctor_id"] != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="You can only submit follow-up answers for your own reports."
        )

    # Apply the provided answers on top of existing report fields
    updated_fields = {k: v for k, v in request.answers.items() if v and v.strip()}
    if not updated_fields:
        raise HTTPException(status_code=400, detail="No valid answers provided.")

    await db["reports"].update_one(
        {"_id": ObjectId(request.report_id)},
        {"$set": updated_fields}
    )

    # Re-fetch the updated report and re-run completeness check
    updated_report = await db["reports"].find_one({"_id": ObjectId(request.report_id)})
    remaining_missing = detect_missing_fields(updated_report)

    new_status = COMPLETE_STATUS if not remaining_missing else "incomplete"

    await db["reports"].update_one(
        {"_id": ObjectId(request.report_id)},
        {"$set": {"status": new_status, "missing_fields": remaining_missing}}
    )

    # Update or close the pending followup
    if not remaining_missing:
        # Report is fully complete, close the follow-up
        followup_update = await db["followups"].update_one(
            {"report_id": request.report_id, "status": "pending"},
            {"$set": {"status": "completed", "completed_at": datetime.utcnow()}}
        )
        closed = followup_update.modified_count > 0
    else:
        # Still missing fields, regenerate questions and keep pending
        new_questions_raw = generate_followup_questions(remaining_missing, updated_report)
        await db["followups"].update_one(
            {"report_id": request.report_id, "status": "pending"},
            {"$set": {"questions": new_questions_raw}}
        )
        closed = False

    return {
        "report_id": request.report_id,
        "fields_updated": list(updated_fields.keys()),
        "report_status": new_status,
        "remaining_missing_fields": remaining_missing,
        "followup_closed": closed,
        "message": (
            "Report is now COMPLETE. Follow-up closed."
            if not remaining_missing
            else f"Partial answers saved. Report remains INCOMPLETE. Still missing: {', '.join(remaining_missing)}"
        )
    }


# ──────────────────────────────────────────────────
# GET /followups/my
# Fetch all pending follow-ups for current doctor
# ──────────────────────────────────────────────────
@router.get("/my", response_model=list[Followup])
async def get_my_followups(
    current_user: User = Depends(RequireRole(["doctor"]))
):
    """Fetch pending follow-ups for the logged-in doctor, newest first."""
    db = get_database()
    cursor = db["followups"].find({
        "doctor_id": current_user.id,
        "status": "pending"
    }).sort("created_at", -1)
    
    followups = await cursor.to_list(length=100)
    result = []
    for f in followups:
        f["id"] = str(f["_id"])
        f["questions"] = [FollowupQuestion(**q) for q in f.get("questions", [])]
        result.append(Followup(**f))
    return result

# ──────────────────────────────────────────────────
# GET /followups/{doctor_id}
# Fetch all follow-ups assigned to a doctor
# ──────────────────────────────────────────────────
@router.get("/{doctor_id}", response_model=list[Followup])
async def get_followups_for_doctor(
    doctor_id: str,
    current_user: User = Depends(RequireRole(["doctor", "analyst", "admin"]))
):
    """
    Fetch all follow-up requests assigned to a specific doctor.
    Doctors can only view their own; analysts/admins can view any.
    """
    db = get_database()

    if current_user.role == "doctor" and current_user.id != doctor_id:
        raise HTTPException(
            status_code=403,
            detail="Doctors can only view their own follow-up requests."
        )

    cursor = db["followups"].find({"doctor_id": doctor_id})
    followups = await cursor.to_list(length=100)

    result = []
    for f in followups:
        f["id"] = str(f["_id"])
        f["questions"] = [FollowupQuestion(**q) for q in f.get("questions", [])]
        result.append(Followup(**f))

    return result


# ──────────────────────────────────────────────────
# PATCH /followups/{followup_id}/complete
# Doctor manually marks a followup as done
# ──────────────────────────────────────────────────
@router.patch("/{followup_id}/complete", response_model=Followup)
async def mark_followup_complete(
    followup_id: str,
    current_user: User = Depends(RequireRole(["doctor"]))
):
    db = get_database()

    if not ObjectId.is_valid(followup_id):
        raise HTTPException(status_code=400, detail="Invalid followup_id format")

    followup = await db["followups"].find_one({"_id": ObjectId(followup_id)})
    if not followup:
        raise HTTPException(status_code=404, detail="Follow-up not found")

    if followup["doctor_id"] != current_user.id:
        raise HTTPException(status_code=403, detail="You can only complete your own follow-ups.")

    await db["followups"].update_one(
        {"_id": ObjectId(followup_id)},
        {"$set": {"status": "completed", "completed_at": datetime.utcnow()}}
    )

    followup["id"] = str(followup["_id"])
    followup["status"] = "completed"
    followup["completed_at"] = datetime.utcnow()
    followup["questions"] = [FollowupQuestion(**q) for q in followup.get("questions", [])]
    return Followup(**followup)
