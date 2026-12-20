
from datetime import date

from flask import (
    Blueprint,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    abort
)
from flask_login import login_required, current_user

from app.database import get_db_connection


crops = Blueprint(
    "crops",
    __name__,
    url_prefix="/farmer/crops"
)


LAND_UNITS = {
    "acre": "Acre",
    "kanal": "Kanal",
    "marla": "Marla",
    "hectare": "Hectare"
}

GROWTH_STAGES = [
    "Land Preparation",
    "Sowing",
    "Germination",
    "Seedling",
    "Vegetative Growth",
    "Flowering",
    "Fruiting",
    "Maturity",
    "Harvesting"
]


def parse_crop_form():
    crop_id = request.form.get("crop_id", type=int)
    land_area = request.form.get("land_area", type=float)
    land_unit = request.form.get("land_unit", "").strip()
    growth_stage = request.form.get("growth_stage", "").strip()
    sowing_date = request.form.get("sowing_date", "").strip() or None
    harvest_date = (
        request.form.get("expected_harvest_date", "").strip() or None
    )

    if not crop_id or land_area is None or land_area <= 0:
        raise ValueError("Please select a crop and enter a valid land area.")

    if land_unit not in LAND_UNITS:
        raise ValueError("Please select a valid land measurement unit.")

    if growth_stage not in GROWTH_STAGES:
        raise ValueError("Please select a valid crop growth stage.")

    try:
        if sowing_date:
            date.fromisoformat(sowing_date)
        if harvest_date:
            date.fromisoformat(harvest_date)
    except ValueError:
        raise ValueError("Please enter valid dates.")

    if sowing_date and harvest_date and harvest_date < sowing_date:
        raise ValueError("Harvest date cannot be earlier than sowing date.")

    return {
        "crop_id": crop_id,
        "land_area": land_area,
        "land_unit": land_unit,
        "growth_stage": growth_stage,
        "sowing_date": sowing_date,
        "expected_harvest_date": harvest_date
    }


@crops.route("/")
@login_required
def index():

    if current_user.role != "farmer":
        abort(403)

    connection = None
    cursor = None
    available_crops = []
    farmer_crops = []

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT id, crop_name_en, crop_name_ur, season,
                   scientific_name, sowing_period, harvesting_period
            FROM crops
            ORDER BY crop_name_en
            """
        )
        available_crops = cursor.fetchall()

        cursor.execute(
            """
            SELECT
                fc.id AS farmer_crop_id,
                fc.land_area,
                fc.land_unit,
                fc.growth_stage,
                fc.sowing_date,
                fc.expected_harvest_date,
                c.id AS crop_id,
                c.crop_name_en,
                c.crop_name_ur,
                c.season
            FROM farmer_crops fc
            INNER JOIN crops c ON c.id = fc.crop_id
            WHERE fc.farmer_id = %s
            ORDER BY fc.id DESC
            """,
            (current_user.id,)
        )
        farmer_crops = cursor.fetchall()

    except Exception:
        import logging
        logging.exception("Could not load farmer crops")
        flash("Could not load crop information. Please try again.", "danger")

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()

    return render_template(
        "farmer/crops.html",
        available_crops=available_crops,
        farmer_crops=farmer_crops,
        land_units=LAND_UNITS,
        growth_stages=GROWTH_STAGES
    )


@crops.route("/add", methods=["POST"])
@login_required
def add():

    if current_user.role != "farmer":
        abort(403)

    connection = None
    cursor = None

    try:
        data = parse_crop_form()

        connection = get_db_connection()
        cursor = connection.cursor()

        cursor.execute(
            "SELECT id FROM crops WHERE id = %s",
            (data["crop_id"],)
        )

        if not cursor.fetchone():
            flash("The selected crop does not exist.", "danger")
            return redirect(url_for("crops.index"))

        cursor.execute(
            """
            INSERT INTO farmer_crops
            (
                farmer_id,
                crop_id,
                land_area,
                land_unit,
                growth_stage,
                sowing_date,
                expected_harvest_date
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            """,
            (
                current_user.id,
                data["crop_id"],
                data["land_area"],
                data["land_unit"],
                data["growth_stage"],
                data["sowing_date"],
                data["expected_harvest_date"]
            )
        )

        connection.commit()
        flash("Your crop has been added successfully.", "success")

    except ValueError as error:
        flash(str(error), "danger")

    except Exception:
        if connection:
            connection.rollback()

        import logging
        logging.exception("Could not add farmer crop")
        flash("Could not add crop. Please check the database.", "danger")

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()

    return redirect(url_for("crops.index"))


@crops.route("/edit/<int:farmer_crop_id>", methods=["GET", "POST"])
@login_required
def edit(farmer_crop_id):

    if current_user.role != "farmer":
        abort(403)

    connection = None
    cursor = None
    farmer_crop = None
    available_crops = []

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT
                fc.id AS farmer_crop_id,
                fc.crop_id,
                fc.land_area,
                fc.land_unit,
                fc.growth_stage,
                fc.sowing_date,
                fc.expected_harvest_date,
                c.crop_name_en
            FROM farmer_crops fc
            INNER JOIN crops c ON c.id = fc.crop_id
            WHERE fc.id = %s AND fc.farmer_id = %s
            LIMIT 1
            """,
            (farmer_crop_id, current_user.id)
        )

        farmer_crop = cursor.fetchone()

        if not farmer_crop:
            abort(404)

        cursor.execute(
            """
            SELECT id, crop_name_en, crop_name_ur
            FROM crops
            ORDER BY crop_name_en
            """
        )
        available_crops = cursor.fetchall()

        if request.method == "POST":
            data = parse_crop_form()

            cursor.execute(
                """
                UPDATE farmer_crops
                SET crop_id = %s,
                    land_area = %s,
                    land_unit = %s,
                    growth_stage = %s,
                    sowing_date = %s,
                    expected_harvest_date = %s
                WHERE id = %s AND farmer_id = %s
                """,
                (
                    data["crop_id"],
                    data["land_area"],
                    data["land_unit"],
                    data["growth_stage"],
                    data["sowing_date"],
                    data["expected_harvest_date"],
                    farmer_crop_id,
                    current_user.id
                )
            )

            connection.commit()
            flash("Crop information updated successfully.", "success")
            return redirect(url_for("crops.index"))

    except ValueError as error:
        flash(str(error), "danger")

    except Exception:
        if connection:
            connection.rollback()

        import logging
        logging.exception("Could not update farmer crop")
        flash("Could not update crop information.", "danger")

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()

    # Reload current data after a validation error
    if farmer_crop is None or request.method == "POST":
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)
        try:
            cursor.execute(
                """
                SELECT
                    fc.id AS farmer_crop_id,
                    fc.crop_id,
                    fc.land_area,
                    fc.land_unit,
                    fc.growth_stage,
                    fc.sowing_date,
                    fc.expected_harvest_date,
                    c.crop_name_en
                FROM farmer_crops fc
                INNER JOIN crops c ON c.id = fc.crop_id
                WHERE fc.id = %s AND fc.farmer_id = %s
                LIMIT 1
                """,
                (farmer_crop_id, current_user.id)
            )
            farmer_crop = cursor.fetchone()
        finally:
            cursor.close()
            connection.close()

    return render_template(
        "farmer/crop_edit.html",
        farmer_crop=farmer_crop,
        available_crops=available_crops,
        land_units=LAND_UNITS,
        growth_stages=GROWTH_STAGES
    )


@crops.route("/delete/<int:farmer_crop_id>", methods=["POST"])
@login_required
def delete(farmer_crop_id):

    if current_user.role != "farmer":
        abort(403)

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor()

        cursor.execute(
            """
            DELETE FROM farmer_crops
            WHERE id = %s AND farmer_id = %s
            """,
            (farmer_crop_id, current_user.id)
        )

        connection.commit()

        if cursor.rowcount:
            flash("Crop removed from your farm.", "success")
        else:
            flash("Crop record not found.", "warning")

    except Exception:
        if connection:
            connection.rollback()

        import logging
        logging.exception("Could not delete farmer crop")
        flash("Could not remove crop.", "danger")

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()

    return redirect(url_for("crops.index"))
