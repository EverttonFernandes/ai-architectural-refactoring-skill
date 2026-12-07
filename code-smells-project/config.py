import os
from pathlib import Path


def configure(app):
    app.config.from_mapping(
        DATABASE=os.environ.get("LOJA_DATABASE", str(Path.cwd() / "loja.db")),
        SECRET_KEY=os.environ.get("LOJA_SECRET_KEY"),
        HOST=os.environ.get("LOJA_HOST", "127.0.0.1"),
        PORT=int(os.environ.get("LOJA_PORT", "5000")),
    )
