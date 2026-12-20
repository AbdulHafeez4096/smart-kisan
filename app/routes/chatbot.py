
import logging

from flask import (
    Blueprint,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    abort,
)
from flask_login import login_required, current_user

from app.database import get_db_connection
from app.services.ai_service import get_ai_response
from werkzeug.exceptions import HTTPException
from flask import send_file

import os
import uuid

from flask import current_app, jsonify
from werkzeug.exceptions import HTTPException
from app.services.image_service import (
    validate_and_prepare_image,
    analyze_crop_image,
)

chatbot = Blueprint(
    "chatbot",
    __name__,
    url_prefix="/farmer/assistant"
)

logger = logging.getLogger(__name__)

MAX_MESSAGE_LENGTH = 2000


def get_crop_context(cursor, farmer_id):
    """Get the farmer's registered crops and their growth stages."""

    cursor.execute(
        """
        SELECT
            c.crop_name_en,
            c.crop_name_ur,
            fc.land_area,
            fc.land_unit,
            fc.growth_stage,
            fc.sowing_date
        FROM farmer_crops fc
        JOIN crops c ON c.id = fc.crop_id
        WHERE fc.farmer_id = %s
        ORDER BY fc.id DESC
        LIMIT 10
        """,
        (farmer_id,)
    )

    crops = cursor.fetchall()

    if not crops:
        return "No registered crops are available."

    lines = []

    for crop in crops:
        lines.append(
            f"Crop: {crop.get('crop_name_en') or 'Unknown'} "
            f"({crop.get('crop_name_ur') or ''}); "
            f"Area: {crop.get('land_area')} "
            f"{crop.get('land_unit')}; "
            f"Growth stage: {crop.get('growth_stage')}; "
            f"Sowing date: {crop.get('sowing_date')}"
        )

    return "\n".join(lines)


@chatbot.route("/", defaults={"session_id": None}, methods=["GET", "POST"])
@chatbot.route("/<int:session_id>", methods=["GET", "POST"])
@login_required
def index(session_id):
    if getattr(current_user, "role", None) != "farmer":
        abort(403)

    connection = None
    cursor = None
    messages = []
    sessions = []
    active_session = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        # Load only this farmer's chat sessions.
        cursor.execute(
            """
            SELECT id, title, created_at
            FROM chat_sessions
            WHERE farmer_id = %s
            ORDER BY created_at DESC
            LIMIT 20
            """,
            (current_user.id,)
        )
        sessions = cursor.fetchall()

        # Check ownership if a session was requested.
        if session_id is not None:
            cursor.execute(
                """
                SELECT id, title
                FROM chat_sessions
                WHERE id = %s AND farmer_id = %s
                """,
                (session_id, current_user.id)
            )
            active_session = cursor.fetchone()

            if not active_session:
                abort(404)

        if request.method == "POST":
            question = request.form.get("message", "").strip()

            if not question:
                flash("Please type your farming question.", "warning")
                return redirect(
                    url_for("chatbot.index", session_id=session_id)
                )

            if len(question) > MAX_MESSAGE_LENGTH:
                flash(
                    "Your question is too long. Please keep it under "
                    "2000 characters.",
                    "warning"
                )
                return redirect(
                    url_for("chatbot.index", session_id=session_id)
                )

            # Create a new session for the first question.
            if active_session is None:
                title = question[:80]

                cursor.execute(
                    """
                    INSERT INTO chat_sessions (farmer_id, title, created_at)
                    VALUES (%s, %s, NOW())
                    """,
                    (current_user.id, title)
                )

                session_id = cursor.lastrowid

                active_session = {
                    "id": session_id,
                    "title": title
                }

                connection.commit()

            # Save the farmer's question.
            cursor.execute(
                """
                INSERT INTO chat_messages
                (
                    session_id,
                    sender,
                    input_type,
                    message_text,
                    detected_language,
                    response_language,
                    created_at
                )
                VALUES (%s, 'farmer', 'text', %s, %s, %s, NOW())
                """,
                (
                    session_id,
                    question,
                    getattr(current_user, "language", "ur"),
                    getattr(current_user, "language", "ur"),
                
                )
            )

            connection.commit()

            # Load the latest conversation messages.
            cursor.execute(
                """
                SELECT sender, message_text
                FROM chat_messages
                WHERE session_id = %s
                ORDER BY id DESC
                LIMIT 12
                """,
                (session_id,)
            )

            history_rows = cursor.fetchall()
            history_rows.reverse()

            ai_messages = []

            for item in history_rows:
                role = (
                    "assistant"
                    if item["sender"] == "assistant"
                    else "user"
                )

                ai_messages.append({
                    "role": role,
                    "content": item["message_text"]
                })

            # Add registered crop information.
            crop_context = get_crop_context(
                cursor,
                current_user.id
            )

            # Call the AI service.
            try:
                answer = get_ai_response(
                    
                    messages=ai_messages,
                    language = getattr(current_user, "language", None) or "ur",
                    crop_context=crop_context
                )
            

                cursor.execute(
                    """
                    INSERT INTO chat_messages
                    (
                        session_id,
                        sender,
                        input_type,
                        message_text,
                        detected_language,
                        response_language,
                        created_at
                    )
                    VALUES (%s, 'assistant', 'text', %s, %s, %s, NOW())
                    """,
                    (
                        session_id,
                        answer,
                        getattr(current_user, "language", "ur"),
                        getattr(current_user, "language", "ur"),
                    )
                )

                connection.commit()

            except Exception:
                connection.rollback()
                logger.exception("Smart Kisan AI response failed")

                flash(
                    "The AI assistant could not respond right now. "
                    "Please check your API settings and try again.",
                    "danger"
                )

            return redirect(
                url_for("chatbot.index", session_id=session_id)
            )

        # Load the active conversation for display.
        if active_session:
            cursor.execute(
                """
                SELECT id, sender, input_type, message_text, created_at
                FROM chat_messages
                WHERE session_id = %s
                ORDER BY created_at ASC, id ASC
                """,
                (session_id,)
            )
            messages = cursor.fetchall()
            
            
    except HTTPException:
        raise
    except Exception:
        logger.exception("Unable to load AI assistant")

        if connection:
            connection.rollback()

        flash(
            "The assistant could not be loaded. Please try again.",
            "danger"
        )

    finally:
        if cursor:
            cursor.close()

        if connection:
            connection.close()

    return render_template(
        "farmer/chatbot.html",
        messages=messages,
        sessions=sessions,
        active_session=active_session
    )


@chatbot.route("/image", methods=["POST"])
@login_required
def upload_crop_image():
    if getattr(current_user, "role", None) != "farmer":
        abort(403)

    connection = None
    cursor = None
    saved_path = None

    try:
        image_file = request.files.get("image")
        question = request.form.get("image_question", "").strip()

        if len(question) > 1000:
            flash("Please keep your image question under 1000 characters.", "warning")
            return redirect(url_for("chatbot.index"))

        image_bytes, mime_type, extension = validate_and_prepare_image(
            image_file
        )

        # Use a server-generated filename, never the user's filename.
        filename = f"{uuid.uuid4().hex}{extension}"

        upload_folder = os.path.join(
            current_app.config["UPLOAD_FOLDER"],
            "images"
        )
        os.makedirs(upload_folder, exist_ok=True)

        saved_path = os.path.join(upload_folder, filename)

        with open(saved_path, "wb") as image_output:
            image_output.write(image_bytes)

        # Store a relative path in MySQL.
        database_image_path = os.path.join(
            "images", filename
        ).replace("\\", "/")

        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        session_id_value = request.form.get("session_id", "").strip()
        active_session = None

        if session_id_value:
            try:
                session_id = int(session_id_value)
            except ValueError:
                abort(400)

            cursor.execute(
                """
                SELECT id, title
                FROM chat_sessions
                WHERE id = %s AND farmer_id = %s
                """,
                (session_id, current_user.id)
            )
            active_session = cursor.fetchone()

            if not active_session:
                abort(404)

        else:
            title = question[:80] if question else "Crop image question"

            cursor.execute(
                """
                INSERT INTO chat_sessions (farmer_id, title, created_at)
                VALUES (%s, %s, NOW())
                """,
                (current_user.id, title)
            )

            session_id = cursor.lastrowid
            connection.commit()

        # Save the farmer's image message.
        cursor.execute(
            """
            INSERT INTO chat_messages
            (
                session_id,
                sender,
                input_type,
                message_text,
                image_path,
                detected_language,
                response_language,
                created_at
            )
            VALUES (%s, 'farmer', 'image', %s, %s, %s, %s, NOW())
            """,
            (
                session_id,
                question or "Please examine this crop photograph.",
                database_image_path,
                getattr(current_user, "language", "ur"),
                getattr(current_user, "language", "ur"),
            )
        )
        connection.commit()

        crop_context = get_crop_context(
            cursor,
            current_user.id
        )

        answer = analyze_crop_image(
            image_bytes=image_bytes,
            mime_type=mime_type,
            question=question,
            language=getattr(current_user, "language", "ur") or "ur",
            crop_context=crop_context,
        )

        cursor.execute(
            """
            INSERT INTO chat_messages
            (
                session_id,
                sender,
                input_type,
                message_text,
                detected_language,
                response_language,
                created_at
            )
            VALUES (%s, 'assistant', 'text', %s, %s, %s, NOW())
            """,
            (
                session_id,
                answer,
                getattr(current_user, "language", "ur"),
                getattr(current_user, "language", "ur"),
            )
        )
        connection.commit()

        flash("Your crop photograph has been analyzed.", "success")

        return redirect(
            url_for("chatbot.index", session_id=session_id)
        )

    except HTTPException:
        if connection:
            connection.rollback()
        raise

    except ValueError as error:
        if connection:
            connection.rollback()
        flash(str(error), "warning")

    except Exception:
        if connection:
            connection.rollback()

        logger.exception("Crop image analysis failed")
        flash(
            "Image analysis failed. Check your API settings and try again.",
            "danger"
        )

    finally:
        if cursor:
            cursor.close()

        if connection:
            connection.close()

    # Delete the stored image if processing failed.
    if saved_path and os.path.exists(saved_path):
        try:
            os.remove(saved_path)
        except OSError:
            logger.exception("Could not remove failed image upload")

    return redirect(url_for("chatbot.index"))



@chatbot.route("/photo/<int:message_id>")
@login_required
def view_uploaded_photo(message_id):
    if getattr(current_user, "role", None) != "farmer":
        abort(403)

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT cm.image_path
            FROM chat_messages cm
            JOIN chat_sessions cs ON cs.id = cm.session_id
            WHERE cm.id = %s
              AND cs.farmer_id = %s
              AND cm.sender = 'farmer'
              AND cm.input_type = 'image'
            """,
            (message_id, current_user.id)
        )

        result = cursor.fetchone()

        if not result or not result.get("image_path"):
            abort(404)

        upload_root = os.path.realpath(
            current_app.config["UPLOAD_FOLDER"]
        )

        image_path = os.path.realpath(
            os.path.join(upload_root, result["image_path"])
        )

        # Prevent path traversal outside the uploads directory.
        if os.path.commonpath([upload_root, image_path]) != upload_root:
            abort(403)

        if not os.path.isfile(image_path):
            abort(404)

        return send_file(image_path)

    except HTTPException:
        raise

    except Exception:
        logger.exception("Unable to display uploaded crop photograph")
        abort(500)

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()
