# Backend Documentation

## Overview

The backend is an async FastAPI service that accepts a job description and multiple PDF resumes, extracts text, derives JD requirements, matches skills, ranks candidates, and returns recruiter-friendly results.

Backend root:

```text
backend/
  app/
    main.py
    schemas.py
    core/
      config.py
    pipeline/
      analyze_pipeline.py
    services/
      parser_service.py
      jd_service.py
      resume_service.py
      embedding_service.py
      ranking_service.py
      llm_service.py
      scoring_service.py
```

## Run Backend

```bash
cd backend
venv/Scripts/activate
uvicorn app.main:app --port 5000 --reload
```

Health check:

```text
GET http://localhost:5000/health
```

Expected response:

```json
{
  "status": "ok"
}
```

## Environment Variables

Configured in `backend/.env` and loaded by `app/core/config.py`.

```env
GEMINI_API_KEY=...
OPENROUTER_API_KEY=...
OCR_SPACE_API_KEY=...

USE_GEMINI_JD_EXTRACTION=true
GEMINI_MODEL=gemini-1.5-flash
OPENROUTER_MODEL=openrouter/owl-alpha

BM25_WEIGHT=0.4
SEMANTIC_WEIGHT=0.4
KEYWORD_WEIGHT=0.2
SHORTLIST_THRESHOLD=75
REVIEW_THRESHOLD=55
```

Do not commit `.env` to GitHub.

## API

### `POST /api/analyze`

Also available as:

```text
POST /analyze
```

Request type:

```text
multipart/form-data
```

Form fields:

```text
job_description: string
resumes: PDF[]
```

Example response:

```json
{
  "results": [
    {
      "id": "uuid",
      "name": "candidate.pdf",
      "score": 82.4,
      "final_score": 82.4,
      "bm25_score": 76.2,
      "faiss_score": 84.7,
      "keyword_score": 90.0,
      "decision": "SHORTLIST",
      "matched_skills": ["python", "react", "sql"],
      "missing_skills": ["ci/cd tools"],
      "llm_summary": "...",
      "strengths": ["Matches required skill: python"],
      "weaknesses": ["Review the AI summary and interview notes for role-specific gaps."],
      "ranking_explanation": "BM25 76.2, semantic 84.7, keyword 90.0; weighted final 82.4."
    }
  ]
}
```

## Main FastAPI App

File: `backend/app/main.py`

Purpose:

- Creates FastAPI app.
- Adds CORS.
- Validates uploaded files.
- Calls the analysis pipeline.
- Returns `score` and legacy-compatible `final_score`.

Key code:

```python
@app.post("/api/analyze")
async def analyze_legacy(
    job_description: str = Form(...),
    resumes: List[UploadFile] = File(...),
) -> dict:
    return await _analyze(job_description, resumes)
```

Explanation:

The frontend calls `/api/analyze`. The backend validates that the JD is present, at least one resume exists, and the uploaded files are PDFs.

## Configuration

File: `backend/app/core/config.py`

Purpose:

- Reads `.env`.
- Stores weights, model names, API keys, thresholds, and timeouts.
- Normalizes scoring weights.

Key code:

```python
@lru_cache
def get_settings() -> Settings:
    return Settings.from_env()
```

Explanation:

`get_settings()` caches the configuration so services can reuse it without repeatedly parsing the environment.

## Schemas

File: `backend/app/schemas.py`

Purpose:

- Defines internal resume objects.
- Defines response model fields.

Important fields:

```python
class RankedCandidate(BaseModel):
    id: str
    name: str
    score: float
    bm25_score: float
    faiss_score: float
    keyword_score: float
    decision: str
    matched_skills: List[str]
    missing_skills: List[str]
    llm_summary: str
```

Explanation:

The response includes both the final score and component scores so the recruiter can understand why a candidate ranked where they did.

## Analysis Pipeline

File: `backend/app/pipeline/analyze_pipeline.py`

Pipeline:

1. Extract JD skills with Gemini or fallback.
2. Parse resumes.
3. Match skills.
4. Rank candidates.
5. Generate LLM explanation.
6. Return structured result.

Key code:

```python
jd_skills = await extract_jd_skills_dynamic(job_description)
resumes = await process_resumes(files, jd_skills)
ranked = await rank_resumes(resumes, job_description, jd_skills)
```

Explanation:

This file coordinates the system but does not contain heavy business logic. Each service owns one responsibility.

## Resume Parsing

File: `backend/app/services/parser_service.py`

Purpose:

- Extract text from PDFs using `pdfplumber`.
- Use OCR.space fallback when extracted text is too short.
- Keep file handling async-friendly using `asyncio.to_thread`.

Key code:

```python
text = await extract_text_pdf(temp_path)

if len(text) < settings.ocr_text_threshold:
    ocr_text = await extract_text_ocr(temp_path)
```

Explanation:

PDF parsing is CPU/file-system work, so it runs inside a thread to avoid blocking the FastAPI event loop.

## JD Extraction

File: `backend/app/services/jd_service.py`

Purpose:

- Extract JD requirements dynamically.
- Gemini is used when configured.
- Rule-based extraction is used as fallback.

Important behavior:

- Works for technical and non-technical jobs.
- Cleans noisy phrases.
- Avoids generic words like `candidate`, `required`, `job`, `team`.
- Does not use Gemini to score resumes.

Key code:

```python
async def extract_jd_skills_dynamic(jd_text: str, max_skills: int = 30) -> List[str]:
    fallback = extract_jd_skills(jd_text, max_skills=max_skills)
    settings = get_settings()

    if not settings.use_gemini_jd_extraction or not settings.gemini_api_key:
        return fallback
```

Explanation:

If Gemini is unavailable or fails, the system still works using deterministic extraction.

## Resume Processing and Skill Matching

File: `backend/app/services/resume_service.py`

Purpose:

- Parse each resume.
- Print extracted text with filename in backend terminal for debugging.
- Match extracted JD skills to resume text.
- Detect duplicate resume content by hash.

Terminal debug output:

```json
{
  "filename": "resume.pdf",
  "extracted_text": "..."
}
```

Key code:

```python
score = max(
    fuzz.token_set_ratio(normalized_skill, normalized),
    fuzz.partial_ratio(normalized_skill, normalized),
)
```

Explanation:

Single-word skills are matched with token checks. Multi-word requirements use fuzzy matching to catch phrases like `lead generation`, `candidate screening`, and `server-side logic`.

## Embedding Service

File: `backend/app/services/embedding_service.py`

Purpose:

- Loads SentenceTransformer.
- Encodes JD and resumes.
- Normalizes embeddings for cosine similarity.
- Provides deterministic fallback hashing if model loading fails.

Key code:

```python
vectors = model.encode(
    list(texts),
    normalize_embeddings=True,
    convert_to_numpy=True,
    show_progress_bar=False,
)
```

Explanation:

Normalized embeddings allow FAISS inner product to behave like cosine similarity.

## Ranking Service

File: `backend/app/services/ranking_service.py`

Purpose:

- Compute BM25 score.
- Compute FAISS semantic score.
- Compute keyword match score.
- Combine scores into final ranking.

Final formula:

```text
final_score =
  BM25_WEIGHT * bm25_score
  + SEMANTIC_WEIGHT * faiss_score
  + KEYWORD_WEIGHT * keyword_score
```

Default weights:

```text
BM25_WEIGHT = 0.4
SEMANTIC_WEIGHT = 0.4
KEYWORD_WEIGHT = 0.2
```

Decision thresholds:

```text
score >= 75 -> SHORTLIST
score >= 55 -> REVIEW
score < 55  -> REJECT
```

Important correction:

The backend no longer uses batch min-max normalization for BM25/FAISS. That old approach forced `0` and `100` when only two resumes were uploaded. Current scoring uses calibrated scores so results are more practical.

Key code:

```python
final = round(
    (bm25_weight * bm25_scores[index])
    + (semantic_weight * semantic_scores[index])
    + (keyword_weight * keyword),
    2,
)
```

## LLM Explanation

File: `backend/app/services/llm_service.py`

Purpose:

- Calls OpenRouter model `openrouter/owl-alpha`.
- Produces recruiter-friendly explanation.
- Does not affect score.

Key rule:

```text
LLM explanation is not used for scoring.
```

## Production Notes

- Store secrets in `.env`.
- Keep `OPENROUTER_API_KEY`, `GEMINI_API_KEY`, and `OCR_SPACE_API_KEY` private.
- Use `uvicorn` behind a production server or container for deployment.
- Add rate limits for public use.
- Add persistent storage if analysis history is needed.
- Consider background jobs for very large resume batches.

