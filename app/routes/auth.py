
from flask import (
    Blueprint,
    render_template,
    redirect,
    url_for,
    flash,
    request
)

from flask_login import login_user, logout_user, login_required
from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)
from urllib.parse import urlparse, urljoin

from app.database import get_db_connection
from app.forms import RegistrationForm, LoginForm
from app.models import User


auth = Blueprint("auth", __name__, url_prefix="/auth")


def is_safe_redirect(target):
    if not target:
        return False

    base_url = urlparse(request.host_url)
    redirect_url = urlparse(urljoin(request.host_url, target))

    return (
        redirect_url.scheme in ("http", "https")
        and redirect_url.netloc == base_url.netloc
    )


@auth.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "GET" and request.args.get("next"):
        flash("Please create your farmer account.", "info")

    form = RegistrationForm()

    if form.validate_on_submit():

        name = form.name.data.strip()
        email = form.email.data.strip().lower() if form.email.data else None
        phone = form.phone.data.strip()
        password = form.password.data
        language = form.language.data
        province = form.province.data.strip() if form.province.data else None
        district = form.district.data.strip() if form.district.data else None

        if not email and not phone:
            flash("Please provide an email or phone number.", "danger")
            return render_template("auth/register.html", form=form)

        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        try:
            cursor.execute(
                """
                SELECT id
                FROM users
                WHERE phone = %s
                   OR (%s IS NOT NULL AND email = %s)
                LIMIT 1
                """,
                (phone, email, email)
            )

            if cursor.fetchone():
                flash(
                    "This phone number or email is already registered.",
                    "danger"
                )
                return render_template(
                    "auth/register.html",
                    form=form
                )

            password_hash = generate_password_hash(password)

            insert_cursor = connection.cursor()

            insert_cursor.execute(
                """
                INSERT INTO users
                (
                    name, email, phone, password_hash,
                    role, language, province, district
                )
                VALUES (%s, %s, %s, %s, 'farmer', %s, %s, %s)
                """,
                (
                    name,
                    email,
                    phone,
                    password_hash,
                    language,
                    province,
                    district
                )
            )

            connection.commit()
            insert_cursor.close()

            flash(
                "Your farmer account has been created. Please log in.",
                "success"
            )

            return redirect(url_for("auth.login"))

        except Exception:
            connection.rollback()
            flash(
                "Account creation failed. Please check your details and try again.",
                "danger"
            )

        finally:
            cursor.close()
            connection.close()

    return render_template("auth/register.html", form=form)


@auth.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "GET" and request.args.get("next"):
        flash("Please log in to continue.", "info")

    form = LoginForm()

    if form.validate_on_submit():

        identifier = form.identifier.data.strip()
        password = form.password.data

        user = User.get_by_identifier(identifier)

        if (
            user
            and user.is_active
            and check_password_hash(user.password_hash, password)
        ):

            login_user(user)

            next_page = request.args.get("next")

            if is_safe_redirect(next_page):
                return redirect(next_page)

            if user.role == "admin":
                return redirect(url_for("admin.dashboard"))

            return redirect(url_for("dashboard.index"))

        flash(
            "Incorrect login details or inactive account.",
            "danger"
        )

    return render_template("auth/login.html", form=form)


@auth.route("/logout", methods=["POST"])
@login_required
def logout():

    logout_user()

    flash("You have logged out successfully.", "success")

    return redirect(url_for("main.index"))
