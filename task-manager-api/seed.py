from datetime import timedelta
from pathlib import Path
from secrets import token_urlsafe
import os

import click
from sqlalchemy.engine import URL

from app import create_app
from database import db
from models.category import Category
from models.task import Task
from models.user import User
from utils.clock import utc_now


def seed_data(app):
    with app.app_context():
        db.create_all()
        users = []
        for index, role in enumerate(("admin", "user", "manager"), 1):
            user = User(name=f"Pessoa de demonstração {index}", email=f"demo{index}@example.invalid", role=role)
            user.set_password(token_urlsafe(32))
            users.append(user)
        u1, u2, u3 = users
        c1 = Category(name="Backend", description="Tarefas de backend", color="#3498db")
        c2 = Category(name="Frontend", description="Tarefas de frontend", color="#2ecc71")
        c3 = Category(name="DevOps", description="Tarefas de infraestrutura", color="#e74c3c")
        c4 = Category(name="Bug", description="Correção de bugs", color="#e67e22")
        db.session.add_all([*users, c1, c2, c3, c4])
        db.session.flush()
        now = utc_now()
        tasks_data = [
            {'title': 'Implementar autenticação JWT', 'description': 'Adicionar autenticação real com JWT', 'status': 'pending', 'priority': 1, 'user_id': u1.id, 'category_id': c1.id, 'due_date': now - timedelta(days=3)},
            {'title': 'Criar tela de login', 'description': 'Tela de login responsiva', 'status': 'in_progress', 'priority': 2, 'user_id': u2.id, 'category_id': c2.id, 'due_date': now + timedelta(days=5)},
            {'title': 'Configurar CI/CD', 'description': 'Pipeline com GitHub Actions', 'status': 'done', 'priority': 2, 'user_id': u3.id, 'category_id': c3.id, 'tags': 'devops,ci,github'},
            {'title': 'Corrigir bug no filtro de busca', 'description': 'Filtro não funciona com caracteres especiais', 'status': 'pending', 'priority': 1, 'user_id': u1.id, 'category_id': c4.id, 'due_date': now - timedelta(days=1)},
            {'title': 'Adicionar paginação na API', 'description': 'Endpoints retornam todos os registros', 'status': 'pending', 'priority': 3, 'user_id': u1.id, 'category_id': c1.id, 'due_date': now + timedelta(days=10)},
            {'title': 'Escrever testes unitários', 'description': 'Cobertura mínima de 80%', 'status': 'pending', 'priority': 2, 'user_id': u2.id, 'category_id': c1.id},
            {'title': 'Documentar API com Swagger', 'description': 'Gerar documentação automática', 'status': 'cancelled', 'priority': 4, 'user_id': u3.id, 'category_id': c1.id},
            {'title': 'Refatorar models', 'description': 'Melhorar organização dos models', 'status': 'in_progress', 'priority': 3, 'user_id': u2.id, 'category_id': c1.id, 'tags': 'refactor,tech-debt'},
            {'title': 'Configurar monitoramento', 'description': 'Prometheus + Grafana', 'status': 'pending', 'priority': 4, 'user_id': u3.id, 'category_id': c3.id, 'due_date': now + timedelta(days=20)},
            {'title': 'Melhorar validações de input', 'description': 'Usar marshmallow ou pydantic', 'status': 'pending', 'priority': 3, 'user_id': u1.id, 'category_id': c1.id, 'tags': 'improvement,validation'},
        ]

        db.session.add_all(Task(**data) for data in tasks_data)
        db.session.commit()


@click.command()
@click.option("--database", required=True, type=click.Path(path_type=Path, dir_okay=False))
def main(database):
    try:
        handle = os.open(database, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except OSError:
        raise click.ClickException("Use um caminho novo para o banco de demonstração.") from None
    os.close(handle)
    uri = URL.create("sqlite", database=str(database.absolute()))
    try:
        seed_data(create_app({"SQLALCHEMY_DATABASE_URI": uri}))
    except Exception:
        raise click.ClickException("Falha na carga de demonstração. Nenhum registro foi confirmado.") from None
    click.echo("Banco de demonstração criado.")


if __name__ == "__main__":
    main()
