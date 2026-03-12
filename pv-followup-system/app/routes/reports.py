from fastapi import APIRouter, Depends, HTTPException, status
from datetime import datetime
from app.models.adr_report import ADRReportCreate, ADRReport, ADRReportResponse, ReportStatusEnum
from app.models.user import User
from app.services.auth_service import get_current_user, RequireRole
from app.services.report_checker import annotate_report, detect_missing_fields
from app.services.followup_service import generate_followup_questions
from app.database.mongodb import get_database

router = APIRouter(prefix="/report", tags=["ADR Reports"])

# Only "doctor" role can POST a report
doctor_only = RequireRole(["doctor"])

@router.post("/", response_model=ADRReportResponse, status_code=status.HTTP_201_CREATED)
async def submit_adr_report(
    report_data: ADRReportCreate,
    current_user: User = Depends(doctor_only)
):
    db = get_database()

    # Build raw report dict and run it through the centralised checker service
    report_doc = {
        "doctor_id": current_user.id,
        "drug_name": report_data.drug_name,
        "reaction": report_data.reaction,
        "severity": report_data.severity.value,
        "patient_age": report_data.patient_age,
        "dosage": report_data.dosage,
        "treatment_duration": report_data.treatment_duration,
        "outcome": report_data.outcome,
        "created_at": datetime.utcnow()
    }

    # annotate_report adds 'status' and 'missing_fields' keys in-place
    annotate_report(report_doc)

    missing: list[str] = report_doc.get("missing_fields", [])
    report_status = ReportStatusEnum(report_doc["status"])

    result = await db["reports"].insert_one(report_doc)
    report_id_str = str(result.inserted_id)

    # ── Auto-generate follow-up if incomplete ──
    if missing:
        questions_raw = generate_followup_questions(missing, report_doc)
        followup_doc = {
            "report_id": report_id_str,
            "doctor_id": current_user.id,
            "questions": questions_raw,
            "status": "pending",
            "created_at": datetime.utcnow(),
            "completed_at": None
        }
        await db["followups"].insert_one(followup_doc)

    return ADRReportResponse(
        report_id=report_id_str,
        status=report_status,
        message=(
            f"Report submitted successfully (ID: {report_id_str}). All fields complete."
            if not missing
            else f"Report saved (ID: {report_id_str}). Marked INCOMPLETE. A follow-up request has been automatically generated for missing fields: {', '.join(missing)}"
        )
    )

@router.get("/", response_model=list[ADRReport])
async def get_all_reports(
    current_user: User = Depends(RequireRole(["doctor", "analyst", "admin"]))
):
    db = get_database()
    cursor = db["reports"].find()
    reports = await cursor.to_list(length=100)
    for r in reports:
        r["id"] = str(r["_id"])
    return [ADRReport(**r) for r in reports]

@router.get("/my", response_model=list[ADRReport])
async def get_my_reports(
    current_user: User = Depends(doctor_only)
):
    """Fetch only the reports submitted by the currently logged-in doctor, newest first."""
    db = get_database()
    cursor = db["reports"].find({"doctor_id": current_user.id}).sort("created_at", -1)
    reports = await cursor.to_list(length=100)
    for r in reports:
        r["id"] = str(r["_id"])
    return [ADRReport(**r) for r in reports]
