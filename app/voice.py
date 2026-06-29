from __future__ import annotations

import base64
import io

from openai import OpenAI

from app.config import settings


def _client() -> OpenAI:
    return OpenAI(api_key=settings.openai_api_key)


def transcribe_audio(file_bytes: bytes, filename: str = "audio.webm") -> str:
    """Speech to text via Whisper."""
    buffer = io.BytesIO(file_bytes)
    buffer.name = filename
    result = _client().audio.transcriptions.create(
        model="whisper-1",
        file=buffer,
    )
    return result.text.strip()


def speak_text(text: str) -> bytes:
    """Text to speech. Returns mp3 bytes.

    Demo uses OpenAI TTS; in production this is swapped for ElevenLabs
    (streaming) without touching the rest of the pipeline.
    """
    response = _client().audio.speech.create(
        model="tts-1",
        voice=settings.tts_voice,
        input=text[:4096],
    )
    return response.content


def speak_text_data_uri(text: str) -> str:
    """TTS returned as a base64 data URI, playable directly in the browser."""
    audio = speak_text(text)
    b64 = base64.b64encode(audio).decode("ascii")
    return f"data:audio/mpeg;base64,{b64}"
