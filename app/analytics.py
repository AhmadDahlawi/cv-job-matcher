"""Aggregate statistics over saved matches, computed with pandas."""

import pandas as pd


def compute_stats(df: pd.DataFrame, top_n: int = 10) -> dict:
    if df.empty:
        return {
            "total_matches": 0,
            "average_score": None,
            "best_match": None,
            "verdict_counts": {},
            "top_missing_skills": [],
        }

    best = df.loc[df["match_score"].idxmax()]

    # One row per missing skill, normalised so "Docker" and "docker " count together.
    skills = df["missing_skills"].explode().dropna().astype(str).str.strip().str.lower()
    skills = skills[skills != ""]
    top = skills.value_counts().head(top_n)

    return {
        "total_matches": int(len(df)),
        "average_score": round(float(df["match_score"].mean()), 1),
        "best_match": {
            "id": int(best["id"]),
            "job_title": best["job_title"],
            "company": best["company"],
            "match_score": int(best["match_score"]),
        },
        "verdict_counts": {str(k): int(v) for k, v in df["verdict"].value_counts().items()},
        "top_missing_skills": [{"skill": s, "count": int(c)} for s, c in top.items()],
    }
