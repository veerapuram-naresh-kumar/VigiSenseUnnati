from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from app.models.user import User
from app.services.auth_service import RequireRole
from app.services.nlp_service import analyse_report_text
from app.database.mongodb import get_database
from bson import ObjectId

router = APIRouter(prefix="/nlp", tags=["NLP Analysis"])


class TextAnalysisRequest(BaseModel):
    text: str


@router.post("/analyse")
async def analyse_text(
    body: TextAnalysisRequest,
    current_user: User = Depends(RequireRole(["doctor", "analyst", "admin"]))
):
    """Analyse a free-text ADR description and extract NLP insights."""
    if len(body.text.strip()) < 10:
        raise HTTPException(status_code=400, detail="Text too short to analyse.")
    return analyse_report_text(body.text)


@router.post("/analyse-report/{report_id}")
async def analyse_existing_report(
    report_id: str,
    current_user: User = Depends(RequireRole(["analyst", "admin"]))
):
    """Run NLP analysis on an existing report's reaction field and persist results."""
    if not ObjectId.is_valid(report_id):
        raise HTTPException(status_code=400, detail="Invalid report_id")
    db = get_database()
    report = await db["reports"].find_one({"_id": ObjectId(report_id)})
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")

    text = f"{report.get('drug_name', '')} {report.get('reaction', '')} {report.get('outcome', '')}"
    analysis = analyse_report_text(text.strip())

    # Persist NLP results back to the report document
    await db["reports"].update_one(
        {"_id": ObjectId(report_id)},
        {"$set": {"nlp_analysis": analysis}}
    )
    return {"report_id": report_id, "nlp_analysis": analysis}
