from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict


class ProblemSummary(BaseModel):
    id: str
    title: str
    difficulty: str

    model_config = ConfigDict(from_attributes=True)


class ProblemDetail(BaseModel):
    id: str
    title: str
    description: str
    difficulty: str
    starter_code: str

    model_config = ConfigDict(from_attributes=True)


class SubmissionCreate(BaseModel):
    code: str


class SubmissionResponse(BaseModel):
    id: str
    problem_id: str
    status: str
    message: Optional[str] = None
    details: Optional[str] = None
    submitted_at: datetime

    model_config = ConfigDict(from_attributes=True)


class RootResponse(BaseModel):
    status: str
    service: str


class HealthResponse(BaseModel):
    status: str
