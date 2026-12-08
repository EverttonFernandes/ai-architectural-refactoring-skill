from hmac import compare_digest, digest

from flask import current_app, g, request
from itsdangerous import BadData, URLSafeTimedSerializer

from database import db
from models.user import User
from utils.validation import RequestError


def credential_stamp(key, user):
    return digest(key.encode(), user.password.encode(), "sha256").hex()


def serializer(key):
    return URLSafeTimedSerializer(key, salt="task-manager-access-v1")


def issue_token(user):
    key = current_app.secret_key
    if not key:
        raise RequestError("Autenticação indisponível", 503)
    return serializer(key).dumps([user.id, credential_stamp(key, user)])


def current_user(*, optional=False):
    if "authenticated_user" in g:
        return g.authenticated_user
    authorization = request.headers.get("Authorization", "")
    if not authorization and optional:
        return None
    pieces = authorization.split()
    key = current_app.secret_key
    user = None
    if key and len(pieces) == 2 and pieces[0].lower() == "bearer":
        try:
            uid, stamp = serializer(key).loads(pieces[1], max_age=current_app.config["AUTH_MAX_AGE"])
            if type(uid) is int and 0 < uid <= 2**63 - 1 and isinstance(stamp, str):
                user = db.session.get(User, uid)
                if user is not None and not compare_digest(stamp, credential_stamp(key, user)):
                    user = None
        except (BadData, ValueError, TypeError):
            user = None
    if user is None:
        raise RequestError("Não autenticado", 401)
    if not user.active:
        raise RequestError("Usuário inativo", 403)
    g.authenticated_user = user
    return user


def require_admin():
    user = current_user()
    if not user.is_admin():
        raise RequestError("Acesso negado", 403)
    return user


def require_profile(user_id):
    user = current_user()
    if not user.is_admin() and user.id != user_id:
        raise RequestError("Usuário não encontrado", 404)
    return user
