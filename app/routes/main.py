
from flask import Blueprint, jsonify, render_template
from app.database import get_db_connection

main = Blueprint("main", __name__)

@main.route("/")
def index():
    return render_template("index.html")

@main.route("/health")
def health():
    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor()
        cursor.execute("SELECT 1")
        cursor.fetchone()

        return jsonify({
            "status": "success",
            "application": "Smart Kisan",
            "database": "connected"
        })

    except Exception:
        return jsonify({
            "status": "error",
            "message": "Database connection failed"
        }), 503

    finally:
        if cursor:
            cursor.close()

        if connection:
            connection.close()