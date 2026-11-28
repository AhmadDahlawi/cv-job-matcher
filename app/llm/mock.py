"""Offline provider used for tests and demos without an API key.

It does a simple keyword comparison so results still depend on the input.
"""

import json
import re

from app.llm.base import LLMProvider

# fmt: off
SKILL_VOCABULARY = [
    "python", "java", "javascript", "typescript", "sql", "git", "github", "docker",
    "kubernetes", "aws", "azure", "gcp", "fastapi", "flask", "django", "react",
    "pandas", "numpy", "machine learning", "deep learning", "llm", "nlp",
    "prompt engineering", "rest api", "power bi", "excel", "tableau", "linux",
    "communication", "teamwork", "agile", "scrum",
]
# fmt: on


def _skills_in(text: str) -> set[str]:
    lowered = text.lower()
    return {skill for skill in SKILL_VOCABULARY if re.search(rf"\b{re.escape(skill)}s?\b", lowered)}


def _section(prompt: str, tag: str) -> str:
    match = re.search(rf"<{tag}>(.*?)</{tag}>", prompt, flags=re.DOTALL)
    return match.group(1) if match else ""


class MockProvider(LLMProvider):
    name = "mock"

    def generate(self, system, prompt, *, json_mode=False, temperature=0.2, max_tokens=2048):
        cv_skills = _skills_in(_section(prompt, "cv"))
        job_skills = _skills_in(_section(prompt, "job_description"))

        if not json_mode:
            matched = ", ".join(sorted(cv_skills & job_skills)) or "my technical background"
            return (
                "Dear Hiring Manager,\n\n"
                f"I am excited to apply for this role. My experience with {matched} "
                "matches what your team is looking for.\n\n"
                "Sincerely,\nCandidate"
            )

        matched = sorted(cv_skills & job_skills)
        missing = sorted(job_skills - cv_skills)
        score = round(100 * len(matched) / len(job_skills)) if job_skills else 50
        verdict = "strong" if score >= 75 else "moderate" if score >= 50 else "weak"
        return json.dumps(
            {
                "match_score": score,
                "verdict": verdict,
                "matched_skills": matched,
                "missing_skills": missing,
                "strengths": [f"Hands-on experience with {s}" for s in matched[:3]],
                "recommendations": [f"Build a small project that uses {s}" for s in missing[:3]],
                "summary": f"Keyword-based mock analysis: {len(matched)} of {len(job_skills)} skills matched.",
            }
        )
