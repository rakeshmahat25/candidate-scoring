from pydantic import BaseModel, EmailStr, Field, field_validator, ConfigDict
from typing import List, Optional
from datetime import datetime

class UserCreate(BaseModel):
    email: EmailStr
    password: str

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class Token(BaseModel):
    access_token: str
    token_type: str

class UserOut(BaseModel):
    id: int
    email: str
    role: str
    model_config = ConfigDict(from_attributes=True)

class ScoreBase(BaseModel):
    category: str
    score: int = Field(ge=1, le=5)
    note: Optional[str] = ""

class ScoreCreate(ScoreBase):
    pass

class ScoreOut(ScoreBase):
    id: int
    candidate_id: int
    reviewer_id: int
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)

class CandidateBase(BaseModel):
    name: str
    email: str
    role_applied: str
    skills: List[str]

    @field_validator('skills', mode='before')
    @classmethod
    def split_skills(cls, v):
        if isinstance(v, str):
            return [s.strip() for s in v.split(",") if s.strip()]
        return v

class CandidateCreate(CandidateBase):
    pass

class CandidateUpdate(BaseModel):
    status: Optional[str] = None
    internal_notes: Optional[str] = None

class CandidateOut(CandidateBase):
    id: int
    status: str
    internal_notes: Optional[str] = None
    created_at: datetime
    scores: List[ScoreOut] = []
    ai_summary: Optional[str] = None
    model_config = ConfigDict(from_attributes=True)

class CandidateListResponse(BaseModel):
    total: int
    candidates: List[CandidateOut]

class AISummaryResponse(BaseModel):
    summary: str