from datetime import datetime
from threading import Lock

import click
from flask import Flask, jsonify, request
from flask_cors import CORS
from werkzeug.exceptions import HTTPException

from config import configure
from controllers.users import find_email, set_address, set_password
from database import db
from models.user import User
from routes.report_routes import report_bp
from routes.task_routes import task_bp
from routes.user_routes import user_bp
from utils.access_log import configure_access_logs
from utils.validation import RequestError


def create_app(overrides=None):
    app = Flask(__name__)
    configure(app)
    if overrides is not None:
        app.config.update(overrides)
    configure_access_logs()
    CORS(app)
    db.init_app(app)
    for blueprint in (task_bp, user_bp, report_bp):
        app.register_blueprint(blueprint)

    schema_lock = Lock()
    schema_ready = False

    def initialize_schema():
        nonlocal schema_ready
        if not schema_ready:
            with schema_lock:
                if not schema_ready:
                    db.create_all()
                    schema_ready = True

    @app.before_request
    def prepare_database():
        if request.endpoint in (None, "static", "index", "health") or request.method == "OPTIONS":
            return
        initialize_schema()
        # Prevent an ownership or role update from racing an authorized write.
        if request.method in ("POST", "PUT", "DELETE") and request.endpoint != "users.login":
            connection = db.session.connection()
            if connection.dialect.name == "sqlite":
                connection.exec_driver_sql("BEGIN IMMEDIATE")

    @app.errorhandler(RequestError)
    def request_error(error):
        db.session.rollback()
        result = jsonify(error=str(error))
        if error.status == 401 and request.endpoint != "users.login":
            result.headers["WWW-Authenticate"] = "Bearer"
        return result, error.status

    @app.errorhandler(Exception)
    def internal_error(error):
        db.session.rollback()
        if isinstance(error, HTTPException):
            if error.code == 400:
                return jsonify(error="Dados inválidos"), 400
            if error.code == 415:
                return jsonify(error="Conteúdo JSON obrigatório"), 415
            return error
        app.logger.error("Falha interna na API de tarefas")
        return jsonify(error="Erro interno"), 500

    @app.get("/health")
    def health():
        return {"status": "ok", "timestamp": str(datetime.now())}

    @app.get("/")
    def index():
        return {"message": "Task Manager API", "version": "1.0"}

    @app.cli.command("provision-admin")
    @click.option("--email", required=True)
    @click.option("--name", required=True)
    def provision_admin(email, name):
        initialize_schema()
        if find_email(email) is not None:
            raise click.ClickException("Já existe uma conta com esse email. Use reset-password para redefinir a credencial.")
        password = click.prompt("Nova senha", hide_input=True, confirmation_prompt=True)
        user = User(name=name, role="admin")
        try:
            set_address(user, email)
            set_password(user, password)
        except RequestError as error:
            raise click.ClickException(str(error)) from None
        db.session.add(user)
        db.session.commit()
        click.echo("Administrador provisionado.")

    @app.cli.command("reset-password")
    @click.option("--email", required=True)
    def reset_password(email):
        initialize_schema()
        user = find_email(email)
        if user is None:
            raise click.ClickException("Usuário não encontrado.")
        password = click.prompt("Nova senha", hide_input=True, confirmation_prompt=True)
        try:
            set_password(user, password)
        except RequestError as error:
            raise click.ClickException(str(error)) from None
        db.session.commit()
        click.echo("Senha redefinida.")

    return app


app = create_app()

if __name__ == "__main__":
    app.run(host=app.config["HOST"], port=app.config["PORT"], debug=False)
