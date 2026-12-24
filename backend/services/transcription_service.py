"""Groq Whisper transcription adapter used by the existing Meeting Intake UI."""
import os
import httpx

GROQ_TRANSCRIPTION_URL = "https://api.groq.com/openai/v1/audio/transcriptions"
ALLOWED_EXTENSIONS = {".mp3", ".m4a", ".wav", ".ogg", ".webm", ".mp4", ".flac"}
MAX_AUDIO_BYTES = 24 * 1024 * 1024


def transcription_configured() -> bool:
    return bool(os.getenv("GROQ_API_KEY"))


def transcribe_audio(filename: str, content: bytes) -> dict:
    if not transcription_configured():
        raise RuntimeError("Audio transcription is not configured. Set GROQ_API_KEY in backend/.env.")
    if not filename or "." not in filename:
        raise ValueError("Audio filename must include a supported extension.")
    extension = "." + filename.rsplit(".", 1)[-1].lower()
    if extension not in ALLOWED_EXTENSIONS:
        raise ValueError(f"Unsupported audio format. Allowed: {', '.join(sorted(ALLOWED_EXTENSIONS))}")
    if not content:
        raise ValueError("Uploaded audio file is empty.")
    if len(content) > MAX_AUDIO_BYTES:
        raise ValueError("Audio file exceeds the 24 MiB limit.")

    headers = {"Authorization": f"Bearer {os.environ['GROQ_API_KEY']}"}
    files = {"file": (filename, content)}
    data = {"model": os.getenv("GROQ_WHISPER_MODEL", "whisper-large-v3-turbo"), "response_format": "json"}
    try:
        response = httpx.post(GROQ_TRANSCRIPTION_URL, headers=headers, files=files, data=data, timeout=120.0)
        response.raise_for_status()
        result = response.json()
    except httpx.HTTPStatusError as exc:
        raise RuntimeError(f"Transcription provider returned HTTP {exc.response.status_code}.") from exc
    except httpx.HTTPError as exc:
        raise RuntimeError("Could not connect to the transcription provider.") from exc
    transcript = str(result.get("text", "")).strip()
    if not transcript:
        raise RuntimeError("The transcription provider returned an empty transcript.")
    return {"transcript": transcript, "provider": "groq-whisper", "model": data["model"]}
