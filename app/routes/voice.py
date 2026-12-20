
import logging

from flask import Blueprint, request, jsonify
from flask_login import login_required, current_user

from app.services.speech_service import transcribe_audio

voice = Blueprint(
    "voice",
    __name__,
    url_prefix="/farmer/voice"
)

logger = logging.getLogger(__name__)


@voice.route("/transcribe", methods=["POST"])
@login_required
def transcribe():
    if getattr(current_user, "role", None) != "farmer":
        return jsonify({
            "success": False,
            "error": "Farmer access is required."
        }), 403

    try:
        if request.content_length and request.content_length > 12 * 1024 * 1024:
            return jsonify({
                "success": False,
                "error": "Recording is too large."
            }), 413

        audio = request.files.get("audio")

        if not audio or not audio.filename:
            return jsonify({
                "success": False,
                "error": "Please record your question first."
            }), 400

        audio_bytes = audio.read(10 * 1024 * 1024 + 1)

        if len(audio_bytes) > 10 * 1024 * 1024:
            return jsonify({
                "success": False,
                "error": "Audio must not exceed 10 MB."
            }), 413

        transcript = transcribe_audio(
            audio_bytes=audio_bytes,
            mime_type=audio.mimetype,
            language=current_user.language
        )

        return jsonify({
            "success": True,
            "transcript": transcript
        })

    except ValueError as error:
        return jsonify({
            "success": False,
            "error": str(error)
        }), 400

    except Exception:
        logger.exception("Voice transcription failed")

        return jsonify({
            "success": False,
            "error": "Voice transcription is temporarily unavailable."
        }), 500
