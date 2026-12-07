from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import base64
import os
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

from app import create_app
from database import SCHEMA, get_db
from werkzeug.security import check_password_hash


def basic(email, password):
    value = base64.b64encode(f"{email}:{password}".encode()).decode()
    return {"Authorization": f"Basic {value}"}


class ApiRegressionTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.database = self.root / "loja.db"
        self.app = create_app({"DATABASE": str(self.database), "TESTING": True})
        self.client = self.app.test_client()
        self.assertEqual(self.client.get("/health").status_code, 200)
        self.user = {"nome": "Pessoa D'Ávila", "email": "pessoa@example.invalid", "senha": "fixture-sintetica"}
        result = self.client.post("/usuarios", json=self.user)
        self.assertEqual(result.status_code, 201)
        self.user_id = result.json["dados"]["id"]

    def test_password_and_hash_stay_out_of_public_responses(self):
        self.assertFalse(self.app.debug)
        self.assertIsNone(self.app.secret_key)
        with self.app.app_context():
            stored = get_db().execute("SELECT senha FROM usuarios").fetchone()["senha"]
        self.assertNotEqual(stored, self.user["senha"])
        self.assertTrue(check_password_hash(stored, self.user["senha"]))
        self.assertTrue(stored.startswith("scrypt:"))
        for url in ("/usuarios", f"/usuarios/{self.user_id}", "/health"):
            response = self.client.get(url).get_data(as_text=True)
            self.assertNotIn(stored, response)
            self.assertNotIn(self.user["senha"], response)
            self.assertNotIn('"senha"', response)
        login = self.client.post("/login", json=self.user)
        self.assertEqual(login.status_code, 200)
        self.assertEqual(login.json["dados"]["nome"], self.user["nome"])
        self.assertEqual(self.client.post("/login", json={**self.user, "senha": "incorreta"}).status_code, 401)

    def test_privileged_reset_and_retired_query(self):
        path = "/admin/reset-db"
        self.assertEqual(self.client.post(path).status_code, 401)
        self.assertEqual(self.client.post(path, headers=basic(self.user["email"], "incorreta")).status_code, 401)
        self.assertEqual(self.client.post(path, headers=basic(self.user["email"], self.user["senha"])).status_code, 403)
        self.assertEqual(self.client.post("/admin/query", json={}).status_code, 410)
        self.assertEqual(self.client.get("/health").json["counts"]["usuarios"], 1)
        email = "admin@example.invalid"
        result = self.app.test_cli_runner().invoke(
            args=["provision-admin", "--nome", "Admin", "--email", email],
            input="segredo-sintetico\nsegredo-sintetico\n",
        )
        self.assertEqual(result.exit_code, 0)
        headers = basic(email, "segredo-sintetico")
        off_origin = self.client.post(path, headers={**headers, "Origin": "https://other.example.invalid"})
        self.assertEqual(off_origin.status_code, 403)
        self.assertEqual(self.client.get("/health").json["counts"]["usuarios"], 2)
        self.assertEqual(self.client.post(path, headers=headers).status_code, 200)
        self.assertEqual(self.client.get("/health").json["counts"], {"usuarios": 0, "produtos": 0, "pedidos": 0})

    def test_plain_text_with_quotes_and_typed_errors(self):
        product = {"nome": "Livro d'água", "preco": 12.5, "estoque": 3}
        result = self.client.post("/produtos", json=product)
        self.assertEqual(result.status_code, 201)
        found = self.client.get("/produtos/busca", query_string={"q": "d'água", "preco_min": "12", "preco_max": "13"})
        self.assertEqual(found.json["total"], 1)
        self.assertEqual(found.json["dados"][0]["nome"], product["nome"])
        for body in ([product], {**product, "preco": True}, {**product, "estoque": 1.5}):
            self.assertEqual(self.client.post("/produtos", json=body).status_code, 400)
        self.assertEqual(self.client.get("/produtos/busca?preco_min=NaN").status_code, 400)
        self.assertEqual(self.client.post("/produtos", data="{", content_type="application/json").status_code, 400)
        self.assertEqual(self.client.post("/produtos", data="texto").status_code, 415)

    def test_internal_failure_never_logs_or_returns_input(self):
        with patch("models.get_todos_produtos", side_effect=RuntimeError("marcador-sensivel-sintetico")):
            with self.assertLogs(self.app.logger, "ERROR") as records:
                result = self.client.get("/produtos")
        self.assertEqual(result.status_code, 500)
        self.assertEqual(result.json, {"erro": "Erro interno"})
        self.assertEqual(records.records[0].getMessage(), "Falha interna na API")
        self.assertIsNone(records.records[0].exc_info)

    def create_order(self, *quantities, product_id=1, client=None):
        return (client or self.client).post(
            "/pedidos",
            json={"usuario_id": self.user_id, "itens": [
                {"produto_id": product_id, "quantidade": quantity} for quantity in quantities
            ]},
        )

    def test_order_rejection_and_rollback_leave_stock_unchanged(self):
        self.assertEqual(self.create_order(6, 5).status_code, 400)
        for quantity in (0, -1, True, 1.5):
            self.assertEqual(self.create_order(quantity).status_code, 400)
        with self.app.app_context():
            get_db().execute("""
                CREATE TRIGGER teste_interromper_estoque BEFORE UPDATE OF estoque ON produtos
                BEGIN SELECT RAISE(ABORT, 'falha sintética'); END
            """)
        with self.assertLogs(self.app.logger, "ERROR"):
            self.assertEqual(self.create_order(1).status_code, 500)
        with self.app.app_context():
            db = get_db()
            self.assertEqual(db.execute("SELECT COUNT(*) FROM itens_pedido").fetchone()[0], 0)
        self.assertEqual(self.client.get("/pedidos").json["dados"], [])
        self.assertEqual(self.client.get("/produtos/1").json["dados"]["estoque"], 10)

    def test_concurrent_orders_cannot_oversell(self):
        def purchase(_):
            with self.app.test_client() as client:
                return self.create_order(7, client=client).status_code
        with ThreadPoolExecutor(max_workers=2) as executor:
            codes = list(executor.map(purchase, range(2)))
        self.assertEqual(sorted(codes), [201, 400])
        self.assertEqual(self.client.get("/produtos/1").json["dados"]["estoque"], 3)
        self.assertEqual(len(self.client.get("/pedidos").json["dados"]), 1)

    def test_order_list_uses_one_query_and_connections_do_not_leak(self):
        self.assertEqual(self.create_order(1, 1).status_code, 201)
        self.assertEqual(self.create_order(1).status_code, 201)
        import models
        with self.app.app_context():
            first = get_db()
            trace = []
            first.set_trace_callback(trace.append)
            orders = models.get_pedidos(self.user_id)
            self.assertEqual(len(trace), 1)
            self.assertEqual([len(order["itens"]) for order in orders], [2, 1])
        with self.assertRaises(sqlite3.ProgrammingError):
            first.execute("SELECT 1")
        with self.app.app_context():
            self.assertIsNot(first, get_db())

    def create_legacy_app(self, invalid_password=False):
        path = self.root / "legado.db"
        with sqlite3.connect(path) as db:
            for statement in SCHEMA:
                db.execute(statement.replace("        admin_verificado INTEGER NOT NULL DEFAULT 0,\n", ""))
            db.execute("INSERT INTO produtos (id, nome, estoque, preco) VALUES (10, 'Item legado', 4, 3)")
            db.execute("INSERT INTO pedidos (id, usuario_id, total) VALUES (12, 5, 3)")
            db.execute("INSERT INTO itens_pedido (pedido_id, produto_id, quantidade) VALUES (12, 10, 1)")
            db.executemany(
                "INSERT INTO usuarios (id, nome, email, senha, tipo) VALUES (?, ?, ?, ?, ?)",
                [(5, "Cliente", "legado@example.invalid", "senha-legada-sintetica", "cliente"),
                 (7, "Admin", "admin@example.invalid", None if invalid_password else "senha-antiga", "admin")],
            )
        return path, create_app({"DATABASE": str(path), "TESTING": True})

    def test_migration_creates_private_backup_and_requires_admin_rotation(self):
        path, app = self.create_legacy_app()
        backup = self.root / "backup.db"
        cli = app.test_cli_runner()
        client = app.test_client()
        self.assertEqual(client.post("/login", json={}).status_code, 503)
        result = cli.invoke(args=["migrate-passwords", "--backup", str(backup)])
        self.assertEqual(result.exit_code, 0)
        self.assertEqual(os.stat(backup).st_mode & 0o777, 0o600)
        with sqlite3.connect(backup) as db:
            self.assertEqual(db.execute("PRAGMA user_version").fetchone()[0], 0)
            self.assertEqual(db.execute("SELECT senha FROM usuarios WHERE id = 5").fetchone()[0], "senha-legada-sintetica")
        with sqlite3.connect(path) as db:
            self.assertEqual(db.execute("PRAGMA user_version").fetchone()[0], 1)
            before = db.execute("SELECT id, senha, tipo FROM usuarios ORDER BY id").fetchall()
        self.assertEqual([(row[0], row[2]) for row in before], [(5, "cliente"), (7, "admin")])
        self.assertTrue(check_password_hash(before[0][1], "senha-legada-sintetica"))
        self.assertEqual(cli.invoke(args=["migrate-passwords", "--backup", str(backup)]).exit_code, 0)
        with sqlite3.connect(path) as db:
            self.assertEqual(db.execute("SELECT id, senha, tipo FROM usuarios ORDER BY id").fetchall(), before)
        auth = {"email": "legado@example.invalid", "senha": "senha-legada-sintetica"}
        self.assertEqual(client.post("/login", json=auth).json["dados"]["id"], 5)
        self.assertEqual(client.get("/produtos/10").json["dados"]["estoque"], 4)
        self.assertEqual(client.get("/pedidos/usuario/5").json["dados"][0]["itens"][0]["produto_id"], 10)
        self.assertNotIn(b"senha-legada-sintetica", path.read_bytes())
        old_auth = basic("admin@example.invalid", "senha-antiga")
        self.assertEqual(client.post("/admin/reset-db", headers=old_auth).status_code, 403)
        reused = cli.invoke(args=["provision-admin", "--nome", "Admin", "--email", "admin@example.invalid"],
                            input="senha-antiga\nsenha-antiga\n")
        self.assertNotEqual(reused.exit_code, 0)
        rotated = cli.invoke(args=["provision-admin", "--nome", "Admin", "--email", "admin@example.invalid"],
                             input="senha-nova\nsenha-nova\n")
        self.assertEqual(rotated.exit_code, 0)
        self.assertEqual(client.post("/admin/reset-db", headers=old_auth).status_code, 401)
        with sqlite3.connect(path) as db:
            self.assertEqual(db.execute("SELECT tipo, admin_verificado FROM usuarios WHERE id = 7").fetchone(), ("admin", 1))

    def test_migration_failure_rolls_back_the_original(self):
        path, app = self.create_legacy_app(invalid_password=True)
        result = app.test_cli_runner().invoke(args=["migrate-passwords", "--backup", str(self.root / "backup.db")])
        self.assertNotEqual(result.exit_code, 0)
        with sqlite3.connect(path) as db:
            self.assertEqual(db.execute("PRAGMA user_version").fetchone()[0], 0)
            self.assertEqual(db.execute("SELECT senha FROM usuarios WHERE id = 5").fetchone()[0], "senha-legada-sintetica")


if __name__ == "__main__":
    unittest.main()
