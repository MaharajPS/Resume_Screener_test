import json
import re
from dataclasses import dataclass

import httpx

from app.core.config import get_settings


@dataclass
class LLMExplanation:
    summary: str


@dataclass
class LLMScore:
    score: float
    reason: str


def _fallback_summary(matched_skills: list[str], missing_skills: list[str]) -> str:
    matched = ", ".join(matched_skills[:5]) or "no clear required skills"
    missing = ", ".join(missing_skills[:5]) or "no obvious required skills"
    return (
        "LLM explanation unavailable. Deterministic analysis found "
        f"matches for {matched}; missing or unclear areas include {missing}."
    )


def _parse_json_object(text: str) -> dict:
    cleaned = (text or "").strip()
    if cleaned.startswith("```json"):
        cleaned = cleaned[7:]
    if cleaned.startswith("```"):
        cleaned = cleaned[3:]
    if cleaned.endswith("```"):
        cleaned = cleaned[:-3]
    cleaned = cleaned.strip()
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        start = cleaned.find("{")
        end = cleaned.rfind("}")
        if start >= 0 and end > start:
            return json.loads(cleaned[start : end + 1])
        raise


def _clamp_score(value: float) -> float:
    return max(0.0, min(100.0, value))


async def generate_llm_score(
    jd_text: str,
    resume_text: str,
    matched_skills: list[str],
    missing_skills: list[str],
    deterministic_score: float,
) -> LLMScore:
    settings = get_settings()
    if not settings.use_llm_scoring or not settings.openrouter_api_key:
        return LLMScore(score=deterministic_score, reason="LLM scoring disabled or unavailable.")

    prompt = f"""You are scoring resume fit for a recruiter.

Return ONLY valid JSON:
{{
  "score": number,
  "reason": "one short sentence"
}}

Rules:
- Score from 0 to 100.
- Score only evidence present in the resume against the job description.
- Do not use name, gender, age, location, email, phone, nationality, or any protected/personal attribute.
- Reward must-have skill evidence, relevant responsibilities, experience, and qualifications.
- Penalize missing must-have evidence.
- Keep reason concise.

Job Description:
{jd_text[: settings.max_jd_chars_for_llm]}

Matched deterministic requirements:
{", ".join(matched_skills) or "none"}

Missing deterministic requirements:
{", ".join(missing_skills[:20]) or "none"}

Current deterministic score:
{deterministic_score}

Resume:
{resume_text[: settings.max_resume_chars_for_llm]}
"""

    try:
        async with httpx.AsyncClient(timeout=settings.openrouter_timeout_seconds) as client:
            response = await client.post(
                settings.openrouter_url,
                headers={
                    "Authorization": f"Bearer {settings.openrouter_api_key}",
                    "Content-Type": "application/json",
                    "HTTP-Referer": "http://localhost",
                    "X-Title": settings.app_name,
                },
                json={
                    "model": settings.openrouter_model,
                    "messages": [{"role": "user", "content": prompt}],
                    "temperature": 0.1,
                    "response_format": {"type": "json_object"},
                },
            )
            response.raise_for_status()

        payload = response.json()
        content = payload["choices"][0]["message"]["content"]
        data = _parse_json_object(content)
        score = _clamp_score(float(data.get("score", deterministic_score)))
        reason = re.sub(r"\s+", " ", str(data.get("reason", ""))).strip()
        return LLMScore(score=score, reason=reason or "LLM score returned without reason.")
    except Exception as exc:
        return LLMScore(score=deterministic_score, reason=f"LLM scoring unavailable: {exc}")


async def generate_explanation(
    jd_text: str,
    resume_text: str,
    matched_skills: list[str],
    missing_skills: list[str],
) -> LLMExplanation:
    settings = get_settings()
    if not settings.openrouter_api_key:
        return LLMExplanation(_fallback_summary(matched_skills, missing_skills))

    prompt = f"""You are a recruiter.

Job Description:
{jd_text[: settings.max_jd_chars_for_llm]}

Resume:
{resume_text[: settings.max_resume_chars_for_llm]}

Give:

1. Short summary (2-3 lines)
2. Key strengths
3. Missing skills
4. Final recommendation (YES/NO)

Keep it concise."""

    try:
        async with httpx.AsyncClient(timeout=settings.openrouter_timeout_seconds) as client:
            response = await client.post(
                settings.openrouter_url,
                headers={
                    "Authorization": f"Bearer {settings.openrouter_api_key}",
                    "Content-Type": "application/json",
                    "HTTP-Referer": "http://localhost",
                    "X-Title": settings.app_name,
                },
                json={
                    "model": settings.openrouter_model,
                    "messages": [{"role": "user", "content": prompt}],
                    "temperature": 0.2,
                },
            )
            response.raise_for_status()

        payload = response.json()
        content = payload["choices"][0]["message"]["content"].strip()
        return LLMExplanation(summary=content)
    except Exception:
        return LLMExplanation(_fallback_summary(matched_skills, missing_skills))
