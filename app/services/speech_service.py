
import logging
from io import BytesIO

from flask import current_app
from openai import OpenAI

logger = logging.getLogger(__name__)

SUPPORTED_AUDIO_TYPES = {
    "audio/webm": ".webm",
    "audio/ogg": ".ogg",
    "audio/mp4": ".mp4",
    "audio/mpeg": ".mp3",
    "audio/wav": ".wav",
    "audio/x-wav": ".wav",
    "audio/mp4; codecs=mp4a.40.2": ".mp4",
}


def transcribe_audio(audio_bytes, mime_type, language=None):
    """Convert a completed voice recording into text."""

    api_key = current_app.config.get("OPENAI_API_KEY")

    model = current_app.config.get(
        "OPENAI_TRANSCRIPTION_MODEL",
        "gpt-transcribe"
    )

    if not api_key:
        raise RuntimeError("OpenAI API key is missing.")

    if not audio_bytes:
        raise ValueError("The audio recording is empty.")

    if len(audio_bytes) > 10 * 1024 * 1024:
        raise ValueError("Audio recording must not exceed 10 MB.")

    base_mime_type = mime_type.split(";")[0].strip().lower()
    extension = SUPPORTED_AUDIO_TYPES.get(base_mime_type)

    if not extension:
        raise ValueError("This audio format is not supported.")

    audio_file = BytesIO(audio_bytes)
    audio_file.name = "farmer_recording" + extension

    client = OpenAI(api_key=api_key)

    # Do not force a language code here. The transcription model
    # can recognize the original language of the recording.
    transcription = client.audio.transcriptions.create(
        model=model,
        file=audio_file,
    )

    text = (transcription.text or "").strip()

    if not text:
        raise ValueError(
            "No speech was detected. Please record your question again."
        )

    return text
