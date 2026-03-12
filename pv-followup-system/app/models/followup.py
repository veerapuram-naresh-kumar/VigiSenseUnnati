from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime
from enum import Enum


class FollowupStatusEnum(str, Enum):
    pending = "pending"
    completed = "completed"


class FollowupQuestion(BaseModel):
    field: str
    question: str


class Followup(BaseModel):
    id: Optional[str] = None
    report_id: str
    doctor_id: str
    questions: list[FollowupQuestion]
    status: FollowupStatusEnum = FollowupStatusEnum.pending
    created_at: datetime = Field(default_factory=datetime.utcnow)
    completed_at: Optional[datetime] = None


class FollowupCreateRequest(BaseModel):
    report_id: str = Field(..., description="The MongoDB _id of the ADR report to generate follow-ups for")


class FollowupResponse(BaseModel):
    followup_id: str
    report_id: str
    doctor_id: str
    questions: list[FollowupQuestion]
    status: FollowupStatusEnum
    message: str
