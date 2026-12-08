import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time
import unittest
from urllib.parse import urlencode
from urllib.error import URLError
from urllib.request import Request, urlopen


class AccessLogTests(unittest.TestCase):
    def test_real_entrypoints_sanitize_authenticated_search_log(self):
        app_root = Path(__file__).resolve().parents[1]
        marker = "termo-privado-sintetico-da-busca"
        password = "senha-sintetica-do-teste-de-logs"
        for entrypoint in ("direct", "flask"):
            with self.subTest(entrypoint=entrypoint), tempfile.TemporaryDirectory() as folder:
                with socket.socket() as reservation:
                    reservation.bind(("127.0.0.1", 0))
                    port = reservation.getsockname()[1]
                env = {
                    **os.environ,
                    "FLASK_DEBUG": "0",
                    "TASK_MANAGER_DATABASE": f"sqlite:///{folder}/test.db",
                    "TASK_MANAGER_SECRET_KEY": "chave-sintetica-do-subprocesso-de-logs",
                    "TASK_MANAGER_HOST": "127.0.0.1",
                    "TASK_MANAGER_PORT": str(port),
                }
                command = [sys.executable, "-B", "app.py"]
                if entrypoint == "flask":
                    command = [sys.executable, "-B", "-m", "flask", "--app", "app", "run",
                               "--no-reload", "--no-debugger", "--host", "127.0.0.1", "--port", str(port)]
                log = Path(folder) / "server.log"
                with log.open("wb") as output:
                    with subprocess.Popen(command, cwd=app_root, env=env, stdout=output,
                                          stderr=subprocess.STDOUT) as server:
                        self.exercise_server(server, port, marker, password)
                recorded = log.read_text()
                for secret in (marker, password, "/tasks/search?", "Authorization"):
                    self.assertFalse(secret in recorded, "O log registrou material da requisição")
                self.assertIn("Resposta HTTP 200", recorded)

    def exercise_server(self, server, port, marker, password):
        root = f"http://127.0.0.1:{port}"

        def request(path, *, data=None, token=None):
            headers = {"Content-Type": "application/json"}
            if token:
                headers["Authorization"] = f"Bearer {token}"
            req = Request(root + path, headers=headers,
                          data=None if data is None else json.dumps(data).encode())
            with urlopen(req, timeout=3) as response:
                return response.status, json.load(response)

        try:
            for _ in range(80):
                if server.poll() is not None:
                    self.fail("O servidor encerrou durante o boot")
                try:
                    status, _ = request("/health")
                except URLError:
                    time.sleep(.05)
                else:
                    self.assertEqual(status, 200)
                    break
            else:
                self.fail("O servidor não respondeu no loopback")
            account = {"name": "Conta sintética", "email": "logs@example.invalid", "password": password}
            self.assertEqual(request("/users", data=account)[0], 201)
            status, credentials = request("/login", data=account)
            self.assertEqual(status, 200)
            status, payload = request("/tasks/search?" + urlencode({"q": marker}), token=credentials["token"])
            self.assertEqual(status, 200)
            self.assertEqual(payload, [])
        finally:
            if server.poll() is None:
                server.terminate()
                server.wait(timeout=5)


if __name__ == "__main__":
    unittest.main()
