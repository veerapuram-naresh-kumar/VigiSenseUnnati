from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime

class Report(BaseModel):
    id: Optional[str] = None
    patient_id: Optional[str] = None
    symptom: str = Field(..., description="The reported symptom or adverse event")
    severity: str = Field(..., description="The severity of the symptom (e.g., mild, moderate, severe)")
    timeline: str = Field(..., description="The timeline or onset of the symptom")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    
class ReportCreate(BaseModel):
    symptom: str
    severity: str
    timeline: str
