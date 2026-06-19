import asyncio
from typing import List

from fastapi import UploadFile

from app.schemas import RankedCandidate
from app.services.jd_service import extract_jd_profile_dynamic, flatten_jd_profile
from app.core.config import get_settings
from app.services.llm_service import generate_explanation, generate_llm_score
from app.services.ranking_service import rank_resumes
from app.services.resume_service import process_resumes


def _profile_to_text(job_description: str, jd_profile: dict[str, List[str]]) -> str:
    sections = []
    labels = {
        "must_have_skills": "Must-have skills",
        "preferred_skills": "Preferred skills",
        "roles_responsibilities": "Roles and responsibilities",
        "experience": "Experience",
        "qualifications": "Qualifications",
    }
    for key, label in labels.items():
        values = jd_profile.get(key, [])
        if values:
            sections.append(f"{label}: {', '.join(values)}")
    if job_description.strip():
        sections.append(f"Additional JD context: {job_description.strip()}")
    return "\n".join(sections)


async def analyze_resumes(
    job_description: str,
    files: List[UploadFile],
    jd_profile_override: dict[str, List[str]] | None = None,
) -> List[RankedCandidate]:
    jd_profile = jd_profile_override or await extract_jd_profile_dynamic(job_description)
    jd_skills = flatten_jd_profile(jd_profile)
    jd_context = _profile_to_text(job_description, jd_profile)
    resumes = await process_resumes(files, jd_skills)
    ranked = await rank_resumes(resumes, jd_context, jd_skills, jd_profile)

    explanations, llm_scores = await asyncio.gather(
        asyncio.gather(
            *[
                generate_explanation(
                    jd_text=jd_context,
                    resume_text=resume.text,
                    matched_skills=resume.matched_skills,
                    missing_skills=resume.missing_skills,
                )
                for resume in ranked
            ],
            return_exceptions=True,
        ),
        asyncio.gather(
            *[
                generate_llm_score(
                    jd_text=jd_context,
                    resume_text=resume.text,
                    matched_skills=resume.matched_skills,
                    missing_skills=resume.missing_skills,
                    deterministic_score=resume.score,
                )
                for resume in ranked
            ],
            return_exceptions=True,
        ),
    )

    results: List[RankedCandidate] = []
    settings = get_settings()
    llm_weight = max(0.0, min(0.5, settings.llm_score_weight))

    for resume, explanation, llm_score_result in zip(ranked, explanations, llm_scores):
        summary = (
            str(explanation)
            if isinstance(explanation, Exception)
            else explanation.summary
        )
        if isinstance(explanation, Exception):
            summary = "LLM explanation unavailable; deterministic ranking still completed."

        llm_score = resume.score
        if not isinstance(llm_score_result, Exception):
            llm_score = llm_score_result.score

        final_score = round(((1 - llm_weight) * resume.score) + (llm_weight * llm_score), 2)
        if final_score >= settings.shortlist_threshold:
            final_decision = "SHORTLIST"
        elif final_score >= settings.review_threshold:
            final_decision = "REVIEW"
        else:
            final_decision = resume.decision

        results.append(
            RankedCandidate(
                id=resume.id,
                name=resume.name,
                score=final_score,
                bm25_score=resume.bm25_score,
                faiss_score=resume.faiss_score,
                keyword_score=resume.keyword_score,
                llm_score=round(llm_score, 2),
                decision=final_decision,
                matched_skills=resume.matched_skills,
                missing_skills=resume.missing_skills,
                llm_summary=summary,
                strengths=resume.strengths,
                weaknesses=resume.weaknesses,
                ranking_explanation=resume.ranking_explanation,
                duplicate_of=resume.duplicate_of,
                parse_warning=resume.parse_warning,
            )
        )

    return results
