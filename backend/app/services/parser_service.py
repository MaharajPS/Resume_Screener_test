import asyncio
import os
import tempfile
from pathlib import Path
from typing import Optional

import httpx
import pdfplumber
from fastapi import UploadFile

from app.core.config import get_settings


def _extract_text_pdf_sync(file_path: str) -> str:
    text_parts: list[str] = []
    with pdfplumber.open(file_path) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text() or ""
            if page_text:
                text_parts.append(page_text)
    return "\n".join(text_parts).strip()


async def extract_text_pdf(file_path: str) -> str:
    try:
        return await asyncio.to_thread(_extract_text_pdf_sync, file_path)
    except Exception:
        return ""


async def extract_text_ocr(file_path: str) -> str:
    settings = get_settings()
    try:
        file_bytes = await asyncio.to_thread(Path(file_path).read_bytes)
        async with httpx.AsyncClient(timeout=settings.ocr_timeout_seconds) as client:
            response = await client.post(
                settings.ocr_space_url,
                files={"file": ("resume.pdf", file_bytes, "application/pdf")},
                data={"apikey": settings.ocr_space_api_key, "OCREngine": "2"},
            )
            response.raise_for_status()

        payload = response.json()
        if payload.get("IsErroredOnProcessing"):
            return ""
        parsed = payload.get("ParsedResults") or []
        return "\n".join(item.get("ParsedText", "") for item in parsed).strip()
    except Exception:
        return ""


async def parse_resume_file(upload_file: UploadFile) -> tuple[str, Optional[str]]:
    settings = get_settings()
    suffix = Path(upload_file.filename or "resume.pdf").suffix or ".pdf"
    temp = tempfile.NamedTemporaryFile(delete=False, suffix=suffix)
    temp_path = temp.name

    try:
        contents = await upload_file.read()
        await asyncio.to_thread(temp.write, contents)
        await asyncio.to_thread(temp.close)

        text = await extract_text_pdf(temp_path)
        warning = None

        cleaned_text = text.strip()
        if len(cleaned_text) < settings.ocr_text_threshold:
            print(
                f"PDF text is sparse (length: {len(cleaned_text)} < {settings.ocr_text_threshold}). Running OCR fallback with ocr.space..."
            )
            ocr_text = await extract_text_ocr(temp_path)
            if ocr_text:
                text = ocr_text
                warning = "PDF text was sparse; OCR fallback was used."
            else:
                warning = "PDF text was sparse and OCR fallback returned no text."
        else:
            print(
                f"Digital PDF detected (length: {len(cleaned_text)} >= {settings.ocr_text_threshold}). Using pdfplumber extracted text."
            )

        return text, warning
    finally:
        try:
            await asyncio.to_thread(os.unlink, temp_path)
        except FileNotFoundError:
            pass
