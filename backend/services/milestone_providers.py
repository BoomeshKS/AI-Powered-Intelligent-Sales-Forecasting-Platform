"""Optional providers for the workspace. Credentials stay on the server."""
import os
from pathlib import Path

import httpx
from fastapi import HTTPException

AUDIO_LIMIT = 24 * 1024 * 1024
FORMATS = {".mp3", ".m4a", ".wav", ".ogg", ".webm", ".mp4", ".flac"}


def provider_key(name, message):
    value = os.getenv(name, "").strip()
    if not value:
        raise HTTPException(503, message)
    return value


def check_provider(response, provider):
    if response.status_code in (401, 403):
        raise HTTPException(502, f"{provider} rejected the workspace credentials.")
    if response.status_code == 429:
        raise HTTPException(429, f"{provider} is busy. Try again shortly.")
    if not response.is_success:
        raise HTTPException(502, f"{provider} could not complete this request.")


async def transcribe(file):
    key = provider_key("GROQ_API_KEY", "Audio transcription is not configured. Paste or import a transcript instead.")
    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in FORMATS:
        raise HTTPException(422, "Choose an MP3, M4A, WAV, OGG, WebM, MP4 or FLAC file.")
    contents = await file.read(AUDIO_LIMIT + 1)
    if not contents or len(contents) > AUDIO_LIMIT:
        raise HTTPException(422, "Choose a nonempty recording up to 24 MiB.")
    try:
        async with httpx.AsyncClient(timeout=90) as client:
            response = await client.post(
                "https://api.groq.com/openai/v1/audio/transcriptions",
                headers={"Authorization": f"Bearer {key}"},
                files={"file": ("recording" + suffix, contents, file.content_type)},
                data={"model": "whisper-large-v3-turbo", "response_format": "json"},
            )
        check_provider(response, "Transcription service")
        transcript = response.json().get("text")
        if not isinstance(transcript, str) or not transcript.strip():
            raise HTTPException(422, "No speech was detected. Try another recording.")
        return {"transcript": transcript.strip()}
    except (httpx.RequestError, ValueError) as exc:
        raise HTTPException(502, "The transcription service is unavailable. Your recording can be retried.") from exc
