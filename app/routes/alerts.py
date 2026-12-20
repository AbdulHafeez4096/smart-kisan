
import logging

from flask import Blueprint, render_template, redirect, url_for, flash
from flask_login import login_required, current_user

from app.database import get_db_connection

alerts = Blueprint(
    "alerts",
    __name__,
    url_prefix="/farmer/alerts"
)

logger = logging.getLogger(__name__)


@alerts.route("/")
@login_required
def index():
    connection = None
    cursor = None
    alert_list = []

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT district, province
            FROM users
            WHERE id = %s
            """,
            (current_user.id,)
        )
        farmer = cursor.fetchone() or {}

        district = farmer.get("district")
        province = farmer.get("province")

        cursor.execute(
            """
            SELECT
                a.id,
                a.title_en,
                a.title_ur,
                a.message_en,
                a.message_ur,
                a.alert_type,
                a.severity,
                a.created_by,
                a.expires_at,
                ar.read_at
            FROM alerts a
            LEFT JOIN alert_reads ar
                ON ar.alert_id = a.id
                AND ar.farmer_id = %s
            WHERE
                (a.district IS NULL OR a.district = %s)
                AND (a.province IS NULL OR a.province = %s)
                AND (a.expires_at IS NULL OR a.expires_at > NOW())
            ORDER BY
                CASE a.severity
                    WHEN 'critical' THEN 1
                    WHEN 'high' THEN 2
                    WHEN 'medium' THEN 3
                    ELSE 4
                END,
                a.created_at DESC
            """,
            (current_user.id, district, province)
        )

        alert_list = cursor.fetchall()

    except Exception:
        logger.exception("Unable to load farmer alerts")
        flash("Unable to load alerts right now.", "danger")

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()

    return render_template(
        "farmer/alerts.html",
        alerts=alert_list
    )


@alerts.route("/read/<int:alert_id>", methods=["POST"])
@login_required
def mark_read(alert_id):
    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT id
            FROM alerts
            WHERE id = %s
              AND (expires_at IS NULL OR expires_at > NOW())
              AND (district IS NULL OR district = (
                  SELECT district FROM users WHERE id = %s
              ))
              AND (province IS NULL OR province = (
                  SELECT province FROM users WHERE id = %s
              ))
            """,
            (alert_id, current_user.id, current_user.id)
        )

        if not cursor.fetchone():
            flash("This alert is unavailable.", "warning")
            return redirect(url_for("alerts.index"))

        cursor.execute(
            """
            INSERT INTO alert_reads (alert_id, farmer_id, read_at)
            VALUES (%s, %s, NOW())
            ON DUPLICATE KEY UPDATE read_at = NOW()
            """,
            (alert_id, current_user.id)
        )

        connection.commit()
        flash("Alert marked as read.", "success")

    except Exception:
        if connection:
            connection.rollback()
        logger.exception("Unable to mark alert as read")
        flash("Could not update this alert.", "danger")

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()

    return redirect(url_for("alerts.index"))
