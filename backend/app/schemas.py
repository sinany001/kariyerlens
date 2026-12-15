from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field

Lang = Literal["tr", "en"]


class RegisterIn(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=255)
    password: str = Field(min_length=8, max_length=128)
    preferred_language: Lang = "tr"


class LoginIn(BaseModel):
    email: EmailStr
    password: str


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    email: str
    full_name: str
    preferred_language: Lang


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class UserUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=255)
    preferred_language: Lang | None = None


class CVOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    filename: str
    language: str
    parsed: dict
    created_at: datetime


class CVDetail(CVOut):
    raw_text: str


class JobIn(BaseModel):
    title: str = Field(min_length=2, max_length=255)
    company: str | None = Field(default=None, max_length=255)
    text: str = Field(min_length=50, max_length=20000)


class JobOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    title: str
    company: str | None
    language: str
    parsed: dict
    created_at: datetime


class AnalysisIn(BaseModel):
    cv_id: int
    job_id: int
    output_language: Lang | None = None
    use_llm: bool = True


class AnalysisSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    cv_id: int
    job_id: int
    score: float
    output_language: str
    recommendation_source: str
    created_at: datetime
    job_title: str
    company: str | None
    cv_filename: str


class AnalysisOut(AnalysisSummary):
    result: dict
