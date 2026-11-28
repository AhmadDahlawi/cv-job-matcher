"""FastAPI application: REST endpoints for matching, cover letters, history and stats."""

from pathlib import Path

from fastapi import Depends, FastAPI, File, Form, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse

from app import __version__, analytics, db
from app.config import get_settings
from app.llm import LLMError, LLMProvider, get_provider
from app.matcher import analyze_match, write_cover_letter
from app.parser import extract_text
from app.schemas import (
    CoverLetterRequest,
    CoverLetterResponse,
    HistoryItem,
    MatchRequest,
    MatchResponse,
    ParsedCV,
    StatsResponse,
)

STATIC_DIR = Path(__file__).parent / "static"

app = FastAPI(
    title="CV ↔ Job Matcher",
    version=__version__,
    description=(
        "Compare a CV with a job description using an LLM (Gemini or Claude). "
        "Get a match score, matched and missing skills, recommendations and a tailored cover letter."
    ),
)


# ---------- dependencies (overridden in tests) ----------


def get_llm() -> LLMProvider:
    try:
        return get_provider(get_settings())
    except LLMError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


def get_db_path() -> str:
    return get_settings().db_path


# ---------- helpers ----------


def _run_match(
    provider: LLMProvider, db_path: str, cv_text: str, job_text: str, job_title: str | None, company: str | None
) -> MatchResponse:
    try:
        result = analyze_match(provider, cv_text, job_text)
    except LLMError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    match_id, created_at = db.save_match(
        db_path, provider=provider.name, job_title=job_title, company=company, result=result
    )
    return MatchResponse(
        id=match_id, created_at=created_at, provider=provider.name, job_title=job_title, company=company, result=result
    )


# ---------- endpoints ----------


@app.get("/", include_in_schema=False)
def home() -> FileResponse:
    """Serve the web interface."""
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/health", tags=["system"])
def health() -> dict:
    settings = get_settings()
    return {"status": "ok", "version": __version__, "provider": settings.llm_provider}


@app.post("/match", response_model=MatchResponse, tags=["matching"])
def match(
    request: MatchRequest, provider: LLMProvider = Depends(get_llm), db_path: str = Depends(get_db_path)
) -> MatchResponse:
    """Compare CV text with a job description."""
    return _run_match(provider, db_path, request.cv_text, request.job_text, request.job_title, request.company)


@app.post("/parse-cv", response_model=ParsedCV, tags=["matching"])
async def parse_cv(cv_file: UploadFile = File(..., description="CV as .pdf, .txt or .md")) -> ParsedCV:
    """Extract plain text from an uploaded CV so it can be reviewed before analysis."""
    content = await cv_file.read()
    try:
        cv_text = extract_text(cv_file.filename or "", content)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return ParsedCV(filename=cv_file.filename or "", cv_text=cv_text, characters=len(cv_text))


@app.post("/match/upload", response_model=MatchResponse, tags=["matching"])
async def match_upload(
    cv_file: UploadFile = File(..., description="CV as .pdf, .txt or .md"),
    job_text: str = Form(..., min_length=50),
    job_title: str | None = Form(None),
    company: str | None = Form(None),
    provider: LLMProvider = Depends(get_llm),
    db_path: str = Depends(get_db_path),
) -> MatchResponse:
    """Upload a CV file and compare it with a job description."""
    content = await cv_file.read()
    try:
        cv_text = extract_text(cv_file.filename or "", content)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return _run_match(provider, db_path, cv_text, job_text, job_title, company)


@app.post("/cover-letter", response_model=CoverLetterResponse, tags=["writing"])
def cover_letter(request: CoverLetterRequest, provider: LLMProvider = Depends(get_llm)) -> CoverLetterResponse:
    """Generate a tailored cover letter in English or Arabic."""
    try:
        letter = write_cover_letter(provider, request)
    except LLMError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    return CoverLetterResponse(provider=provider.name, language=request.language, cover_letter=letter)


@app.get("/history", response_model=list[HistoryItem], tags=["history"])
def history(limit: int = Query(20, ge=1, le=100), db_path: str = Depends(get_db_path)) -> list[dict]:
    """List recent matches, newest first."""
    return db.list_matches(db_path, limit)


@app.get("/history/{match_id}", response_model=MatchResponse, tags=["history"])
def history_item(match_id: int, db_path: str = Depends(get_db_path)) -> dict:
    """Get the full result of a saved match."""
    item = db.get_match(db_path, match_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Match not found")
    return item


@app.get("/stats", response_model=StatsResponse, tags=["history"])
def stats(db_path: str = Depends(get_db_path)) -> dict:
    """Average score, best match and the skills most often missing across all applications."""
    return analytics.compute_stats(db.load_dataframe(db_path))
