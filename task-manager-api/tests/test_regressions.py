from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
import os
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import Mock, patch

from click.testing import CliRunner
from sqlalchemy import event

from app import create_app
from database import db
from models.category import Category
from models.task import Task
from models.user import User
from seed import main as seed_command
from services.notification_service import NotificationService


PASSWORD = "senha-sintetica"
SECRET = "chave-sintetica-de-teste-com-mais-de-32-caracteres"


def headers(token):
    return {"Authorization": f"Bearer {token}"}


class TaskManagerTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "test.db"
        self.app = create_app({"SQLALCHEMY_DATABASE_URI": f"sqlite:///{self.path}", "SECRET_KEY": SECRET})
        self.client = self.app.test_client()
        with self.app.app_context():
            db.create_all()
            users = [User(name=name, email=f"{name}@example.invalid", role=role)
                     for name, role in (("admin", "admin"), ("owner", "user"), ("manager", "manager"))]
            for user in users:
                user.set_password(PASSWORD)
            db.session.add_all(users)
            db.session.commit()
            self.admin, self.owner, self.manager = [user.id for user in users]
        self.admin_token = self.login("admin")
        self.owner_token = self.login("owner")
        self.manager_token = self.login("manager")

    def login(self, name, password=PASSWORD):
        result = self.client.post("/login", json={"email": f"{name}@example.invalid", "password": password})
        self.assertEqual(result.status_code, 200)
        return result.json["token"]

    def tasks(self):
        with self.app.app_context():
            return [(task.id, task.user_id) for task in db.session.scalars(db.select(Task).order_by(Task.id))]

    def new_task(self, auth, **values):
        response = self.client.post("/tasks", json={"title": "Tarefa sintética", **values}, headers=headers(auth))
        self.assertEqual(response.status_code, 201)
        return response.json["id"]

    def test_anonymous_and_cross_owner_reads_are_scoped(self):
        task = self.new_task(self.owner_token)
        self.assertEqual(self.client.get("/tasks").status_code, 401)
        self.assertEqual(self.client.get("/tasks", headers=headers("credencial-desconhecida")).status_code, 401)
        for route in (f"/tasks/{task}", f"/users/{self.owner}", f"/users/{self.owner}/tasks", f"/reports/user/{self.owner}"):
            self.assertEqual(self.client.get(route, headers=headers(self.manager_token)).status_code, 404)
            self.assertEqual(self.client.get(route, headers=headers(self.owner_token)).status_code, 200)
            self.assertEqual(self.client.get(route, headers=headers(self.admin_token)).status_code, 200)
        for route in ("/users", "/reports/summary"):
            self.assertEqual(self.client.get(route, headers=headers(self.manager_token)).status_code, 403)
        self.assertEqual(self.client.get("/tasks/stats", headers=headers(self.manager_token)).json["total"], 0)
        self.assertEqual(self.client.get(f"/tasks/search?user_id={self.owner}", headers=headers(self.manager_token)).json, [])

    def test_transfer_and_mutations_require_current_permissions(self):
        task = self.new_task(self.owner_token)
        path = f"/tasks/{task}"
        self.assertEqual(self.client.put(path, json={"user_id": self.manager}, headers=headers(self.owner_token)).status_code, 403)
        self.assertEqual(self.client.put(path, json={"user_id": None}, headers=headers(self.owner_token)).status_code, 403)
        self.assertEqual(self.client.delete(path, headers=headers(self.manager_token)).status_code, 404)
        self.assertEqual(self.client.put(f"/users/{self.owner}", json={"role": "admin"}, headers=headers(self.owner_token)).status_code, 403)
        self.assertEqual(self.client.delete(f"/users/{self.owner}", headers=headers(self.owner_token)).status_code, 403)
        self.assertEqual(self.client.post("/categories", json={"name": "Não permitida"}, headers=headers(self.manager_token)).status_code, 403)
        self.assertEqual(self.tasks(), [(task, self.owner)])
        self.assertEqual(self.client.put(path, json={"user_id": self.manager}, headers=headers(self.admin_token)).status_code, 200)
        self.assertEqual(self.client.get(path, headers=headers(self.owner_token)).status_code, 404)
        self.assertEqual(self.client.get(path, headers=headers(self.manager_token)).status_code, 200)
        orphan = self.new_task(self.admin_token, user_id=None)
        self.assertEqual(self.client.get(f"/tasks/{orphan}", headers=headers(self.owner_token)).status_code, 404)

    def test_identity_uses_current_active_state_and_role(self):
        admin = headers(self.admin_token)
        owner = headers(self.owner_token)
        self.assertEqual(self.client.put(f"/users/{self.owner}", json={"active": False}, headers=admin).status_code, 200)
        self.assertEqual(self.client.get("/tasks", headers=owner).status_code, 403)
        denied = self.client.post("/login", json={"email": "owner@example.invalid", "password": PASSWORD})
        self.assertEqual(denied.status_code, 403)
        self.assertEqual(self.client.put(f"/users/{self.owner}", json={"active": True, "role": "admin"}, headers=admin).status_code, 200)
        self.assertEqual(self.client.get("/reports/summary", headers=owner).status_code, 200)
        self.assertEqual(self.client.put(f"/users/{self.owner}", json={"role": "user"}, headers=admin).status_code, 200)
        self.assertEqual(self.client.get("/reports/summary", headers=owner).status_code, 403)

    def test_password_reset_keeps_id_and_invalidates_prior_tokens(self):
        with self.app.app_context():
            manager = db.session.get(User, self.manager)
            manager.password = "f" * 32  # Synthetic legacy-format stored value.
            db.session.commit()
        legacy_login = self.client.post("/login", json={"email": "manager@example.invalid", "password": PASSWORD})
        self.assertEqual(legacy_login.status_code, 401)
        runner = self.app.test_cli_runner()
        result = runner.invoke(args=["reset-password", "--email", "manager@example.invalid"],
                               input="nova-senha-sintetica\nnova-senha-sintetica\n")
        self.assertEqual(result.exit_code, 0)
        token = self.login("manager", "nova-senha-sintetica")
        self.assertEqual(self.client.get("/tasks", headers=headers(self.manager_token)).status_code, 401)
        self.assertEqual(self.client.get(f"/users/{self.manager}", headers=headers(token)).json["role"], "manager")
        with self.app.app_context():
            self.assertTrue(db.session.get(User, self.manager).password.startswith("scrypt:"))

    def test_token_expires_and_signing_without_configuration_fails_closed(self):
        with patch("itsdangerous.timed.TimestampSigner.get_timestamp", return_value=10):
            token = self.login("owner")
        with patch("itsdangerous.timed.TimestampSigner.get_timestamp", return_value=3611):
            self.assertEqual(self.client.get("/tasks", headers=headers(token)).status_code, 401)
        self.app.secret_key = None
        response = self.client.post("/login", json={"email": "owner@example.invalid", "password": PASSWORD})
        self.assertEqual(response.status_code, 503)
        self.assertEqual(self.client.get("/tasks", headers=headers(self.owner_token)).status_code, 401)

    def test_safe_user_projections_and_public_signup(self):
        data = {"name":"Pessoa Nova","email":"new@example.invalid","password":PASSWORD}
        rejected = self.client.post("/users", json={**data,"role":"admin"})
        self.assertEqual(rejected.status_code, 403)
        created = self.client.post("/users", json=data)
        self.assertEqual(created.status_code, 201)
        self.assertEqual(created.json["role"], "user")
        uid = created.json["id"]
        token = self.login("new")
        detail = self.client.get(f"/users/{uid}", headers=headers(token))
        update = self.client.put(f"/users/{uid}", json={"name":"Novo nome"}, headers=headers(token))
        signed = self.client.post("/login", json={"email":"new@example.invalid","password":PASSWORD})
        with self.app.app_context():
            stored = db.session.get(User, uid).password
            self.assertTrue(stored.startswith("scrypt:"))
            self.assertNotEqual(stored, db.session.get(User, self.owner).password)
        for response in (created, detail, update, signed):
            self.assertNotIn(stored, response.get_data(as_text=True))
            self.assertNotIn('"password"', response.get_data(as_text=True))

    def test_public_categories_hide_task_count_and_authenticated_scope_counts(self):
        with self.app.app_context():
            category = Category(name="Exemplo")
            db.session.add(category)
            db.session.commit()
            category_id = category.id
        self.new_task(self.owner_token, category_id=category_id)
        self.new_task(self.manager_token, category_id=category_id)
        self.assertNotIn("task_count", self.client.get("/categories").json[0])
        for token,total in ((self.owner_token,1),(self.manager_token,1),(self.admin_token,2)):
            self.assertEqual(self.client.get("/categories", headers=headers(token)).json[0]["task_count"], total)

    def test_validation_and_atomic_rollback(self):
        token = headers(self.owner_token)
        task = self.new_task(self.owner_token)
        for invalid in ([], {"title": 8}, {"title": "Teste", "priority": True},
                        {"title": "Teste", "tags": [12]}, {"title": "Teste", "due_date": []}):
            self.assertEqual(self.client.post("/tasks", json=invalid, headers=token).status_code, 400)
        self.assertEqual(self.client.get("/tasks/search?priority=invalid", headers=token).status_code, 400)
        self.assertEqual(self.client.put("/tasks/9999", data="{", content_type="application/json", headers=token).status_code, 404)
        with self.app.app_context():
            db.session.execute(db.text("""
                CREATE TRIGGER teste_abortar_tarefa BEFORE UPDATE ON tasks
                BEGIN SELECT RAISE(ABORT, 'marcador-simulacao'); END
            """))
            db.session.commit()
        with self.assertLogs(self.app.logger, level="ERROR") as logs:
            result = self.client.put(f"/tasks/{task}", json={"title":"Novo título"},headers=token)
        self.assertEqual(result.status_code, 500)
        self.assertEqual(result.json, {"error":"Erro interno"})
        self.assertEqual(logs.records[0].getMessage(), "Falha interna na API de tarefas")
        self.assertEqual(self.client.get(f"/tasks/{task}",headers=token).json["title"],"Tarefa sintética")

    def test_concurrent_transfer_and_update_preserve_ownership(self):
        task = self.new_task(self.owner_token)
        def action(token, payload):
            with self.app.test_client() as client:
                return client.put(f"/tasks/{task}", json=payload, headers=headers(token)).status_code
        with ThreadPoolExecutor(max_workers=2) as executor:
            move = executor.submit(action, self.admin_token, {"user_id": self.manager})
            update = executor.submit(action, self.owner_token, {"title": "Alteração concorrente"})
            self.assertEqual(move.result(), 200)
            self.assertIn(update.result(), (200, 404))
        after = self.client.get(f"/tasks/{task}", headers=headers(self.manager_token))
        self.assertEqual(after.json["user_id"], self.manager)
        self.assertEqual(self.client.put(f"/tasks/{task}", json={"title": "Depois da transferência"},
                                         headers=headers(self.owner_token)).status_code, 404)

    def test_overdue_model_keeps_boundary_and_status_rules(self):
        now = datetime(2026, 1, 1)
        for due,status,is_overdue in (
            (None,"pending",False),(now,"pending",False),(now-timedelta(seconds=1),"pending",True),
            (now-timedelta(days=1),"done",False),(now-timedelta(days=1),"cancelled",False),
        ):
            self.assertIs(Task(due_date=due,status=status).is_overdue(now),is_overdue)

    def test_collection_query_count_does_not_grow_with_rows(self):
        routes = ["/tasks", "/users", "/reports/summary", "/categories"]
        with self.app.app_context():
            engine = db.engine
        def probe():
            counts = []
            for route in routes:
                queries = []
                def collect(_connection, _cursor, statement, _parameters, _context, _many):
                    if statement.lstrip().upper().startswith("SELECT"):
                        queries.append(statement)
                event.listen(engine,"before_cursor_execute",collect)
                try:
                    self.assertEqual(self.client.get(route, headers=headers(self.admin_token)).status_code, 200)
                finally:
                    event.remove(engine,"before_cursor_execute",collect)
                counts.append(len(queries))
            return counts
        before = probe()
        with self.app.app_context():
            for index in range(12):
                user = User(name=f"Fixture {index}",email=f"fixture{index}@example.invalid",password="disabled")
                category = Category(name=f"Categoria {index}")
                db.session.add(Task(title=f"Tarefa {index}",user=user,category=category))
            db.session.commit()
        self.assertEqual(probe(), before)
        self.assertEqual(before, [2,2,4,2])

    def test_smtp_is_opt_in_and_errors_are_sanitized(self):
        factory = Mock()
        factory.side_effect = OSError("marcador-sensivel-sintetico")
        service = NotificationService(smtp_factory=factory)
        with patch.dict(os.environ,{},clear=True):
            self.assertFalse(service.send_email("destino@example.invalid","Assunto","Corpo"))
        factory.assert_not_called()
        with patch.dict(os.environ,{"TASK_MANAGER_SMTP_HOST":"smtp.invalid",
                                   "TASK_MANAGER_SMTP_USER":"envio@example.invalid","TASK_MANAGER_SMTP_PASSWORD":"fixture"}):
            with self.assertLogs("services.notification_service", level="WARNING") as logs:
                self.assertFalse(service.send_email("destino@example.invalid","Assunto","Corpo"))
        self.assertEqual(logs.records[0].getMessage(),"Falha no envio de notificação")

    def test_seed_refuses_existing_database_and_never_partially_inserts(self):
        database = self.path.parent / "demo.db"
        runner = CliRunner()
        failed = self.path.parent / "failed.db"
        with patch("seed.Task", side_effect=RuntimeError("marcador-simulacao")):
            self.assertNotEqual(runner.invoke(seed_command, ["--database", str(failed)]).exit_code, 0)
        with sqlite3.connect(failed) as connection:
            self.assertEqual(connection.execute("SELECT COUNT(*) FROM users").fetchone()[0], 0)
            self.assertEqual(connection.execute("SELECT COUNT(*) FROM categories").fetchone()[0], 0)
        result = runner.invoke(seed_command, ["--database", str(database)])
        self.assertEqual(result.exit_code, 0)
        first = database.read_bytes()
        self.assertNotEqual(runner.invoke(seed_command, ["--database", str(database)]).exit_code, 0)
        self.assertEqual(database.read_bytes(), first)
        with sqlite3.connect(database) as connection:
            self.assertEqual(connection.execute("SELECT COUNT(*) FROM tasks").fetchone()[0], 10)


if __name__ == "__main__":
    unittest.main()
