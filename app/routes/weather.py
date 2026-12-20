
import logging

from flask import Blueprint, render_template, flash
from flask_login import login_required, current_user

from app.database import get_db_connection
from app.services.weather_service import (
    get_coordinates,
    get_weather,
    generate_weather_warnings,
)

weather = Blueprint(
    "weather",
    __name__,
    url_prefix="/farmer/weather"
)

logger = logging.getLogger(__name__)


@weather.route("/")
@login_required
def index():
    connection = None
    cursor = None

    weather_data = None
    warnings = []
    location_name = "Your farm"

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT district, province, latitude, longitude
            FROM users
            WHERE id = %s
            """,
            (current_user.id,)
        )
        farmer_location = cursor.fetchone()

        if not farmer_location:
            flash("Farmer location could not be found.", "warning")
            return render_template(
                "farmer/weather.html",
                weather=None,
                warnings=[],
                location_name=location_name
            )

        district = farmer_location.get("district")
        province = farmer_location.get("province")

        location_name = ", ".join(
            part for part in [district, province] if part
        ) or "Your farm"

        latitude, longitude = get_coordinates(
            district,
            province,
            farmer_location.get("latitude"),
            farmer_location.get("longitude"),
        )

        weather_data = get_weather(latitude, longitude)
        warnings = generate_weather_warnings(weather_data)

        current = weather_data["current"]

        cursor.execute(
            """
            INSERT INTO weather_records
            (
                farmer_id,
                location_name,
                temperature,
                humidity,
                rainfall,
                wind_speed,
                weather_description,
                recorded_at
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, NOW())
            """,
            (
                current_user.id,
                location_name,
                current["temperature"],
                current["humidity"],
                current["rainfall"],
                current["wind_speed"],
                current["description"],
            )
        )
        connection.commit()

    except ValueError as error:
        flash(str(error), "warning")

    except Exception:
        logger.exception("Unable to load farmer weather")
        flash(
            "Weather information is temporarily unavailable. "
            "Please try again.",
            "danger"
        )

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()

    return render_template(
        "farmer/weather.html",
        weather=weather_data,
        warnings=warnings,
        location_name=location_name
    )
