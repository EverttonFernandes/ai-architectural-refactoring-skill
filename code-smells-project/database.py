from contextlib import contextmanager
from pathlib import Path
import os
import sqlite3

import click
from flask import current_app, g
from flask.cli import with_appcontext
from werkzeug.security import generate_password_hash

SCHEMA_VERSION = 1
SCHEMA = (
    """
    CREATE TABLE IF NOT EXISTS produtos (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nome TEXT,
        descricao TEXT,
        preco REAL,
        estoque INTEGER,
        categoria TEXT,
        ativo INTEGER DEFAULT 1,
        criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS usuarios (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nome TEXT,
        email TEXT,
        senha TEXT,
        tipo TEXT DEFAULT 'cliente',
        admin_verificado INTEGER NOT NULL DEFAULT 0,
        criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS pedidos (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        usuario_id INTEGER,
        status TEXT DEFAULT 'pendente',
        total REAL,
        criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS itens_pedido (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        pedido_id INTEGER,
        produto_id INTEGER,
        quantidade INTEGER,
        preco_unitario REAL
    )
    """,

)
CATALOGO_INICIAL = (
    ('Notebook Gamer', 'Notebook potente para jogos', 5999.99, 10, 'informatica'),
    ('Mouse Wireless', 'Mouse sem fio ergonômico', 89.9, 50, 'informatica'),
    ('Teclado Mecânico', 'Teclado mecânico RGB', 299.9, 30, 'informatica'),
    ("Monitor 27''", 'Monitor 27 polegadas 144hz', 1899.9, 15, 'informatica'),
    ('Headset Gamer', 'Headset com microfone', 199.9, 25, 'informatica'),
    ('Cadeira Gamer', 'Cadeira ergonômica', 1299.9, 8, 'moveis'),
    ('Webcam HD', 'Webcam 1080p', 249.9, 20, 'informatica'),
    ('Hub USB', 'Hub USB 3.0 7 portas', 79.9, 40, 'informatica'),
    ('SSD 1TB', 'SSD NVMe 1TB', 449.9, 35, 'informatica'),
    ('Camiseta Dev', 'Camiseta estampa código', 59.9, 100, 'vestuario'),

)


class MigrationRequired(RuntimeError):
    pass


def connect(path):
    db = sqlite3.connect(path, isolation_level=None)
    db.row_factory = sqlite3.Row
    return db


def get_db():
    if "db" not in g:
        g.db = connect(current_app.config["DATABASE"])
    return g.db


def close_db(_error=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


@contextmanager
def transaction(db):
    db.execute("BEGIN IMMEDIATE")
    try:
        yield
        db.commit()
    except BaseException:
        db.rollback()
        raise


def has_users_table(db):
    return db.execute(
        "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'usuarios'"
    ).fetchone() is not None


def schema_version(db):
    return db.execute("PRAGMA user_version").fetchone()[0]


def init_db():
    db = get_db()
    version = schema_version(db)
    if version == SCHEMA_VERSION:
        return
    with transaction(db):
        version = schema_version(db)
        if version == SCHEMA_VERSION:
            return
        if version != 0 or has_users_table(db):
            raise MigrationRequired
        for statement in SCHEMA:
            db.execute(statement)
        db.executemany(
            "INSERT INTO produtos (nome, descricao, preco, estoque, categoria) VALUES (?, ?, ?, ?, ?)",
            CATALOGO_INICIAL,
        )
        db.execute("PRAGMA user_version = 1")


def migrate_passwords(backup):
    db = get_db()
    with transaction(db):
        version = schema_version(db)
        if version == SCHEMA_VERSION:
            return False
        if version != 0 or not has_users_table(db):
            raise click.ClickException("Banco legado compatível não encontrado.")
        source = Path(current_app.config["DATABASE"])
        if not source.is_file() or source.resolve() == backup.resolve():
            raise click.ClickException("Informe um caminho de backup distinto do banco original.")
        # Reserve the backup exclusively before SQLite writes any sensitive pages.
        try:
            fd = os.open(backup, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        except OSError:
            raise click.ClickException("Não foi possível criar o backup exclusivo.") from None
        os.close(fd)
        reader = connect(source)
        target = connect(backup)
        try:
            reader.backup(target)
        finally:
            target.close()
            reader.close()
        db.execute("PRAGMA secure_delete = ON")
        db.execute("ALTER TABLE usuarios ADD COLUMN admin_verificado INTEGER NOT NULL DEFAULT 0")
        for row in db.execute("SELECT id, senha FROM usuarios"):
            if not isinstance(row["senha"], str):
                raise click.ClickException("Existe uma senha legada inválida. Migração revertida.")
            db.execute("UPDATE usuarios SET senha = ? WHERE id = ?",
                       (generate_password_hash(row["senha"]), row["id"]))
        db.execute("PRAGMA user_version = 1")
    # In WAL mode remove old page versions where SQLite can checkpoint them.
    db.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    return True


@click.command("migrate-passwords")
@click.option("--backup", required=True, type=click.Path(path_type=Path, dir_okay=False))
@with_appcontext
def migrate_command(backup):
    migrated = migrate_passwords(backup)
    click.echo("Senhas migradas." if migrated else "Banco já migrado.")


def init_app(app):
    app.teardown_appcontext(close_db)
    app.cli.add_command(migrate_command)
