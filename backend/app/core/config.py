import os
from functools import lru_cache
from typing import List

from dotenv import load_dotenv
from pydantic import BaseModel, Field, field_validator

load_dotenv()


class Settings(BaseModel):
    app_name: str = "Resume Screening System"
    cors_origins: List[str] = Field(default_factory=lambda: ["*"])

    bm25_weight: float = 0.4
    semantic_weight: float = 0.4
    keyword_weight: float = 0.2

    skill_match_threshold: int = 80
    ocr_text_threshold: int = 150
    skill_boost_multiplier: int = 3

    shortlist_threshold: float = 75.0
    review_threshold: float = 55.0

    embedding_model_name: str = "sentence-transformers/all-mpnet-base-v2"
# all-MiniLM-L6-v2
    ocr_space_api_key: str = "helloworld"
    ocr_space_url: str = "https://api.ocr.space/parse/image"
    ocr_timeout_seconds: float = 45.0

    openrouter_api_key: str = ""
    openrouter_url: str = "https://openrouter.ai/api/v1/chat/completions"
    openrouter_model: str = "openrouter/owl-alpha"
    openrouter_timeout_seconds: float = 45.0
    use_openrouter_jd_extraction: bool = True

    gemini_api_key: str = ""
    gemini_url: str = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    gemini_model: str = "gemini-2.0-flash"
    gemini_timeout_seconds: float = 35.0
    use_gemini_jd_extraction: bool = True

    max_resume_chars_for_llm: int = 1200000
    max_jd_chars_for_llm: int = 600000
    use_llm_scoring: bool = True
    llm_score_weight: float = 0.2

    @field_validator("bm25_weight", "semantic_weight", "keyword_weight")
    @classmethod
    def validate_weight(cls, value: float) -> float:
        if value < 0:
            raise ValueError("weights must be non-negative")
        return value

    @classmethod
    def from_env(cls) -> "Settings":
        cors = os.getenv("CORS_ORIGINS", "*")
        return cls(
            cors_origins=[item.strip() for item in cors.split(",") if item.strip()],
            bm25_weight=float(os.getenv("BM25_WEIGHT", "0.4")),
            semantic_weight=float(os.getenv("SEMANTIC_WEIGHT", "0.4")),
            keyword_weight=float(os.getenv("KEYWORD_WEIGHT", "0.2")),
            skill_match_threshold=int(os.getenv("SKILL_MATCH_THRESHOLD", "80")),
            ocr_text_threshold=int(os.getenv("OCR_TEXT_THRESHOLD", "150")),
            skill_boost_multiplier=int(os.getenv("SKILL_BOOST_MULTIPLIER", "3")),
            shortlist_threshold=float(os.getenv("SHORTLIST_THRESHOLD", "75")),
            review_threshold=float(os.getenv("REVIEW_THRESHOLD", "55")),
            embedding_model_name=os.getenv(
                "EMBEDDING_MODEL_NAME",
                "sentence-transformers/all-mpnet-base-v2",
            ),
            ocr_space_api_key=os.getenv("OCR_SPACE_API_KEY", "helloworld"),
            ocr_space_url=os.getenv(
                "OCR_SPACE_URL",
                "https://api.ocr.space/parse/image",
            ),
            ocr_timeout_seconds=float(os.getenv("OCR_TIMEOUT_SECONDS", "45")),
            openrouter_api_key=os.getenv("OPENROUTER_API_KEY", ""),
            openrouter_url=os.getenv(
                "OPENROUTER_URL",
                "https://openrouter.ai/api/v1/chat/completions",
            ),
            openrouter_model=os.getenv("OPENROUTER_MODEL", "openrouter/owl-alpha"),
            openrouter_timeout_seconds=float(
                os.getenv("OPENROUTER_TIMEOUT_SECONDS", "45")
            ),
            use_openrouter_jd_extraction=os.getenv(
                "USE_OPENROUTER_JD_EXTRACTION",
                "true",
            ).lower()
            in {"1", "true", "yes", "on"},
            gemini_api_key=os.getenv("GEMINI_API_KEY", ""),
            gemini_url=os.getenv(
                "GEMINI_URL",
                "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
            ),
            gemini_model=os.getenv("GEMINI_MODEL", "gemini-2.0-flash"),
            gemini_timeout_seconds=float(os.getenv("GEMINI_TIMEOUT_SECONDS", "35")),
            use_gemini_jd_extraction=os.getenv(
                "USE_GEMINI_JD_EXTRACTION",
                "true",
            ).lower()
            in {"1", "true", "yes", "on"},
            max_resume_chars_for_llm=int(os.getenv("MAX_RESUME_CHARS_FOR_LLM", "1200000")),
            max_jd_chars_for_llm=int(os.getenv("MAX_JD_CHARS_FOR_LLM", "600000")),
            use_llm_scoring=os.getenv("USE_LLM_SCORING", "true").lower() in {"1", "true", "yes", "on"},
            llm_score_weight=float(os.getenv("LLM_SCORE_WEIGHT", "0.2")),
        )

    @property
    def normalized_weights(self) -> tuple[float, float, float]:
        total = self.bm25_weight + self.semantic_weight + self.keyword_weight
        if total == 0:
            return 0.4, 0.4, 0.2
        return (
            self.bm25_weight / total,
            self.semantic_weight / total,
            self.keyword_weight / total,
        )


@lru_cache
def get_settings() -> Settings:
    return Settings.from_env()
