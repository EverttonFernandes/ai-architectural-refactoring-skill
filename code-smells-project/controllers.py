import math

import models

MAX_SQLITE_INTEGER = 2**63 - 1
CATEGORIES = ["informatica", "moveis", "vestuario", "geral", "eletronicos", "livros"]
ORDER_STATES = ("pendente", "aprovado", "enviado", "entregue", "cancelado")


class RequestError(ValueError):
    def __init__(self, message, status=400, *, success_flag=False):
        super().__init__(message)
        self.status = status
        self.success_flag = success_flag


def read_product(data, *, creating):
    if not data:
        raise RequestError("Dados inválidos")
    for field, label in (("nome", "Nome"), ("preco", "Preço"), ("estoque", "Estoque")):
        if field not in data:
            raise RequestError(f"{label} é obrigatório")
    nome, preco, estoque = data["nome"], data["preco"], data["estoque"]
    descricao = data.get("descricao", "")
    categoria = data.get("categoria", "geral")
    if not all(isinstance(value, str) for value in (nome, descricao, categoria)):
        raise RequestError("Nome, descrição e categoria devem ser textos")
    if type(preco) not in (float, int) or (type(preco) is int and abs(preco) > MAX_SQLITE_INTEGER) or not math.isfinite(preco):
        raise RequestError("Preço inválido")
    if type(estoque) is not int or abs(estoque) > MAX_SQLITE_INTEGER:
        raise RequestError("Estoque inválido")
    if preco < 0:
        raise RequestError("Preço não pode ser negativo")
    if estoque < 0:
        raise RequestError("Estoque não pode ser negativo")
    if creating:
        if len(nome) < 2:
            raise RequestError("Nome muito curto")
        if len(nome) > 200:
            raise RequestError("Nome muito longo")
        if categoria not in CATEGORIES:
            raise RequestError("Categoria inválida. Válidas: " + str(CATEGORIES))
    return nome, descricao, preco, estoque, categoria


def criar_produto(data):
    return models.criar_produto(*read_product(data, creating=True))


def atualizar_produto(id, data):
    if id > MAX_SQLITE_INTEGER or models.get_produto_por_id(id) is None:
        raise RequestError("Produto não encontrado", 404)
    if not models.atualizar_produto(id, *read_product(data, creating=False)):
        raise RequestError("Produto não encontrado", 404)


def deletar_produto(id):
    if id > MAX_SQLITE_INTEGER or not models.deletar_produto(id):
        raise RequestError("Produto não encontrado", 404)


def buscar_produto(id):
    produto = models.get_produto_por_id(id) if id <= MAX_SQLITE_INTEGER else None
    if produto is None:
        raise RequestError("Produto não encontrado", 404, success_flag=True)
    return produto


def buscar_usuario(id):
    usuario = models.get_usuario_por_id(id) if id <= MAX_SQLITE_INTEGER else None
    if usuario is None:
        raise RequestError("Usuário não encontrado", 404)
    return usuario


def read_price_filter(value):
    if not value:
        return None
    try:
        price = float(value)
    except ValueError:
        raise RequestError("Filtro de preço inválido") from None
    if not math.isfinite(price):
        raise RequestError("Filtro de preço inválido")
    return price


def buscar_produtos(termo, categoria, minimo, maximo):
    return models.buscar_produtos(termo, categoria, read_price_filter(minimo), read_price_filter(maximo))


def criar_usuario(data):
    if not data:
        raise RequestError("Dados inválidos")
    values = tuple(data.get(field) for field in ("nome", "email", "senha"))
    if not all(isinstance(value, str) and value for value in values):
        raise RequestError("Nome, email e senha são obrigatórios")
    return models.criar_usuario(*values)


def login(data):
    email, senha = data.get("email"), data.get("senha")
    if not all(isinstance(value, str) and value for value in (email, senha)):
        raise RequestError("Email e senha são obrigatórios")
    usuario = models.login_usuario(email, senha)
    if usuario is None:
        raise RequestError("Email ou senha inválidos", 401, success_flag=True)
    return usuario


def positive_integer(value):
    return type(value) is int and 0 < value <= MAX_SQLITE_INTEGER


def criar_pedido(data):
    if not data:
        raise RequestError("Dados inválidos")
    usuario_id = data.get("usuario_id")
    if not usuario_id:
        raise RequestError("Usuario ID é obrigatório")
    if not positive_integer(usuario_id):
        raise RequestError("Usuario ID inválido")
    itens = data.get("itens", [])
    if not itens:
        raise RequestError("Pedido deve ter pelo menos 1 item")
    if not isinstance(itens, list) or any(
        not isinstance(item, dict)
        or not positive_integer(item.get("produto_id"))
        or not positive_integer(item.get("quantidade"))
        for item in itens
    ):
        raise RequestError("Itens do pedido inválidos")
    try:
        return models.criar_pedido(usuario_id, itens)
    except models.InvalidOrder as exc:
        raise RequestError(str(exc), success_flag=True) from None


def listar_pedidos_usuario(usuario_id):
    return models.get_pedidos(usuario_id) if usuario_id <= MAX_SQLITE_INTEGER else []


def atualizar_status_pedido(pedido_id, data):
    status = data.get("status")
    if status not in ORDER_STATES:
        raise RequestError("Status inválido")
    if pedido_id <= MAX_SQLITE_INTEGER:
        models.atualizar_status_pedido(pedido_id, status)


def reset_database(email, senha):
    resultado = models.reset_database(email, senha)
    if resultado == "invalid":
        raise RequestError("Autenticação necessária", 401)
    if resultado == "forbidden":
        raise RequestError("Acesso administrativo necessário", 403)


def relatorio_vendas():
    resumo = models.resumo_vendas()
    total, faturamento = resumo["total"], resumo["faturamento"]
    desconto = 0
    if faturamento > 10000:
        desconto = faturamento * 0.1
    elif faturamento > 5000:
        desconto = faturamento * 0.05
    elif faturamento > 1000:
        desconto = faturamento * 0.02
    return {
        "total_pedidos": total,
        "faturamento_bruto": round(faturamento, 2),
        "desconto_aplicavel": round(desconto, 2),
        "faturamento_liquido": round(faturamento - desconto, 2),
        "pedidos_pendentes": resumo["pendentes"],
        "pedidos_aprovados": resumo["aprovados"],
        "pedidos_cancelados": resumo["cancelados"],
        "ticket_medio": round(faturamento / total, 2) if total else 0,
    }
