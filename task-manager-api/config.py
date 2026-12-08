import os


def configure(app):
    app.config.from_mapping(
        SQLALCHEMY_DATABASE_URI=os.environ.get("TASK_MANAGER_DATABASE", "sqlite:///tasks.db"),
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
        SECRET_KEY=os.environ.get("TASK_MANAGER_SECRET_KEY"),
        AUTH_MAX_AGE=3600,
        HOST=os.environ.get("TASK_MANAGER_HOST", "127.0.0.1"),
        PORT=int(os.environ.get("TASK_MANAGER_PORT", "5000")),
    )
