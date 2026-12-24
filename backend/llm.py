
"""
Shared LLM helper (Gemini or OpenAI).

Returns None on failure so callers can use fallback logic.
"""

import json
import os
import re
from typing import Optional, Tuple

from pathlib import Path

import httpx
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent / ".env", override=False)


def _timeout() -> float:
    try:
        return float(os.getenv("LLM_TIMEOUT_SECONDS", "30"))
    except ValueError:
        return 30.0


def provider() -> str:
    choice = os.getenv("LLM_PROVIDER", "").strip().lower()

    has_gemini = bool(os.getenv("GEMINI_API_KEY"))
    has_openai = bool(os.getenv("OPENAI_API_KEY"))

    if choice in ("none", "off", "rules"):
        return "none"

    if choice == "gemini":
        return "gemini" if has_gemini else "none"

    if choice == "openai":
        return "openai" if has_openai else "none"

    return "gemini" if has_gemini else (
        "openai" if has_openai else "none"
    )


def _parse_json(text: str) -> Optional[dict]:
    text = (text or "").strip()

    text = re.sub(
        r"^```(?:json)?\s*|\s*```$",
        "",
        text
    )

    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", text, re.S)

        if not match:
            return None

        try:
            data = json.loads(match.group(0))
        except json.JSONDecodeError:
            return None

    return data if isinstance(data, dict) else None


def generate_json(
    prompt: str,
    temperature: float = 0.4
) -> Tuple[Optional[dict], str]:

    name = provider()

    try:

        # GEMINI API
        if name == "gemini":

            model = os.getenv(
                "GEMINI_MODEL",
                "gemini-3.5-flash-lite"
            )

            api_key = os.getenv("GEMINI_API_KEY")

            if not api_key:
                return None, name

            response = httpx.post(
                f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",

                headers={"x-goog-api-key": api_key},

                timeout=_timeout(),

                json={
                    "contents": [
                        {
                            "parts": [
                                {"text": prompt}
                            ]
                        }
                    ],
                    "generationConfig": {
                        "responseMimeType": "application/json"
                    }
                }
            )

            response.raise_for_status()

            result = response.json()

            generated_text = (
                result["candidates"][0]
                ["content"]["parts"][0]["text"]
            )

            return _parse_json(generated_text), name

        # OPENAI API
        if name == "openai":

            api_key = os.getenv("OPENAI_API_KEY")

            if not api_key:
                return None, name

            response = httpx.post(
                "https://api.openai.com/v1/chat/completions",

                headers={
                    "Authorization": f"Bearer {api_key}"
                },

                timeout=_timeout(),

                json={
                    "model": os.getenv(
                        "OPENAI_MODEL",
                        "gpt-4o-mini"
                    ),
                    "temperature": temperature,
                    "response_format": {
                        "type": "json_object"
                    },
                    "messages": [
                        {
                            "role": "system",
                            "content": "Reply with a single valid JSON object only."
                        },
                        {
                            "role": "user",
                            "content": prompt
                        }
                    ]
                }
            )

            response.raise_for_status()

            result = response.json()

            generated_text = (
                result["choices"][0]
                ["message"]["content"]
            )

            return _parse_json(generated_text), name

    except httpx.HTTPStatusError as error:
        print(
            f"LLM HTTP ERROR ({name}):",
            error.response.status_code,
            error.response.text
        )

    except Exception as error:
        print(f"LLM ERROR ({name}): {type(error).__name__}")

    return None, name
