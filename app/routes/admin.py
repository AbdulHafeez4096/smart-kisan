
from flask import Blueprint, render_template
from app.utils.decorators import admin_required

admin = Blueprint(
    "admin",
    __name__,
    url_prefix="/admin"
)


@admin.route("/dashboard")
@admin_required
def dashboard():

    return render_template("admin/dashboard.html")
