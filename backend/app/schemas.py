from typing import List, Optional

from pydantic import BaseModel


class ResumeDocument(BaseModel):
    id: str
    name: str
    content_hash: str
    text: str
    matched_skills: List[str]
    missing_skills: List[str]
    weighted_content: str
    parse_warning: Optional[str] = None
    duplicate_of: Optional[str] = None


class RankedCandidate(BaseModel):
    id: str
    name: str
    score: float
    bm25_score: float
    faiss_score: float
    keyword_score: float
    llm_score: float
    decision: str
    matched_skills: List[str]
    missing_skills: List[str]
    llm_summary: str
    strengths: List[str]
    weaknesses: List[str]
    ranking_explanation: str
    duplicate_of: Optional[str] = None
    parse_warning: Optional[str] = None
