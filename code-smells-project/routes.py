from flask import Blueprint, current_app, jsonify, request
from werkzeug.exceptions import BadRequest, HTTPException, UnsupportedMediaType

import controllers
import models
from database import MigrationRequired, init_db

api = Blueprint("api", __name__)


def body():
    dados = request.get_json()
    if dados is None:
        return {}
    if not isinstance(dados, dict):
        raise controllers.RequestError("Dados inválidos")
    return dados


def success(data):
    return jsonify(dados=data, sucesso=True)


@api.before_request
def prepare_database():
    if request.endpoint not in ("api.index", "api.executar_query"):
        init_db()


@api.errorhandler(controllers.RequestError)
def invalid_request(error):
    payload = {"erro": str(error)}
    if error.status == 401 and request.endpoint == "api.reset_database":
        return jsonify(payload), 401, {"WWW-Authenticate": 'Basic realm="administracao"'}
    if error.success_flag:
        payload["sucesso"] = False
    return jsonify(payload), error.status


@api.errorhandler(BadRequest)
def invalid_json(_error):
    return jsonify(erro="Dados inválidos"), 400


@api.errorhandler(UnsupportedMediaType)
def invalid_media_type(_error):
    return jsonify(erro="Conteúdo JSON obrigatório"), 415


@api.errorhandler(MigrationRequired)
def migration_required(_error):
    return jsonify(erro="Migração local de senhas necessária"), 503


@api.errorhandler(Exception)
def internal_error(error):
    if isinstance(error, HTTPException):
        return error
    current_app.logger.error("Falha interna na API")
    if request.endpoint == "api.health_check":
        return jsonify(status="erro", erro="Erro interno"), 500
    return jsonify(erro="Erro interno"), 500


@api.get("/")
def index():
    return jsonify(
        mensagem="Bem-vindo à API da Loja",
        versao="1.0.0",
        endpoints={
            "produtos": "/produtos",
            "usuarios": "/usuarios",
            "pedidos": "/pedidos",
            "login": "/login",
            "relatorios": "/relatorios/vendas",
            "health": "/health",
        },
    )


@api.get("/produtos")
def listar_produtos():
    return success(models.get_todos_produtos())


@api.get("/produtos/busca")
def buscar_produtos():
    resultados = controllers.buscar_produtos(
        request.args.get("q", ""), request.args.get("categoria"),
        request.args.get("preco_min"), request.args.get("preco_max"),
    )
    return jsonify(dados=resultados, total=len(resultados), sucesso=True)


@api.get("/produtos/<int:id>")
def buscar_produto(id):
    return success(controllers.buscar_produto(id))


@api.post("/produtos")
def criar_produto():
    id = controllers.criar_produto(body())
    return jsonify(dados={"id": id}, sucesso=True, mensagem="Produto criado"), 201


@api.put("/produtos/<int:id>")
def atualizar_produto(id):
    controllers.atualizar_produto(id, body())
    return jsonify(sucesso=True, mensagem="Produto atualizado")


@api.delete("/produtos/<int:id>")
def deletar_produto(id):
    controllers.deletar_produto(id)
    return jsonify(sucesso=True, mensagem="Produto deletado")


@api.get("/usuarios")
def listar_usuarios():
    return success(models.get_todos_usuarios())


@api.get("/usuarios/<int:id>")
def buscar_usuario(id):
    return success(controllers.buscar_usuario(id))


@api.post("/usuarios")
def criar_usuario():
    id = controllers.criar_usuario(body())
    return success({"id": id}), 201


@api.post("/login")
def login():
    return jsonify(dados=controllers.login(body()), sucesso=True, mensagem="Login OK")


@api.post("/pedidos")
def criar_pedido():
    pedido = controllers.criar_pedido(body())
    return jsonify(dados=pedido, sucesso=True, mensagem="Pedido criado com sucesso"), 201


@api.get("/pedidos")
def listar_todos_pedidos():
    return success(models.get_pedidos())


@api.get("/pedidos/usuario/<int:usuario_id>")
def listar_pedidos_usuario(usuario_id):
    return success(controllers.listar_pedidos_usuario(usuario_id))


@api.put("/pedidos/<int:pedido_id>/status")
def atualizar_status_pedido(pedido_id):
    controllers.atualizar_status_pedido(pedido_id, body())
    return jsonify(sucesso=True, mensagem="Status atualizado")


@api.get("/relatorios/vendas")
def relatorio_vendas():
    return success(controllers.relatorio_vendas())


@api.get("/health")
def health_check():
    return jsonify(status="ok", database="connected", counts=models.contagens(),
                   versao="1.0.0", ambiente="producao")


@api.post("/admin/reset-db")
def reset_database():
    origin = request.headers.get("Origin")
    if origin is not None and origin != request.host_url.rstrip("/"):
        raise controllers.RequestError("Origem não autorizada", 403)
    auth = request.authorization
    if auth is None or auth.type != "basic" or not auth.username or not auth.password:
        raise controllers.RequestError("Autenticação necessária", 401)
    controllers.reset_database(auth.username, auth.password)
    return jsonify(mensagem="Banco de dados resetado", sucesso=True)


@api.post("/admin/query")
def executar_query():
    return jsonify(erro="Operação desativada"), 410
