
from flask import Blueprint, render_template
from flask_login import login_required, current_user

from app.database import get_db_connection

dashboard = Blueprint(
    "dashboard",
    __name__,
    url_prefix="/farmer"
)


@dashboard.route("/dashboard")
@login_required
def index():

    if current_user.role != "farmer":
        return render_template("errors/403.html"), 403

    connection = None
    cursor = None

    total_crops = 0
    unread_alerts = 0
    farmer_crops = []
    recent_alerts = []

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        # Count farmer's registered crops
        cursor.execute(
            """
            SELECT COUNT(*) AS total
            FROM farmer_crops
            WHERE farmer_id = %s
            """,
            (current_user.id,)
        )

        result = cursor.fetchone()
        total_crops = result["total"] if result else 0

        # Retrieve farmer's crops
        cursor.execute(
            """
            SELECT
                c.id,
                c.crop_name_en,
                c.crop_name_ur,
                fc.land_area,
                fc.land_unit,
                fc.growth_stage,
                fc.sowing_date
            FROM farmer_crops fc
            INNER JOIN crops c ON c.id = fc.crop_id
            WHERE fc.farmer_id = %s
            ORDER BY fc.id DESC
            LIMIT 6
            """,
            (current_user.id,)
        )

        farmer_crops = cursor.fetchall()

        # Count unread alerts for the farmer's district
        cursor.execute(
            """
            SELECT COUNT(*) AS total
            FROM alerts a
            LEFT JOIN alert_reads ar
                ON ar.alert_id = a.id
                AND ar.farmer_id = %s
            WHERE ar.alert_id IS NULL
              AND (a.district IS NULL OR a.district = %s)
              AND (a.province IS NULL OR a.province = %s)
              AND (a.expires_at IS NULL OR a.expires_at > NOW())
            """,
            (
                current_user.id,
                getattr(current_user, "district", None),
                getattr(current_user, "province", None),
            )
        )

        result = cursor.fetchone()
        unread_alerts = result["total"] if result else 0

        # Retrieve recent alerts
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
                a.created_at
            FROM alerts a
            WHERE (a.district IS NULL OR a.district = %s)
              AND (a.province IS NULL OR a.province = %s)
              AND (a.expires_at IS NULL OR a.expires_at > NOW())
            ORDER BY a.created_at DESC
            LIMIT 5
            """,
            (
                current_user.district,
                current_user.province
            )
        )

        recent_alerts = cursor.fetchall()

    except Exception:
        # Log the technical error in the terminal/server log.
        import logging
        logging.exception("Farmer dashboard database error")

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()

    return render_template(
        "farmer/dashboard.html",
        farmer=current_user,
        total_crops=total_crops,
        unread_alerts=unread_alerts,
        farmer_crops=farmer_crops,
        recent_alerts=recent_alerts
    )
