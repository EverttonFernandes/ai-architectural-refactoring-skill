from collections import Counter
import math

from werkzeug.security import check_password_hash, generate_password_hash

from database import get_db, transaction

PRODUCT_FIELDS = "id, nome, descricao, preco, estoque, categoria, ativo, criado_em"
USER_FIELDS = "id, nome, email, tipo, criado_em"


class InvalidOrder(ValueError):
    pass


def get_todos_produtos():
    return [dict(row) for row in get_db().execute("SELECT " + PRODUCT_FIELDS + " FROM produtos ORDER BY id")]


def get_produto_por_id(id):
    row = get_db().execute("SELECT " + PRODUCT_FIELDS + " FROM produtos WHERE id = ?", (id,)).fetchone()
    return dict(row) if row is not None else None


def criar_produto(nome, descricao, preco, estoque, categoria):
    return get_db().execute(
        "INSERT INTO produtos (nome, descricao, preco, estoque, categoria) VALUES (?, ?, ?, ?, ?)",
        (nome, descricao, preco, estoque, categoria),
    ).lastrowid


def atualizar_produto(id, nome, descricao, preco, estoque, categoria):
    return get_db().execute(
        "UPDATE produtos SET nome = ?, descricao = ?, preco = ?, estoque = ?, categoria = ? WHERE id = ?",
        (nome, descricao, preco, estoque, categoria, id),
    ).rowcount


def deletar_produto(id):
    return get_db().execute("DELETE FROM produtos WHERE id = ?", (id,)).rowcount


def get_todos_usuarios():
    return [dict(row) for row in get_db().execute("SELECT " + USER_FIELDS + " FROM usuarios ORDER BY id")]


def get_usuario_por_id(id):
    row = get_db().execute("SELECT " + USER_FIELDS + " FROM usuarios WHERE id = ?", (id,)).fetchone()
    return dict(row) if row is not None else None


def authenticated_row(db, email, senha):
    rows = db.execute(
        "SELECT id, nome, email, tipo, senha, admin_verificado FROM usuarios WHERE email = ? ORDER BY id", (email,)
    )
    for row in rows:
        if check_password_hash(row["senha"], senha):
            return row
    return None


def login_usuario(email, senha):
    row = authenticated_row(get_db(), email, senha)
    return {field: row[field] for field in ("id", "nome", "email", "tipo")} if row is not None else None


def criar_usuario(nome, email, senha):
    return get_db().execute(
        "INSERT INTO usuarios (nome, email, senha) VALUES (?, ?, ?)",
        (nome, email, generate_password_hash(senha)),
    ).lastrowid


def provisionar_admin(nome, email, senha):
    db = get_db()
    senha_hash = generate_password_hash(senha)
    with transaction(db):
        rows = db.execute(
            "SELECT id, tipo, senha, admin_verificado FROM usuarios WHERE email = ?", (email,)
        ).fetchall()
        if not rows:
            db.execute(
                "INSERT INTO usuarios (nome, email, senha, tipo, admin_verificado) VALUES (?, ?, ?, 'admin', 1)",
                (nome, email, senha_hash),
            )
        elif len(rows) == 1 and rows[0]["tipo"] == "admin":
            if not rows[0]["admin_verificado"] and check_password_hash(rows[0]["senha"], senha):
                return "senha-antiga"
            db.execute("UPDATE usuarios SET senha = ?, admin_verificado = 1 WHERE id = ?",
                       (senha_hash, rows[0]["id"]))
        else:
            return "email-indisponivel"
    return None


def reset_database(email, senha):
    db = get_db()
    with transaction(db):
        current = authenticated_row(db, email, senha)
        if current is None:
            return "invalid"
        if current["tipo"] != "admin" or not current["admin_verificado"]:
            return "forbidden"
        db.execute("DELETE FROM itens_pedido")
        db.execute("DELETE FROM pedidos")
        db.execute("DELETE FROM produtos")
        db.execute("DELETE FROM usuarios")
    return "reset"


def criar_pedido(usuario_id, itens):
    db = get_db()
    demanda = Counter()
    for item in itens:
        demanda[item["produto_id"]] += item["quantidade"]
    with transaction(db):
        produtos = {}
        for produto_id, quantidade in demanda.items():
            produto = db.execute(
                "SELECT nome, preco, estoque FROM produtos WHERE id = ?", (produto_id,)
            ).fetchone()
            if produto is None:
                raise InvalidOrder(f"Produto {produto_id} não encontrado")
            if produto["estoque"] < quantidade:
                raise InvalidOrder(f"Estoque insuficiente para {produto['nome']}")
            produtos[produto_id] = produto
        total = sum(produtos[item["produto_id"]]["preco"] * item["quantidade"] for item in itens)
        if not math.isfinite(total):
            raise InvalidOrder("Total do pedido inválido")
        pedido_id = db.execute(
            "INSERT INTO pedidos (usuario_id, status, total) VALUES (?, 'pendente', ?)",
            (usuario_id, total),
        ).lastrowid
        db.executemany(
            "INSERT INTO itens_pedido (pedido_id, produto_id, quantidade, preco_unitario) VALUES (?, ?, ?, ?)",
            [(pedido_id, item["produto_id"], item["quantidade"], produtos[item["produto_id"]]["preco"]) for item in itens],
        )
        db.executemany(
            "UPDATE produtos SET estoque = estoque - ? WHERE id = ?",
            [(quantidade, produto_id) for produto_id, quantidade in demanda.items()],
        )
    return {"pedido_id": pedido_id, "total": total}


ORDERS = """
    SELECT p.id, p.usuario_id, p.status, p.total, p.criado_em,
           i.id AS item_id, i.produto_id, i.quantidade, i.preco_unitario,
           CASE WHEN d.id IS NULL THEN 'Desconhecido' ELSE d.nome END AS produto_nome
    FROM pedidos AS p
    LEFT JOIN itens_pedido AS i ON i.pedido_id = p.id
    LEFT JOIN produtos AS d ON d.id = i.produto_id
"""


def get_pedidos(usuario_id=None):
    if usuario_id is None:
        rows = get_db().execute(ORDERS + " ORDER BY p.id, i.id")
    else:
        rows = get_db().execute(ORDERS + " WHERE p.usuario_id = ? ORDER BY p.id, i.id", (usuario_id,))
    pedidos = {}
    for row in rows:
        pedido_id = row["id"]
        if pedido_id not in pedidos:
            pedidos[pedido_id] = {field: row[field] for field in ("id", "usuario_id", "status", "total", "criado_em")}
            pedidos[pedido_id]["itens"] = []
        if row["item_id"] is not None:
            item = {field: row[field] for field in ("produto_id", "produto_nome", "quantidade", "preco_unitario")}
            pedidos[pedido_id]["itens"].append(item)
    return list(pedidos.values())


def resumo_vendas():
    return get_db().execute("""
        SELECT COUNT(*) AS total,
               COALESCE(SUM(total), 0) AS faturamento,
               COUNT(CASE WHEN status = 'pendente' THEN 1 END) AS pendentes,
               COUNT(CASE WHEN status = 'aprovado' THEN 1 END) AS aprovados,
               COUNT(CASE WHEN status = 'cancelado' THEN 1 END) AS cancelados
        FROM pedidos
    """).fetchone()


def atualizar_status_pedido(pedido_id, novo_status):
    get_db().execute("UPDATE pedidos SET status = ? WHERE id = ?", (novo_status, pedido_id))


def buscar_produtos(termo, categoria=None, preco_min=None, preco_max=None):
    query = "SELECT " + PRODUCT_FIELDS + " FROM produtos WHERE 1=1"
    params = []
    if termo:
        query += " AND (nome LIKE ? OR descricao LIKE ?)"
        params.extend((f"%{termo}%", f"%{termo}%"))
    if categoria:
        query += " AND categoria = ?"
        params.append(categoria)
    if preco_min:
        query += " AND preco >= ?"
        params.append(preco_min)
    if preco_max:
        query += " AND preco <= ?"
        params.append(preco_max)
    return [dict(row) for row in get_db().execute(query + " ORDER BY id", params)]


def contagens():
    return dict(get_db().execute("""
        SELECT (SELECT COUNT(*) FROM produtos) AS produtos,
               (SELECT COUNT(*) FROM usuarios) AS usuarios,
               (SELECT COUNT(*) FROM pedidos) AS pedidos
    """).fetchone())
