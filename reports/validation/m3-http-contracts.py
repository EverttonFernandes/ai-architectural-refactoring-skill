import base64
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

root = Path(sys.argv[1]).resolve()
mode = sys.argv[2]
baseline = mode == "baseline"
observed = {}
password = "synthetic-contract-password"

with tempfile.TemporaryDirectory() as cwd:
    with socket.socket() as port_socket:
        port_socket.bind(("127.0.0.1", 0))
        port = port_socket.getsockname()[1]
    env = {**os.environ, "PYTHONPATH": str(root), "PYTHONDONTWRITEBYTECODE": "1"}
    with subprocess.Popen(
        [sys.executable, "-B", "-m", "flask", "--app", "app", "run",
         "--no-debugger", "--no-reload", "--host", "127.0.0.1", "--port", str(port)],
        cwd=cwd, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    ) as server:
        def call(name, method, path, code, keys, body=None, headers=None):
            request = Request(f"http://127.0.0.1:{port}{path}", method=method,
                              headers={"Content-Type": "application/json", **(headers or {})},
                              data=None if body is None else json.dumps(body).encode())
            try:
                response = urlopen(request, timeout=3)
            except HTTPError as exc:
                response = exc
            with response:
                data = json.load(response)
                assert response.status == code, (name, response.status, code)
            assert set(data) == set(keys.split()), (name, sorted(data), keys)
            observed[name] = {"method": method, "status": code, "keys": sorted(data)}
            return data

        try:
            for _ in range(100):
                if server.poll() is not None:
                    raise RuntimeError("Flask exited before responding")
                try:
                    data = call("index", "GET", "/", 200, "mensagem versao endpoints")
                except URLError:
                    time.sleep(0.05)
                else:
                    break
            else:
                raise RuntimeError("Flask did not respond")
            assert data["versao"] == "1.0.0" and len(data["endpoints"]) == 6
            health = "status database counts versao ambiente"
            counts = call("health", "GET", "/health", 200,
                          health + (" db_path debug secret_key" if baseline else ""))["counts"]
            assert counts == {"produtos": 10, "usuarios": 3 if baseline else 0, "pedidos": 0}
            assert len(call("produto-lista", "GET", "/produtos", 200, "dados sucesso")["dados"]) == 10
            product = {"nome": "Produto Sintético", "preco": 24.5, "estoque": 8}
            pid = call("produto-cria", "POST", "/produtos", 201, "dados sucesso mensagem", product)["dados"]["id"]
            product_path = f"/produtos/{pid}"
            product_keys = {"id", "nome", "descricao", "preco", "estoque", "categoria", "ativo", "criado_em"}
            assert set(call("produto-detalhe", "GET", product_path, 200, "dados sucesso")["dados"]) == product_keys
            search = call("produto-busca", "GET", "/produtos/busca?q=Sint&categoria=geral&preco_min=24&preco_max=25",
                          200, "dados total sucesso")
            assert search["total"] == 1 and search["dados"][0]["id"] == pid
            product["preco"] = 25
            call("produto-atualiza", "PUT", product_path, 200, "sucesso mensagem", product)
            user = {"nome": "Pessoa Sintética", "email": "contrato@example.invalid", "senha": password}
            uid = call("usuario-cria", "POST", "/usuarios", 201, "dados sucesso", user)["dados"]["id"]
            user_keys = {"id", "nome", "email", "tipo", "criado_em"} | ({"senha"} if baseline else set())
            rows = call("usuario-lista", "GET", "/usuarios", 200, "dados sucesso")["dados"]
            assert any(row["id"] == uid for row in rows) and all(set(row) == user_keys for row in rows)
            assert set(call("usuario-detalhe", "GET", f"/usuarios/{uid}", 200, "dados sucesso")["dados"]) == user_keys
            absent = call("usuario-ausente", "GET", "/usuarios/999999", 404, "erro")
            assert absent == {"erro": "Usuário não encontrado"}
            login = call("login", "POST", "/login", 200, "dados sucesso mensagem", user)
            assert login["dados"] == {"id": uid, "nome": user["nome"], "email": user["email"], "tipo": "cliente"}
            order = {"usuario_id": uid, "itens": [{"produto_id": pid, "quantidade": 2}, {"produto_id": pid, "quantidade": 1}]}
            result = call("pedido-cria", "POST", "/pedidos", 201, "dados sucesso mensagem", order)["dados"]
            assert set(result) == {"pedido_id", "total"} and result["total"] == 75
            oid = result["pedido_id"]
            orders = call("pedido-lista", "GET", "/pedidos", 200, "dados sucesso")["dados"]
            assert len(orders) == 1
            assert set(orders[0]) == {"id", "usuario_id", "status", "total", "criado_em", "itens"}
            assert [item["quantidade"] for item in orders[0]["itens"]] == [2, 1]
            assert set(orders[0]["itens"][0]) == {"produto_id", "produto_nome", "quantidade", "preco_unitario"}
            assert call("pedido-usuario", "GET", f"/pedidos/usuario/{uid}", 200, "dados sucesso")["dados"] == orders
            call("pedido-status", "PUT", f"/pedidos/{oid}/status", 200, "sucesso mensagem", {"status": "aprovado"})
            report = call("vendas", "GET", "/relatorios/vendas", 200, "dados sucesso")["dados"]
            assert report == {"total_pedidos": 1, "faturamento_bruto": 75, "desconto_aplicavel": 0,
                              "faturamento_liquido": 75, "pedidos_pendentes": 0, "pedidos_aprovados": 1,
                              "pedidos_cancelados": 0, "ticket_medio": 75}
            assert call("estoque", "GET", product_path, 200, "dados sucesso")["dados"]["estoque"] == 5
            call("produto-exclui", "DELETE", product_path, 200, "sucesso mensagem")
            assert call("pedido-sem-produto", "GET", "/pedidos", 200, "dados sucesso")["dados"][0]["itens"][0]["produto_nome"] == "Desconhecido"
            call("produto-ausente", "GET", product_path, 404, "erro sucesso")
            if baseline:
                call("consulta-admin", "POST", "/admin/query", 200, "dados sucesso", {"sql": "SELECT 1 AS ok"})
                call("reset", "POST", "/admin/reset-db", 200, "mensagem sucesso", {})
            else:
                call("consulta-admin", "POST", "/admin/query", 410, "erro", {})
                call("reset-anonimo", "POST", "/admin/reset-db", 401, "erro", {})
                auth = base64.b64encode(f"{user['email']}:{password}".encode()).decode()
                call("reset-cliente", "POST", "/admin/reset-db", 403, "erro", {}, {"Authorization": f"Basic {auth}"})
                with open(os.devnull, "wb") as silent:
                    result = subprocess.run(
                        [sys.executable, "-B", "-m", "flask", "--app", "app", "provision-admin",
                         "--nome", "Admin Sintético", "--email", "admin@example.invalid"],
                        input=f"{password}\n{password}\n", text=True, cwd=cwd, env=env, stdout=silent, stderr=silent)
                    assert result.returncode == 0
                admin = base64.b64encode(f"admin@example.invalid:{password}".encode()).decode()
                call("reset", "POST", "/admin/reset-db", 200, "mensagem sucesso", {}, {"Authorization": f"Basic {admin}"})
            assert call("reset-efeito", "GET", "/health", 200,
                        health + (" db_path debug secret_key" if baseline else ""))["counts"] == {
                            "produtos": 0, "usuarios": 0, "pedidos": 0}
        finally:
            server.terminate()

print(json.dumps(observed, ensure_ascii=False, indent=2))
