from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


class Signal(BaseModel):
    id: Optional[str] = None
    drug: str
    reaction: str
    cases: int
    risk_level: str          # "Low" | "Medium" | "High"
    severities: list[str] = []
    report_ids: list[str] = []
    detected_at: datetime = Field(default_factory=datetime.utcnow)
