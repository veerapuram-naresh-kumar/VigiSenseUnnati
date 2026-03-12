from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime
from enum import Enum

class SeverityEnum(str, Enum):
    mild = "Mild"
    moderate = "Moderate"
    severe = "Severe"
    critical = "Critical"

class ReportStatusEnum(str, Enum):
    complete = "complete"
    incomplete = "incomplete"

class ADRReportCreate(BaseModel):
    drug_name: str = Field(..., description="Name of the drug suspected to have caused the reaction")
    reaction: str = Field(..., description="Description of the adverse drug reaction")
    severity: SeverityEnum = Field(..., description="Severity level of the reaction")
    patient_age: int = Field(..., ge=0, le=130, description="Age of the patient in years")
    dosage: Optional[str] = Field(None, description="Dosage administered (e.g., 500mg twice daily)")
    treatment_duration: Optional[str] = Field(None, description="Duration of treatment (e.g., 7 days)")
    outcome: Optional[str] = Field(None, description="Clinical outcome of the patient")

class ADRReport(BaseModel):
    id: Optional[str] = None
    doctor_id: str
    drug_name: str
    reaction: str
    severity: SeverityEnum
    patient_age: int
    dosage: Optional[str] = None
    treatment_duration: Optional[str] = None
    outcome: Optional[str] = None
    status: ReportStatusEnum
    created_at: datetime = Field(default_factory=datetime.utcnow)

class ADRReportResponse(BaseModel):
    report_id: str
    status: ReportStatusEnum
    message: str
