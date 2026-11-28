"""Request and response models (validated by Pydantic)."""

from typing import Literal

from pydantic import BaseModel, Field

MIN_TEXT = 50


class MatchRequest(BaseModel):
    cv_text: str = Field(min_length=MIN_TEXT, max_length=30_000, description="Plain text of the CV")
    job_text: str = Field(min_length=MIN_TEXT, max_length=20_000, description="Job description")
    job_title: str | None = Field(default=None, max_length=200)
    company: str | None = Field(default=None, max_length=200)


class ParsedCV(BaseModel):
    filename: str
    cv_text: str
    characters: int


class MatchResult(BaseModel):
    match_score: int = Field(ge=0, le=100)
    verdict: Literal["strong", "moderate", "weak"]
    matched_skills: list[str]
    missing_skills: list[str]
    strengths: list[str]
    recommendations: list[str]
    summary: str


class MatchResponse(BaseModel):
    id: int
    created_at: str
    provider: str
    job_title: str | None
    company: str | None
    result: MatchResult


class HistoryItem(BaseModel):
    id: int
    created_at: str
    provider: str
    job_title: str | None
    company: str | None
    match_score: int
    verdict: str


class CoverLetterRequest(BaseModel):
    cv_text: str = Field(min_length=MIN_TEXT, max_length=30_000)
    job_text: str = Field(min_length=MIN_TEXT, max_length=20_000)
    job_title: str | None = Field(default=None, max_length=200)
    company: str | None = Field(default=None, max_length=200)
    language: Literal["en", "ar"] = "en"
    tone: Literal["formal", "friendly", "confident"] = "formal"


class CoverLetterResponse(BaseModel):
    provider: str
    language: str
    cover_letter: str


class SkillCount(BaseModel):
    skill: str
    count: int


class BestMatch(BaseModel):
    id: int
    job_title: str | None
    company: str | None
    match_score: int


class StatsResponse(BaseModel):
    total_matches: int
    average_score: float | None
    best_match: BestMatch | None
    verdict_counts: dict[str, int]
    top_missing_skills: list[SkillCount]
