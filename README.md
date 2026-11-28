# CV ↔ Job Matcher

An LLM-powered REST API that compares a CV with a job description. It returns a match score,
matched and missing skills, concrete recommendations, and a tailored cover letter in English or Arabic.

I built it while applying to graduate development programs, to see quickly how well my CV fits each
role and which skills I should work on next.

## Features

- **CV ↔ job matching**: score (0–100), verdict, matched and missing skills, strengths, recommendations
- **PDF upload**: extracts text from a CV in `.pdf`, `.txt` or `.md`
- **Web interface**: upload a CV, paste a job, and see the score, skills and recommendations in the browser
- **Cover letter generation** in English or Arabic, with a choice of tone
- **Provider-agnostic LLM layer**: Google Gemini or Anthropic Claude, switched with one environment variable
- **Structured output**: the LLM returns JSON validated with Pydantic, plus an automatic repair retry if the JSON is invalid
- **History and analytics**: every match is stored in SQLite; `/stats` uses pandas to show the average score
  and the skills that come up missing most often across all applications
- **Tests and CI**: pytest suite with an offline mock provider, run by GitHub Actions on every push

## Architecture

```mermaid
flowchart LR
    Client[Web UI / Swagger UI] -->|REST| API[FastAPI app]
    API --> Parser[PDF / text parser]
    API --> Matcher[Matcher: prompts + JSON validation]
    Matcher --> Factory{LLM provider}
    Factory --> Gemini[Gemini REST API]
    Factory --> Claude[Claude REST API]
    Factory --> Mock[Mock provider for tests]
    API --> DB[(SQLite)]
    DB --> Stats[pandas analytics]
```

## Tech stack

Python 3.10+, FastAPI, Pydantic, httpx, pypdf, pandas, SQLite, pytest, Ruff, GitHub Actions.

## Getting started

```bash
git clone https://github.com/AhmadDahlawi/cv-job-matcher.git
cd cv-job-matcher

python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate

pip install -r requirements.txt
cp .env.example .env      # Windows: copy .env.example .env
```

Open `.env` and set a provider and its key:

| Variable | Description |
|---|---|
| `LLM_PROVIDER` | `gemini` (free tier), `claude`, or `mock` (offline, no key) |
| `GEMINI_API_KEY` | Free key from [Google AI Studio](https://aistudio.google.com/apikey) |
| `ANTHROPIC_API_KEY` | Key from the [Anthropic Console](https://console.anthropic.com) |
| `GEMINI_MODEL` / `CLAUDE_MODEL` | Model names (defaults: `gemini-2.5-flash`, `claude-haiku-5-5`) |

Run the API:

```bash
uvicorn app.main:app --reload
```

Then open **http://127.0.0.1:8000** for the web interface,
or **http://127.0.0.1:8000/docs** for the interactive API documentation (Swagger UI).

## API

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/` | Web interface |
| `POST` | `/parse-cv` | Extract text from an uploaded CV (PDF/TXT/MD) |
| `GET` | `/health` | Service status and active provider |
| `POST` | `/match` | Compare CV text with a job description (JSON body) |
| `POST` | `/match/upload` | Upload a CV file + job description (multipart form) |
| `POST` | `/cover-letter` | Generate a tailored cover letter (`language`: `en` / `ar`) |
| `GET` | `/history` | Recent matches |
| `GET` | `/history/{id}` | Full result of one match |
| `GET` | `/stats` | Average score, best match, most frequently missing skills |

### Example

```bash
curl -X POST http://127.0.0.1:8000/match/upload \
  -F cv_file=@my_cv.pdf \
  -F "job_text=$(cat samples/sample_job.txt)" \
  -F job_title="Junior AI Engineer"
```

```json
{
  "id": 1,
  "provider": "gemini",
  "job_title": "Junior AI Engineer",
  "result": {
    "match_score": 72,
    "verdict": "moderate",
    "matched_skills": ["Python", "REST APIs", "Git", "GitHub"],
    "missing_skills": ["Docker", "Cloud (AWS/Azure)"],
    "strengths": ["Built REST APIs in a team project", "..."],
    "recommendations": ["Containerise one of your projects with Docker", "..."],
    "summary": "..."
  }
}
```

## Prompt engineering approach

- **Role + rubric**: the system prompt defines a recruiter role and a scoring rubric, so scores are consistent between runs.
- **Evidence rule**: a skill only counts as matched when the CV shows evidence of it.
- **Data isolation**: the CV and job description are wrapped in `<cv>` and `<job_description>` tags and marked as data,
  which reduces prompt-injection risk from uploaded documents.
- **Structured output**: the exact JSON schema is in the prompt, Gemini's JSON response mode is enabled,
  and the response is validated with Pydantic.
- **Self-repair**: if validation fails, the model gets the error and its previous answer and is asked to fix it.
- **Temperature per task**: low for scoring (consistency), higher for cover letters (more natural writing).
- **No hallucinated experience**: the cover-letter prompt forbids inventing facts that are not in the CV.

## Tests

```bash
pip install -r requirements-dev.txt
pytest -v
ruff check .
```

Tests use a mock provider, so they run offline with no API key. The same checks run in GitHub Actions.

## Project structure

```
app/
  main.py        FastAPI endpoints
  static/        Web interface (HTML, CSS, JavaScript)
  matcher.py     LLM calls, JSON parsing, validation and repair
  prompts.py     Prompt templates
  schemas.py     Pydantic request/response models
  parser.py      PDF/text extraction
  db.py          SQLite storage
  analytics.py   pandas statistics
  config.py      Settings from .env
  llm/           Provider interface + Gemini, Claude and mock implementations
tests/           pytest suite
samples/         Sample CV and job description
```

## Roadmap

- Docker image and cloud deployment
- Semantic skill matching with embeddings
- Batch comparison of one CV against several jobs

## License

MIT
