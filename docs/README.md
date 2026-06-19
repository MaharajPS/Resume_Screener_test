# Resume Screening System Documentation

This folder contains the practical documentation for the AI Resume Screener.

## Documents

- [Backend Documentation](./BACKEND_DOCUMENTATION.md)
- [Frontend Documentation](./FRONTEND_DOCUMENTATION.md)

## System Summary

The project is a full-stack resume screening application.

Recruiter workflow:

1. Paste a job description.
2. Upload one or more PDF resumes.
3. Backend extracts resume text.
4. Gemini extracts JD requirements.
5. Backend ranks resumes using deterministic hybrid scoring.
6. OpenRouter generates explanation only.
7. Frontend displays candidate cards and exports results to Excel.

## Important Rule

LLMs are not used for final scoring.

Gemini is used for JD keyword extraction. OpenRouter is used for recruiter-facing explanation. The actual ranking score comes from:

- BM25 lexical relevance
- FAISS semantic similarity
- matched keyword ratio

