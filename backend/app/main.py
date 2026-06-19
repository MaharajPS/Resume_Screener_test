import re
from typing import List, Optional

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings
from app.pipeline.analyze_pipeline import analyze_resumes
from app.services.jd_service import JD_PROFILE_KEYS, normalize_manual_jd_profile

settings = get_settings()

app = FastAPI(title=settings.app_name)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


def _split_profile_field(value: Optional[str]) -> List[str]:
    if not value:
        return []
    return [
        item.strip().lower()
        for item in re.split(r"[\n,;|]+", value)
        if item.strip()
    ]


def _build_jd_profile_override(
    must_have_skills: Optional[str],
    preferred_skills: Optional[str],
    roles_responsibilities: Optional[str],
    experience: Optional[str],
    qualifications: Optional[str],
) -> dict[str, List[str]] | None:
    profile = {
        "must_have_skills": _split_profile_field(must_have_skills),
        "preferred_skills": _split_profile_field(preferred_skills),
        "roles_responsibilities": _split_profile_field(roles_responsibilities),
        "experience": _split_profile_field(experience),
        "qualifications": _split_profile_field(qualifications),
    }
    if not any(profile[key] for key in JD_PROFILE_KEYS):
        return None
    return normalize_manual_jd_profile(profile)


async def _analyze(
    job_description: str,
    resumes: List[UploadFile],
    jd_profile_override: dict[str, List[str]] | None = None,
) -> dict:
    if not job_description.strip() and not jd_profile_override:
        raise HTTPException(
            status_code=400,
            detail="Provide a job_description or structured JD fields",
        )
    if not resumes:
        raise HTTPException(status_code=400, detail="at least one resume is required")

    allowed_content_types = {
        "application/pdf",
        "application/octet-stream",
        "application/x-pdf",
    }
    invalid = []
    for file in resumes:
        filename = file.filename or ""
        content_type = file.content_type or ""
        if not filename.lower().endswith(".pdf") and content_type not in allowed_content_types:
            invalid.append(filename or "unnamed file")

    if invalid:
        raise HTTPException(
            status_code=400,
            detail=f"Only PDF resumes are supported: {', '.join(invalid)}",
        )

    results = await analyze_resumes(
        job_description,
        resumes,
        jd_profile_override=jd_profile_override,
    )
    payload = []
    for result in results:
        item = result.model_dump()
        item["final_score"] = item["score"]
        payload.append(item)
    return {"results": payload}


@app.post("/analyze")
async def analyze(
    job_description: str = Form(""),
    resumes: List[UploadFile] = File(...),
    must_have_skills: Optional[str] = Form(None),
    preferred_skills: Optional[str] = Form(None),
    roles_responsibilities: Optional[str] = Form(None),
    experience: Optional[str] = Form(None),
    qualifications: Optional[str] = Form(None),
) -> dict:
    jd_profile_override = _build_jd_profile_override(
        must_have_skills,
        preferred_skills,
        roles_responsibilities,
        experience,
        qualifications,
    )
    return await _analyze(job_description, resumes, jd_profile_override)


@app.post("/api/analyze")
async def analyze_legacy(
    job_description: str = Form(""),
    resumes: List[UploadFile] = File(...),
    must_have_skills: Optional[str] = Form(None),
    preferred_skills: Optional[str] = Form(None),
    roles_responsibilities: Optional[str] = Form(None),
    experience: Optional[str] = Form(None),
    qualifications: Optional[str] = Form(None),
) -> dict:
    jd_profile_override = _build_jd_profile_override(
        must_have_skills,
        preferred_skills,
        roles_responsibilities,
        experience,
        qualifications,
    )
    return await _analyze(job_description, resumes, jd_profile_override)
