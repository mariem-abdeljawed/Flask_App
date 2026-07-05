import os

from app import create_app

app = create_app()

if __name__ == "__main__":
    env_name = app.config.get("FLASK_ENV", "development")
    app.run(
        debug=env_name == "development",
        host="0.0.0.0",
        port=int(os.getenv("PORT", "5000")),
    )
