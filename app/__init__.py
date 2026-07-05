from flask import Flask
from dotenv import load_dotenv

from .auth_service import init_auth_store
from .config import get_config


def create_app() -> Flask:
    load_dotenv(override=True)
    app = Flask(__name__)
    app.config.update(get_config())
    with app.app_context():
        init_auth_store()

    from .routes import main

    app.register_blueprint(main)
    return app
