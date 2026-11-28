import pytest
from fastapi.testclient import TestClient

from app.llm.mock import MockProvider
from app.main import app, get_db_path, get_llm
from app.matcher import analyze_match, parse_json_object

CV = (
    "Ahmad - Software Engineering graduate. Built REST API projects with Python, FastAPI and SQL. "
    "Uses Git and GitHub daily. Completed a course on prompt engineering and LLM APIs."
)
JOB = (
    "We are hiring a junior AI engineer. Requirements: Python, REST API design, Git, GitHub, "
    "prompt engineering, Docker and AWS. Good communication is a plus."
)


@pytest.fixture
def client(tmp_path):
    app.dependency_overrides[get_llm] = lambda: MockProvider()
    app.dependency_overrides[get_db_path] = lambda: str(tmp_path / "test.db")
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_match_returns_valid_result_and_is_saved(client):
    response = client.post("/match", json={"cv_text": CV, "job_text": JOB, "job_title": "AI Engineer"})
    assert response.status_code == 200
    body = response.json()
    result = body["result"]
    assert 0 <= result["match_score"] <= 100
    assert "python" in result["matched_skills"]
    assert "docker" in result["missing_skills"]

    saved = client.get(f"/history/{body['id']}")
    assert saved.status_code == 200
    assert saved.json()["result"] == result


def test_short_input_is_rejected(client):
    response = client.post("/match", json={"cv_text": "too short", "job_text": JOB})
    assert response.status_code == 422


def test_upload_text_cv(client):
    response = client.post(
        "/match/upload",
        files={"cv_file": ("cv.txt", CV.encode(), "text/plain")},
        data={"job_text": JOB, "company": "Example Co"},
    )
    assert response.status_code == 200
    assert response.json()["company"] == "Example Co"


def test_home_serves_web_ui(client):
    response = client.get("/")
    assert response.status_code == 200
    assert "CV ↔ Job Matcher" in response.text


def test_parse_cv(client):
    response = client.post("/parse-cv", files={"cv_file": ("cv.txt", CV.encode(), "text/plain")})
    assert response.status_code == 200
    assert response.json()["characters"] == len(CV)


def test_upload_rejects_unsupported_file(client):
    response = client.post(
        "/match/upload",
        files={"cv_file": ("cv.docx", b"binary", "application/octet-stream")},
        data={"job_text": JOB},
    )
    assert response.status_code == 422


def test_history_and_stats(client):
    for title in ["AI Engineer", "Data Analyst"]:
        client.post("/match", json={"cv_text": CV, "job_text": JOB, "job_title": title})

    history = client.get("/history").json()
    assert [item["job_title"] for item in history] == ["Data Analyst", "AI Engineer"]

    stats = client.get("/stats").json()
    assert stats["total_matches"] == 2
    assert stats["average_score"] is not None
    top_skills = {item["skill"] for item in stats["top_missing_skills"]}
    assert {"docker", "aws"} <= top_skills


def test_stats_empty(client):
    stats = client.get("/stats").json()
    assert stats["total_matches"] == 0
    assert stats["best_match"] is None


def test_missing_history_item(client):
    assert client.get("/history/999").status_code == 404


def test_cover_letter(client):
    response = client.post("/cover-letter", json={"cv_text": CV, "job_text": JOB, "language": "en"})
    assert response.status_code == 200
    assert "Dear Hiring Manager" in response.json()["cover_letter"]


def test_parse_json_handles_markdown_fences():
    assert parse_json_object('```json\n{"a": 1}\n```') == {"a": 1}
    assert parse_json_object('Here you go: {"a": 2} hope it helps') == {"a": 2}


def test_invalid_json_is_repaired():
    class FlakyProvider(MockProvider):
        calls = 0

        def generate(self, system, prompt, **kwargs):
            FlakyProvider.calls += 1
            if FlakyProvider.calls == 1:
                return "Sorry, here is my analysis in plain text."
            return super().generate(system, f"<cv>{CV}</cv><job_description>{JOB}</job_description>", **kwargs)

    result = analyze_match(FlakyProvider(), CV, JOB)
    assert FlakyProvider.calls == 2
    assert result.verdict in {"strong", "moderate", "weak"}
