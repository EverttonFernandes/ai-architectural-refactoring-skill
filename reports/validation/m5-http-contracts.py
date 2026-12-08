import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

ROOT = Path(sys.argv[1]).resolve()
MODE = sys.argv[2]
BASELINE = MODE == "baseline"
assert MODE in ("baseline", "final")
TASK = "id title description status priority user_id category_id created_at updated_at due_date tags"
USER = "id name email role active created_at" + (" password" if BASELINE else "")
CATEGORY = "id name description color created_at"
SECRET = "isolated-test-signing-key-of-at-least-32-characters"
password = "synthetic-fixture-password"
checks = 0
operations = {
    "/", "/health", "/tasks", "/tasks/<int:task_id>", "/tasks/search", "/tasks/stats",
    "/users", "/users/<int:user_id>", "/users/<int:user_id>/tasks", "/login",
    "/reports/summary", "/reports/user/<int:user_id>", "/categories", "/categories/<int:cat_id>",
}

def keys(value, expected):
    assert set(value) == set(expected.split()), sorted(value)

with tempfile.TemporaryDirectory() as directory:
    app = Path(directory) / "application"
    shutil.copytree(ROOT, app, ignore=shutil.ignore_patterns("instance", ".agents", "__pycache__", ".venv"))
    env = {**os.environ, "TASK_MANAGER_SECRET_KEY": SECRET, "FLASK_DEBUG": "0"}
    cli = [sys.executable, "-B", "-m", "flask", "--app", "app"]
    probe = """from app import app
import json
print(json.dumps(sorted((r.rule,sorted(r.methods)) for r in app.url_map.iter_rules())))"""
    rules = json.loads(subprocess.check_output([sys.executable, "-B", "-c", probe], cwd=app, env=env))
    assert {path for path, _ in rules if not path.startswith("/static/")} == operations
    assert sum(len(set(methods)-{"HEAD","OPTIONS"}) for path, methods in rules if path in operations) == 22
    expected_methods = {
        "/tasks": "GET POST", "/tasks/<int:task_id>": "DELETE GET PUT",
        "/users": "GET POST", "/users/<int:user_id>": "DELETE GET PUT",
        "/categories": "GET POST", "/categories/<int:cat_id>": "DELETE PUT", "/login": "POST",
    }
    for path in operations:
        methods = {method for route, registered in rules if route == path for method in registered}
        explicit = set(expected_methods.get(path, "GET").split())
        assert set(methods) == explicit | {"OPTIONS"} | ({"HEAD"} if "GET" in explicit else set()), path
    if not BASELINE:
        boot_admin = subprocess.run([*cli, "provision-admin", "--email", "admin@example.invalid", "--name", "Admin Sintético"],
                                    cwd=app, env=env, input=f"{password}\n{password}\n", text=True,
                                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        assert boot_admin.returncode == 0, "provision-admin"
    with socket.socket() as reservation:
        reservation.bind(("127.0.0.1", 0))
        port = reservation.getsockname()[1]
    server = subprocess.Popen([*cli, "run", "--no-debugger", "--no-reload", "--host", "127.0.0.1", "--port", str(port)],
                              cwd=app, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    admin = None
    def call(method, path, status, *, data=None, token=None, fields=None):
        global checks
        headers = {"Content-Type":"application/json"}
        if token and not BASELINE:
            headers["Authorization"] = f"Bearer {token}"
        request = Request(f"http://127.0.0.1:{port}{path}", method=method, headers=headers,
                          data=None if data is None else json.dumps(data).encode())
        try:
            response = urlopen(request, timeout=5)
        except HTTPError as error:
            response = error
        with response:
            assert response.status == status, (method, path, response.status, status)
            payload = json.load(response)
            if fields:
                keys(payload, fields)
        checks += 1
        print(method, path, status, " ".join(sorted(payload)) if isinstance(payload, dict) else "array")
        return payload

    def login(email):
        output = call("POST", "/login", 200, data={"email":email,"password":password}, fields="message user token")
        keys(output["user"], USER)
        assert isinstance(output["token"], str) and output["token"]
        return output["token"]

    try:
        for _ in range(100):
            if server.poll() is not None:
                raise RuntimeError("Flask exited during entrypoint boot")
            try:
                index = call("GET", "/", 200, fields="message version")
                break
            except URLError:
                time.sleep(.05)
        else:
            raise RuntimeError("Flask unavailable")
        assert index["version"] == "1.0"
        assert call("GET", "/health", 200, fields="status timestamp")["status"] == "ok"
        if BASELINE:
            call("POST", "/users", 201, data={"name":"Admin Sintético","email":"admin@example.invalid","role":"admin","password":password}, fields=USER)
        admin = login("admin@example.invalid")
        owner_data = {"name":"Pessoa Sintética","email":"owner@example.invalid","password":password}
        owner = call("POST", "/users", 201, data=owner_data, fields=USER)["id"]
        owner_token = login(owner_data["email"])
        other_data = {"name":"Outra Pessoa","email":"other@example.invalid","password":password}
        other = call("POST", "/users", 201, data=other_data, fields=USER)["id"]
        other_token = login(other_data["email"])
        call("POST", "/users", 409, data=owner_data, fields="error")
        call("POST", "/login", 401, data={**owner_data,"password":"incorrect"}, fields="error")
        members = call("GET", "/users", 200, token=admin)
        keys(next(row for row in members if row["id"] == owner), "id name email role active created_at task_count")
        call("PUT", f"/users/{owner}", 200, data={"name":"Pessoa Atualizada"}, token=owner_token, fields=USER)
        cat = call("POST", "/categories", 201, data={"name":"Categoria Sintética"}, token=admin, fields=CATEGORY)["id"]
        call("PUT", f"/categories/{cat}", 200, data={"color":"#113355"}, token=admin, fields=CATEGORY)
        task_path = "/tasks"
        task_data = {"title":"Tarefa Sintética","user_id":owner,"category_id":cat,"tags":["a","b"],"due_date":"2001-01-01"}
        task = call("POST", task_path, 201, data=task_data, token=owner_token, fields=TASK)["id"]
        assert call("POST", task_path, 201, data={"title":"Tarefa de outra pessoa","user_id":other},
                    token=other_token, fields=TASK)["user_id"] == other
        call("POST", task_path, 400, data={"title":"x"}, token=owner_token, fields="error")
        detail = f"/tasks/{task}"
        listing = call("GET", task_path, 200, token=owner_token)
        assert len(listing) == (2 if BASELINE else 1)
        first = next(row for row in listing if row["id"] == task)
        keys(first, TASK+" overdue user_name category_name")
        assert (first["category_name"],first["user_name"],first["overdue"]) == ("Categoria Sintética","Pessoa Atualizada",True)
        assert call("GET", detail, 200, token=owner_token, fields=TASK+" overdue")["overdue"] is True
        search = call("GET", "/tasks/search?q=Sint&status=pending&priority=3", 200, token=owner_token)
        assert [row["id"] for row in search] == [task]
        keys(search[0], TASK)
        stats = call("GET", "/tasks/stats", 200, token=owner_token,
                     fields="total pending in_progress done cancelled overdue completion_rate")
        assert stats["overdue"] == 1 and stats["total"] == (2 if BASELINE else 1)
        profile = call("GET", f"/users/{owner}", 200, token=owner_token, fields=USER+" tasks")
        keys(profile["tasks"][0], TASK)
        user_tasks = call("GET", f"/users/{owner}/tasks", 200, token=owner_token)
        keys(user_tasks[0],"id title description status priority created_at due_date overdue")
        stats = call("GET", f"/reports/user/{owner}", 200, token=owner_token, fields="user statistics")
        keys(stats["user"], "id name email")
        keys(stats["statistics"], "total_tasks done pending in_progress cancelled overdue high_priority completion_rate")
        summary = call("GET", "/reports/summary", 200, token=admin,
                       fields="generated_at overview tasks_by_status tasks_by_priority overdue recent_activity user_productivity")
        assert summary["overview"] == {"total_tasks":2,"total_users":3,"total_categories":1}
        first_cat = call("GET", "/categories", 200, token=admin)[0]
        keys(first_cat,CATEGORY+" task_count")
        assert first_cat["task_count"] == 1
        if not BASELINE:
            keys(call("GET", "/categories", 200)[0],CATEGORY)
            assert call("GET", "/categories", 200, token=other_token)[0]["task_count"] == 0
            call("GET", task_path, 401, fields="error")
            call("GET", detail, 404, token=other_token, fields="error")
            call("PUT", detail, 403, token=owner_token, data={"user_id":other}, fields="error")
            call("GET", "/reports/summary", 403, token=owner_token, fields="error")
            call("POST", "/users", 403, data={**owner_data,"email":"new@example.invalid","role":"admin"}, fields="error")
            call("PUT", f"/users/{owner}", 403, token=owner_token, data={"active":False}, fields="error")
        call("DELETE", f"/categories/{cat}", 200, token=admin, fields="message")
        assert call("GET", detail, 200, token=owner_token, fields=TASK+" overdue")["category_id"] is None
        changed = call("PUT", detail, 200, data={"status":"done","due_date":None}, token=owner_token, fields=TASK)
        assert (changed["status"],changed["due_date"],changed["user_id"]) == ("done",None,owner)
        call("DELETE", detail, 200, token=owner_token, fields="message")
        call("GET", detail, 404, token=owner_token, fields="error")
        call("DELETE", f"/users/{other}", 200, token=admin, fields="message")
        assert call("GET", task_path, 200, token=admin) == []
        call("GET", f"/users/{other}", 404, token=admin, fields="error")
        print(f"{checks} HTTP observations. 22 explicit operations, real Flask boot, schemas and persisted effects confirmed ({MODE}).")
    finally:
        server.terminate()
        server.wait(timeout=5)
