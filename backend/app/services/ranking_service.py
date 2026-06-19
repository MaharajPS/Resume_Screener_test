import asyncio
import math
import re
from dataclasses import dataclass
from typing import List

import faiss
import numpy as np
from rank_bm25 import BM25Okapi

from app.core.config import get_settings
from app.schemas import ResumeDocument
from app.services.embedding_service import encode_texts
from app.services.jd_service import JD_PROFILE_KEYS, requirement_weight_map, tokenize


@dataclass
class ScoredResume:
    id: str
    name: str
    text: str
    score: float
    bm25_score: float
    faiss_score: float
    keyword_score: float
    decision: str
    matched_skills: List[str]
    missing_skills: List[str]
    strengths: List[str]
    weaknesses: List[str]
    ranking_explanation: str
    duplicate_of: str | None = None
    parse_warning: str | None = None
    must_have_match_ratio: float = 0.0


def _clamp_score(score: float) -> float:
    return max(0.0, min(100.0, score))


def _keyword_score(
    matched: List[str],
    jd_skills: List[str],
    jd_profile: dict[str, List[str]] | None = None,
) -> float:
    if not jd_skills:
        return 0.0
    matched_set = set(matched)
    profile_weights = requirement_weight_map(jd_profile or {})

    total_weight = 0.0
    matched_weight = 0.0
    for index, skill in enumerate(jd_skills):
        weight = profile_weights.get(skill)
        if weight is None:
            if index < 8:
                weight = 2.0
            elif index < 16:
                weight = 1.35
            else:
                weight = 0.8
        total_weight += weight
        if skill in matched_set:
            matched_weight += weight

    if total_weight == 0:
        return 0.0
    return (matched_weight / total_weight) * 100


def _coverage_score(
    matched: List[str],
    jd_skills: List[str],
    jd_profile: dict[str, List[str]] | None = None,
) -> float:
    if not jd_profile:
        return _keyword_score(matched, jd_skills, jd_profile)

    matched_set = set(matched)
    category_importance = {
        "must_have_skills": 50.0,
        "roles_responsibilities": 18.0,
        "experience": 12.0,
        "preferred_skills": 12.0,
        "qualifications": 8.0,
    }

    score = 0.0
    available_weight = 0.0
    for category, weight in category_importance.items():
        requirements = jd_profile.get(category, [])
        if not requirements:
            continue
        available_weight += weight
        matched_count = len([item for item in requirements if item in matched_set])
        score += weight * (matched_count / len(requirements))

    if available_weight == 0:
        return _keyword_score(matched, jd_skills, jd_profile)
    return _clamp_score((score / available_weight) * 100)


def _priority_match_ratio(
    matched: List[str],
    jd_skills: List[str],
    jd_profile: dict[str, List[str]] | None = None,
) -> float:
    priority_skills = (jd_profile or {}).get("must_have_skills") or jd_skills[:8]
    if not priority_skills:
        return 0.0
    matched_set = set(matched)
    return len([skill for skill in priority_skills if skill in matched_set]) / len(priority_skills)


def _semantic_requirement_gate(
    matched: List[str],
    jd_skills: List[str],
    jd_profile: dict[str, List[str]] | None = None,
) -> float:
    # Semantic similarity is useful, but should not overpower hard requirement
    # matches. It is gated by the highest-priority JD requirements so a generic
    # backend resume cannot outrank a resume that actually has Python/SQL/etc.
    return 0.12 + (0.88 * _priority_match_ratio(matched, jd_skills, jd_profile))


def _must_have_match_ratio(
    matched: List[str],
    jd_profile: dict[str, List[str]] | None = None,
) -> float:
    must_have = (jd_profile or {}).get("must_have_skills", [])
    if not must_have:
        return 0.0
    matched_set = set(matched)
    return len([skill for skill in must_have if skill in matched_set]) / len(must_have)


def _decision(score: float, must_have_match_ratio: float = 0.0) -> str:
    settings = get_settings()
    if must_have_match_ratio >= 1.0 and score >= 75:
        return "SHORTLIST"
    if must_have_match_ratio >= 0.5 and score >= 45:
        return "REVIEW"
    if score >= settings.shortlist_threshold:
        return "SHORTLIST"
    if score >= settings.review_threshold:
        return "REVIEW"
    return "REJECT"


def _build_strengths(resume: ResumeDocument) -> List[str]:
    if resume.matched_skills:
        return [f"Matches required skill: {skill}" for skill in resume.matched_skills[:8]]
    return ["No high-confidence skill matches were found in the parsed resume text."]


def _build_weaknesses(resume: ResumeDocument) -> List[str]:
    if resume.matched_skills:
        return ["Review the AI summary and interview notes for role-specific gaps."]
    return ["Low overlap with extracted JD requirements."]


def _requirements_profile(
    jd_text: str,
    jd_skills: List[str],
    jd_profile: dict[str, List[str]] | None = None,
) -> str:
    if jd_profile:
        labels = {
            "must_have_skills": "Must-have requirements",
            "roles_responsibilities": "Core responsibilities",
            "preferred_skills": "Preferred requirements",
            "experience": "Experience requirements",
            "qualifications": "Qualifications",
        }
        weighted_sections = []
        for key in JD_PROFILE_KEYS:
            values = jd_profile.get(key, [])
            if values:
                weighted_sections.append(f"{labels[key]}: " + ". ".join(values))
        if weighted_sections:
            return "\n".join(weighted_sections)
    if jd_skills:
        return "Required candidate profile: " + ". ".join(jd_skills)
    return jd_text


def _unique_query_tokens(requirements_text: str) -> List[str]:
    ignored = {
        "and", "are", "for", "from", "have", "the", "this", "that", "with",
        "you", "your", "will", "job", "role", "candidate", "experience",
        "required", "requirements", "responsibilities", "profile",
    }
    seen = set()
    tokens = []
    for token in tokenize(requirements_text):
        if len(token) < 3 or token in ignored or token in seen:
            continue
        seen.add(token)
        tokens.append(token)
    return tokens


def _bm25_scores(
    resumes: List[ResumeDocument],
    jd_text: str,
    jd_skills: List[str],
    jd_profile: dict[str, List[str]] | None = None,
) -> List[float]:
    corpus = [tokenize(resume.weighted_content) for resume in resumes]
    if not corpus:
        return []
    bm25 = BM25Okapi(corpus)
    query_tokens = _unique_query_tokens(_requirements_profile(jd_text, jd_skills, jd_profile))
    if not query_tokens:
        return [0.0 for _ in resumes]

    raw_scores = [float(score) for score in bm25.get_scores(query_tokens)]
    idf_weights = {
        token: max(float(bm25.idf.get(token, 0.0)), 0.1)
        for token in query_tokens
    }
    total_weight = sum(idf_weights.values()) or 1.0

    calibrated_scores: List[float] = []
    saturation_base = max(3.0, len(query_tokens) * 0.9)
    for raw_score, doc_tokens in zip(raw_scores, corpus):
        doc_token_set = set(doc_tokens)
        coverage = (
            sum(weight for token, weight in idf_weights.items() if token in doc_token_set)
            / total_weight
        ) * 100
        saturation = (raw_score / (raw_score + saturation_base)) * 100 if raw_score > 0 else 0
        calibrated_scores.append(_clamp_score((0.75 * coverage) + (0.25 * saturation)))

    return calibrated_scores


def _semantic_score_from_cosine(cosine: float) -> float:
    # Sentence-transformer cosine values are usually not spread across the full
    # -1..1 range. A smooth sigmoid gives practical scores without forcing
    # current-batch winners to 100 and losers to 0.
    return _clamp_score(100 / (1 + math.exp(-10 * (cosine - 0.50))))


def _faiss_scores(
    resume_embeddings: np.ndarray,
    jd_embedding: np.ndarray,
    total: int,
) -> List[float]:
    if total == 0:
        return []
    index = faiss.IndexFlatIP(resume_embeddings.shape[1])
    index.add(resume_embeddings)
    scores, indices = index.search(jd_embedding.reshape(1, -1), total)

    by_index = [0.0 for _ in range(total)]
    for raw_score, resume_index in zip(scores[0], indices[0]):
        if resume_index >= 0:
            cosine = float(raw_score)
            by_index[int(resume_index)] = _semantic_score_from_cosine(cosine)
    return by_index


async def rank_resumes(
    resumes: List[ResumeDocument],
    jd_text: str,
    jd_skills: List[str],
    jd_profile: dict[str, List[str]] | None = None,
) -> List[ScoredResume]:
    if not resumes:
        return []

    requirement_profile = _requirements_profile(jd_text, jd_skills, jd_profile)
    texts = [resume.weighted_content or resume.text or " " for resume in resumes]
    all_embeddings = await encode_texts([requirement_profile, *texts])
    jd_embedding = all_embeddings[0]
    resume_embeddings = all_embeddings[1:]

    bm25_raw_task = asyncio.to_thread(_bm25_scores, resumes, jd_text, jd_skills, jd_profile)
    faiss_raw_task = asyncio.to_thread(
        _faiss_scores,
        resume_embeddings,
        jd_embedding,
        len(resumes),
    )
    bm25_scores, semantic_scores = await asyncio.gather(bm25_raw_task, faiss_raw_task)
    if jd_profile:
        bm25_weight, semantic_weight, keyword_weight = 0.10, 0.10, 0.80
    else:
        bm25_weight, semantic_weight, keyword_weight = get_settings().normalized_weights

    ranked: List[ScoredResume] = []
    for index, resume in enumerate(resumes):
        keyword = _keyword_score(resume.matched_skills, jd_skills, jd_profile)
        coverage = _coverage_score(resume.matched_skills, jd_skills, jd_profile)
        must_have_ratio = _must_have_match_ratio(resume.matched_skills, jd_profile)
        semantic_effective = semantic_scores[index] * _semantic_requirement_gate(
            resume.matched_skills,
            jd_skills,
            jd_profile,
        )
        if jd_profile:
            support = (0.6 * bm25_scores[index]) + (0.4 * semantic_effective)
            final = round(_clamp_score((0.92 * coverage) + (0.08 * support)), 2)
        else:
            final = round(
                (bm25_weight * bm25_scores[index])
                + (semantic_weight * semantic_effective)
                + (keyword_weight * coverage),
                2,
            )
        explanation = (
            f"BM25 {bm25_scores[index]:.1f}, semantic {semantic_effective:.1f}, "
            f"criteria {coverage:.1f}; weighted final {final:.1f}."
        )

        ranked.append(
            ScoredResume(
                id=resume.id,
                name=resume.name,
                text=resume.text,
                score=final,
                bm25_score=round(bm25_scores[index], 2),
                faiss_score=round(semantic_effective, 2),
                keyword_score=round(coverage, 2),
                decision=_decision(final, must_have_ratio),
                matched_skills=resume.matched_skills,
                missing_skills=resume.missing_skills,
                strengths=_build_strengths(resume),
                weaknesses=_build_weaknesses(resume),
                ranking_explanation=re.sub(r"\s+", " ", explanation).strip(),
                duplicate_of=resume.duplicate_of,
                parse_warning=resume.parse_warning,
                must_have_match_ratio=must_have_ratio,
            )
        )

    return sorted(ranked, key=lambda item: item.score, reverse=True)
