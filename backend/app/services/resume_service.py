import asyncio
import hashlib
import json
import uuid
from typing import Dict, List

from fastapi import UploadFile
from rapidfuzz import fuzz

from app.core.config import get_settings
from app.schemas import ResumeDocument
from app.services.parser_service import parse_resume_file
from app.services.jd_service import tokenize


def match_skills(text: str, jd_skills: List[str]) -> List[str]:
    settings = get_settings()
    normalized = (text or "").lower()
    resume_tokens = set(tokenize(normalized))
    matched = set()

    for skill in jd_skills:
        normalized_skill = skill.lower().strip()
        skill_tokens = tokenize(normalized_skill)
        if not skill_tokens:
            continue

        if len(skill_tokens) == 1:
            token = skill_tokens[0]
            if token in resume_tokens:
                matched.add(skill)
                continue
            if len(token) >= 5 and fuzz.partial_ratio(token, normalized) >= settings.skill_match_threshold:
                matched.add(skill)
            continue

        if normalized_skill in normalized:
            matched.add(skill)
            continue

        score = max(
            fuzz.token_set_ratio(normalized_skill, normalized),
            fuzz.partial_ratio(normalized_skill, normalized),
        )
        if score >= settings.skill_match_threshold:
            matched.add(skill)

    return sorted(matched)


def _content_hash(text: str) -> str:
    return hashlib.sha256((text or "").encode("utf-8")).hexdigest()


async def process_single_resume(
    upload_file: UploadFile,
    jd_skills: List[str],
    seen_hashes: Dict[str, str],
    seen_lock: asyncio.Lock,
) -> ResumeDocument:
    settings = get_settings()
    resume_id = str(uuid.uuid4())
    text, warning = await parse_resume_file(upload_file)
    print(
        json.dumps(
            {
                "filename": upload_file.filename or "resume.pdf",
                "extracted_text": text,
            },
            ensure_ascii=False,
            indent=2,
        ),
        flush=True,
    )
    matched = match_skills(text, jd_skills)
    missing = sorted(set(jd_skills) - set(matched))
    digest = _content_hash(text)

    async with seen_lock:
        duplicate_of = seen_hashes.get(digest)
        if duplicate_of is None:
            seen_hashes[digest] = resume_id

    weighted_content = " ".join(
        [
            text,
            " ".join(matched * settings.skill_boost_multiplier),
        ]
    ).strip()

    return ResumeDocument(
        id=resume_id,
        name=upload_file.filename or "resume.pdf",
        content_hash=digest,
        text=text,
        matched_skills=matched,
        missing_skills=missing,
        weighted_content=weighted_content,
        parse_warning=warning,
        duplicate_of=duplicate_of,
    )


async def process_resumes(
    files: List[UploadFile],
    jd_skills: List[str],
) -> List[ResumeDocument]:
    seen_hashes: Dict[str, str] = {}
    seen_lock = asyncio.Lock()
    return list(
        await asyncio.gather(
            *[
                process_single_resume(file, jd_skills, seen_hashes, seen_lock)
                for file in files
            ]
        )
    )
