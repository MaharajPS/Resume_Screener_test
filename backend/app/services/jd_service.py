import json
import re
from collections import Counter
from typing import Iterable, List

import httpx

from app.core.config import get_settings


JD_PROFILE_KEYS = [
    "must_have_skills",
    "preferred_skills",
    "roles_responsibilities",
    "experience",
    "qualifications",
]

JD_PROFILE_WEIGHTS = {
    "must_have_skills": 2.5,
    "roles_responsibilities": 1.6,
    "preferred_skills": 1.0,
    "experience": 1.2,
    "qualifications": 0.7,
}


STOP_WORDS = {
    "a", "about", "above", "across", "after", "all", "also", "an", "and",
    "any", "are", "as", "at", "be", "because", "been", "by", "can", "for",
    "from", "has", "have", "having", "he", "her", "his", "if", "in", "into",
    "is", "it", "its", "more", "must", "of", "on", "or", "our", "she",
    "should", "that", "the", "their", "this", "to", "we", "with", "you",
    "your", "will", "within",
}

GENERIC_JOB_WORDS = {
    "ability", "able", "applicant", "application", "applications", "apply",
    "backend", "background", "candidate",
    "candidates", "company", "department", "design", "duties", "employer",
    "excellent", "experience", "experienced", "familiarity", "full-time",
    "executive", "highly", "hiring", "hr", "job", "knowledge", "looking", "monthly",
    "need", "needed",
    "preferred", "proven", "required", "requirement", "requirements",
    "recruiter", "responsibilities", "responsibility", "responsible", "role",
    "skills", "strong", "team", "understanding", "updates", "using", "work",
    "working", "years", "between", "bridge", "build", "field", "gap",
    "graphical", "implementation", "interfaces", "key", "maintain",
    "proficiency", "proficient", "programming", "qualification", "qualifications",
    "relevant", "script", "soft", "software", "technical", "technologies",
    "user", "collaborate", "collaboration", "developer", "developers",
    "engineer", "framework", "frameworks", "like", "data", "developing",
    "development", "systems", "web", "writing", "clean", "efficient",
    "reusable", "robust", "stakeholders", "define", "new", "features",
    "connecting", "protection", "measures", "optimal", "functionality",
    "expertise", "familiarity", "manage", "integrate", "integrating",
    "integration", "they", "implementing", "scalable", "code", "automate",
    "tasks", "user-facing", "elements",
    "tool", "tools", "bsc", "computer", "science", "engineering", "education",
    "components", "component", "deploy", "designers", "designer", "dev",
    "ops", "version", "include", "programs", "ensure", "control", "front-end",
    "techniques", "mapping", "databases",
    "equivalent",
}

SECTION_HEADERS = {
    "requirements", "required skills", "preferred skills", "qualifications",
    "responsibilities", "key responsibilities", "what you will do", "must have",
    "nice to have", "who you are", "skills", "experience", "job description",
}

DOMAIN_HINTS = {
    # Technical
    "python", "java", "javascript", "typescript", "sql", "nosql", "excel", "power bi",
    "tableau", "aws", "azure", "react", "node", "fastapi", "django", "flask",
    "html", "html5", "css", "css3", "orm", "rest", "git", "docker", "kubernetes",
    "cloud platforms", "database systems", "data storage", "data storage solutions",
    "object-relational mapping", "server-side logic", "third-party services",
    "testing", "debugging", "automation", "python scripts", "security",
    "machine learning", "computer vision",
    "data analysis", "api design", "apis", "unit testing", "project management",
    "agile", "scrum", "full stack", "full stack developer", "frontend development",
    "backend development", "ci/cd tools", "server-side logic", "mongodb",
    "analytical skills",
    # Sales / marketing / support
    "sales", "sales targets", "lead generation", "cold calling", "negotiation", "crm",
    "salesforce", "customer service", "customer support", "account management",
    "digital marketing", "seo", "content marketing", "market research",
    # HR / admin / finance / operations
    "recruitment", "talent acquisition", "candidate screening", "onboarding",
    "interview coordination", "employee engagement", "payroll", "compliance",
    "vendor management", "inventory management", "procurement", "bookkeeping",
    "accounts payable", "accounts receivable", "financial reporting",
    # Education / healthcare / general professional
    "lesson planning", "classroom management", "patient care", "counseling",
    "communication", "leadership", "problem solving", "stakeholder management",
}

TOKEN_RE = re.compile(r"[a-zA-Z][a-zA-Z0-9+#/-]*")
SPLIT_RE = re.compile(r"[\n\r,;|•●▪]+")


def _normalize_source_text(text: str) -> str:
    normalized = text or ""
    protected_terms = {
        "JavaScript": "javascript",
        "TypeScript": "typescript",
        "FastAPI": "fastapi",
        "MongoDB": "mongodb",
        "NodeJS": "nodejs",
        "Node.js": "nodejs",
        "B.Tech": "btech",
        "B.E": "be",
        "B.E": "be" or "b.e",
        "BE.": "be" or "b.e",
        "BE ": "be " or "b.e ",
    }
    for source, target in protected_terms.items():
        normalized = normalized.replace(source, target)
    normalized = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", normalized)
    normalized = re.sub(r"(?<=[a-zA-Z])\.(?=[a-zA-Z])", ". ", normalized)
    normalized = re.sub(r"\s+", " ", normalized)
    return normalized


def tokenize(text: str) -> List[str]:
    return [
        token.strip("._-/").lower()
        for token in TOKEN_RE.findall(_normalize_source_text(text))
        if token.strip("._-/")
    ]


def _clean_phrase(phrase: str) -> str:
    source_phrase = str(phrase or "").lower()
    tokens = [
        token
        for token in tokenize(phrase)
        if token not in STOP_WORDS and token not in GENERIC_JOB_WORDS
    ]
    cleaned = " ".join(tokens).strip()
    if "computer vision" in source_phrase:
        cleaned = "computer vision"

    replacements = {
        "java script": "javascript",
        "type script": "typescript",
        "mongo db": "mongodb",
        "node js": "node",
        "vue js": "vue.js",
        "rest apis": "apis",
        "rest api": "apis",
        "cicd": "ci/cd",
        "html 5": "html5",
        "css 3": "css3",
        "sql no sql": "sql nosql",
        "no sql": "nosql",
        "object relational mapping": "object-relational mapping",
    }
    for source, target in replacements.items():
        cleaned = re.sub(rf"\b{re.escape(source)}\b", target, cleaned)
    return cleaned


def _candidate_phrases(tokens: List[str], size: int) -> Iterable[str]:
    for index in range(0, max(0, len(tokens) - size + 1)):
        phrase_tokens = tokens[index : index + size]
        if any(token in STOP_WORDS for token in (phrase_tokens[0], phrase_tokens[-1])):
            continue
        if all(token in STOP_WORDS or token in GENERIC_JOB_WORDS for token in phrase_tokens):
            continue
        yield " ".join(phrase_tokens)


def _split_requirement_lines(jd_text: str) -> List[str]:
    lines: List[str] = []
    normalized = re.sub(r"(?<=[a-zA-Z])\.(?=\s|[A-Z])", "\n", _normalize_source_text(jd_text))
    for raw_line in SPLIT_RE.split(normalized):
        line = re.sub(r"^\s*[-*()\d.]+", "", raw_line).strip()
        if len(line) >= 3:
            lines.append(line)
    return lines


def _line_has_requirement_signal(line: str) -> bool:
    normalized = line.lower()
    return any(
        marker in normalized
        for marker in (
            "require", "must", "need", "preferred", "qualification", "skill",
            "responsible", "manage", "handle", "develop", "coordinate",
            "support", "lead", "knowledge", "experience",
        )
    )


def _score_phrase(
    phrase: str,
    phrase_counts: Counter[str],
    token_counts: Counter[str],
    requirement_lines: List[str],
) -> float:
    tokens = phrase.split()
    score = float(phrase_counts[phrase] * 4)

    score += sum(token_counts[token] for token in tokens)
    score += 5 if phrase in DOMAIN_HINTS else 0
    score += 2 if len(tokens) > 1 else 0

    for line in requirement_lines:
        normalized_line = line.lower()
        if phrase in normalized_line and _line_has_requirement_signal(line):
            score += 3
            break

    if len(phrase) < 3:
        score -= 10
    if len(tokens) == 1 and tokens[0] in GENERIC_JOB_WORDS:
        score -= 10
    if len(tokens) > 4:
        score -= len(tokens)

    return score


def extract_jd_skills(jd_text: str, max_skills: int = 30) -> List[str]:
    """
    Dynamically extract role requirements from any JD.

    This intentionally does not call an LLM: recruiters can paste technical or
    non-technical JDs, and scoring remains explainable and repeatable.
    """
    tokens = [
        token
        for token in tokenize(jd_text)
        if token not in STOP_WORDS and token not in GENERIC_JOB_WORDS
    ]
    if not tokens:
        return []

    requirement_lines = _split_requirement_lines(jd_text)
    token_counts = Counter(tokens)
    phrase_counts: Counter[str] = Counter()

    for line in requirement_lines:
        cleaned = _clean_phrase(line)
        cleaned_tokens = cleaned.split()
        if not cleaned_tokens:
            continue

        # Preserve explicit short bullet requirements such as "Payroll" or "Excel".
        if len(cleaned_tokens) <= 3 or cleaned in DOMAIN_HINTS:
            phrase_counts[cleaned] += 2 if _line_has_requirement_signal(line) else 1

        for size in (3, 2):
            for phrase in _candidate_phrases(cleaned_tokens, size):
                phrase_counts[phrase] += 1

    normalized_jd = " ".join(tokenize(jd_text))
    for hint in DOMAIN_HINTS:
        if re.search(rf"\b{re.escape(hint)}\b", normalized_jd):
            phrase_counts[hint] += 6

    for token, count in token_counts.items():
        if len(token) >= 3:
            phrase_counts[token] += count

    scored = [
        (phrase, _score_phrase(phrase, phrase_counts, token_counts, requirement_lines))
        for phrase in phrase_counts
    ]
    scored = [
        item
        for item in scored
        if item[1] > 0
        and (
            item[0] in DOMAIN_HINTS
            or not any(part in GENERIC_JOB_WORDS for part in item[0].split())
        )
    ]
    scored.sort(key=lambda item: (-item[1], item[0]))

    selected: List[str] = []
    for phrase, _ in scored:
        phrase_tokens = set(phrase.split())
        # Prefer stronger multi-word requirements, and avoid returning both
        # "customer service" and "service" unless there is enough room.
        if any(phrase != existing and phrase in existing for existing in selected):
            continue
        if phrase not in DOMAIN_HINTS and any(
            existing != phrase and existing in phrase for existing in selected
        ):
            continue
        if phrase not in DOMAIN_HINTS and len(phrase_tokens) > 1:
            selected_token_pool = set()
            for existing in selected:
                selected_token_pool.update(existing.split())
            if phrase_tokens.issubset(selected_token_pool):
                continue
        selected.append(phrase)
        if len(selected) >= max_skills:
            break

    return selected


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


def _normalize_llm_skills(raw_items: list, max_skills: int) -> List[str]:
    normalized: List[str] = []
    seen = set()

    for item in raw_items:
        if isinstance(item, dict):
            value = item.get("skill") or item.get("name") or item.get("requirement")
        else:
            value = item

        phrase = _clean_phrase(str(value or ""))
        if not phrase or phrase in seen:
            continue
        phrase_tokens = phrase.split()
        if phrase in {"sql nosql"}:
            expanded = ["sql", "nosql"]
        else:
            expanded = [phrase]

        for expanded_phrase in expanded:
            expanded_tokens = expanded_phrase.split()
            if len(expanded_tokens) > 4:
                continue
            if all(token in GENERIC_JOB_WORDS for token in expanded_tokens):
                continue
            if (
                any(token in GENERIC_JOB_WORDS for token in expanded_tokens)
                and expanded_phrase not in DOMAIN_HINTS
            ):
                continue
            if expanded_phrase in seen:
                continue
            seen.add(expanded_phrase)
            normalized.append(expanded_phrase)
            if len(normalized) >= max_skills:
                break
        if len(normalized) >= max_skills:
            continue

    return normalized


def _empty_jd_profile() -> dict[str, List[str]]:
    return {key: [] for key in JD_PROFILE_KEYS}


def _dedupe_extend(target: List[str], values: List[str], limit: int) -> None:
    seen = set(target)
    for value in values:
        if value in seen:
            continue
        seen.add(value)
        target.append(value)
        if len(target) >= limit:
            break


def _normalize_profile(raw_profile: dict, max_items_per_category: int = 18) -> dict[str, List[str]]:
    profile = _empty_jd_profile()
    for key in JD_PROFILE_KEYS:
        raw_items = raw_profile.get(key, [])
        if not isinstance(raw_items, list):
            raw_items = []
        profile[key] = _normalize_llm_skills(raw_items, max_items_per_category)
    return profile


def _fallback_jd_profile(jd_text: str, max_skills: int = 30) -> dict[str, List[str]]:
    skills = extract_jd_skills(jd_text, max_skills=max_skills)
    profile = _empty_jd_profile()
    profile["must_have_skills"] = skills[:12]
    profile["preferred_skills"] = skills[12:20]
    profile["roles_responsibilities"] = skills[20:max_skills]
    return profile


def flatten_jd_profile(profile: dict[str, List[str]], max_total: int = 40) -> List[str]:
    flattened: List[str] = []
    for key in JD_PROFILE_KEYS:
        _dedupe_extend(flattened, profile.get(key, []), max_total)
        if len(flattened) >= max_total:
            break
    return flattened


def normalize_manual_jd_profile(profile: dict[str, List[str]]) -> dict[str, List[str]]:
    normalized = _empty_jd_profile()
    for key in JD_PROFILE_KEYS:
        values = []
        for raw_value in profile.get(key, []):
            value = str(raw_value or "").strip().lower()
            if not value:
                continue

            value = value.replace("b.e", "be").replace("b.tech", "btech")
            value = value.replace("bachelor of engineering", "be")
            value = value.replace("bachelor of technology", "btech")

            if key == "experience" and "internship" in value:
                values.append("internship")
                continue
            if key == "qualifications":
                if "be" in value:
                    values.append("be")
                if "btech" in value or "tech" in value:
                    values.append("btech")
                if "any field" in value or "any degree" in value:
                    values.append("degree")
                continue

            cleaned = _clean_phrase(value) or value
            values.append(cleaned)

        _dedupe_extend(normalized[key], values, 30)
    return normalized


def requirement_weight_map(profile: dict[str, List[str]]) -> dict[str, float]:
    weights: dict[str, float] = {}
    for key in JD_PROFILE_KEYS:
        category_weight = JD_PROFILE_WEIGHTS[key]
        for index, requirement in enumerate(profile.get(key, [])):
            rank_weight = max(0.65, 1.0 - (index * 0.03))
            weights[requirement] = max(weights.get(requirement, 0.0), category_weight * rank_weight)
    return weights


async def extract_jd_profile_dynamic(jd_text: str) -> dict[str, List[str]]:
    fallback = _fallback_jd_profile(jd_text)
    settings = get_settings()

    if not settings.use_openrouter_jd_extraction or not settings.openrouter_api_key:
        return fallback

    prompt = f"""You extract a structured job description profile for resume screening.

Return ONLY valid JSON in this exact schema:
{{
  "must_have_skills": ["short concrete requirement"],
  "preferred_skills": ["short concrete requirement"],
  "roles_responsibilities": ["short action/role requirement"],
  "experience": ["short experience requirement"],
  "qualifications": ["short education/certification requirement"]
}}

Rules:
- Put mandatory technologies, hard skills, tools, and core competencies in must_have_skills.
- Put nice-to-have tools, bonus skills, and optional competencies in preferred_skills.
- Put actual job duties in roles_responsibilities.
- Put years/domain/prior role expectations in experience.
- Put degrees/certifications/education in qualifications.
- Each item must be lowercase and concise, preferably 1 to 4 words.
- Do not include generic category words by themselves: tools, frameworks, technologies, developers, collaboration.
- Do not invent requirements not present in the JD.
- For slash terms, split useful items. Example: "django/flask" -> "django", "flask"; "sql/nosql" -> "sql", "nosql".

Job Description:
{jd_text[: settings.max_jd_chars_for_llm]}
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
        text = payload["choices"][0]["message"]["content"]
        profile = _normalize_profile(_parse_json_object(text))
        if not flatten_jd_profile(profile):
            print("OpenRouter JD profile extraction returned no requirements; using fallback.", flush=True)
            return fallback

        print("OpenRouter owl-alpha structured JD profile extraction used successfully.", flush=True)
        return profile
    except Exception as exc:
        print(f"OpenRouter JD profile extraction failed; using fallback. Reason: {exc}", flush=True)
        return fallback


async def extract_jd_skills_dynamic(jd_text: str, max_skills: int = 30) -> List[str]:
    """
    Use OpenRouter owl-alpha for JD requirement extraction when configured.

    The LLM only extracts recruiter requirements. It does not score resumes or
    decide shortlisted candidates. Ranking remains deterministic downstream.
    """
    return flatten_jd_profile(await extract_jd_profile_dynamic(jd_text), max_total=max_skills)
