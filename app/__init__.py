
import os

from flask import Flask
from config import Config

from app.extensions import csrf, login_manager
from app.database import init_db_pool
from app.models import User


def create_app():

    app = Flask(__name__)

    app.config.from_object(Config)

    if not app.config.get("SECRET_KEY"):
        raise RuntimeError("SECRET_KEY is missing from .env")

    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

    csrf.init_app(app)

    login_manager.init_app(app)
    login_manager.login_view = "auth.login"
    login_manager.login_message = "Please log in to continue."

    init_db_pool(app)

    @login_manager.user_loader
    def load_user(user_id):
        try:
            return User.get_by_id(int(user_id))
        except (ValueError, TypeError):
            return None

    from app.routes.main import main
    from app.routes.auth import auth
    from app.routes.dashboard import dashboard
    from app.routes.admin import admin
    from app.routes.crops import crops
    from app.routes.weather import weather
    from app.routes.alerts import alerts
    from app.routes.chatbot import chatbot
    from app.routes.voice import voice

    app.register_blueprint(main)
    app.register_blueprint(auth)
    app.register_blueprint(dashboard)
    app.register_blueprint(admin)
    app.register_blueprint(crops)
    app.register_blueprint(weather)
    app.register_blueprint(alerts)
    app.register_blueprint(chatbot)
    app.register_blueprint(voice)

    return app
