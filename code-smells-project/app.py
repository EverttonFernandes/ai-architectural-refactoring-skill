import click
from flask import Flask
from flask_cors import CORS

import config
import database
import models
from routes import api


def create_app(overrides=None):
    app = Flask(__name__)
    config.configure(app)
    if overrides is not None:
        app.config.update(overrides)
    CORS(app, resources={r"^(?!/admin(?:/|$)).*": {}})
    database.init_app(app)
    app.register_blueprint(api)

    @app.cli.command("provision-admin")
    @click.option("--nome", required=True)
    @click.option("--email", required=True)
    def provision_admin(nome, email):
        if not all((nome.strip(), email.strip())):
            raise click.ClickException("Nome e email são obrigatórios.")
        try:
            database.init_db()
        except database.MigrationRequired:
            raise click.ClickException("Execute migrate-passwords antes de provisionar o administrador.") from None
        senha = click.prompt("Senha", hide_input=True, confirmation_prompt=True)
        if not senha:
            raise click.ClickException("A senha é obrigatória.")
        problema = models.provisionar_admin(nome, email, senha)
        if problema == "senha-antiga":
            raise click.ClickException("Informe uma senha diferente da senha legada.")
        if problema == "email-indisponivel":
            raise click.ClickException("O email já está vinculado a outra conta ou não é único.")
        click.echo("Administrador provisionado.")

    return app


app = create_app()

if __name__ == "__main__":
    app.run(host=app.config["HOST"], port=app.config["PORT"], debug=False)
