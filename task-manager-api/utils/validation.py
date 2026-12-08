from datetime import datetime
import re

from flask import request

from database import db


class RequestError(ValueError):
    def __init__(self, message, status=400):
        super().__init__(message)
        self.status = status


def body(*, allow_empty=False):
    data = request.get_json()
    if not isinstance(data, dict) or (not data and not allow_empty):
        raise RequestError("Dados inválidos")
    return data


def text(value, message="Dados inválidos", *, optional=False):
    if optional and value is None:
        return None
    if not isinstance(value, str):
        raise RequestError(message)
    return value


def email(value):
    if not isinstance(value, str) or not re.fullmatch(r"[a-zA-Z0-9+_.-]+@[a-zA-Z0-9.-]+", value):
        raise RequestError("Email inválido")
    return value


def identifier(value, *, optional=False):
    if optional and value is None:
        return None
    if type(value) is str and value.isdecimal() and len(value) <= 19:
        value = int(value)
    if type(value) is not int or not 0 < value <= 2**63 - 1:
        raise RequestError("Identificador inválido")
    return value


def by_id(model, value, message):
    row = db.session.get(model, value) if value <= 2**63 - 1 else None
    if row is None:
        raise RequestError(message, 404)
    return row


def date(value):
    if value in (None, ""):
        return None
    try:
        return datetime.strptime(value, "%Y-%m-%d")
    except (ValueError, TypeError):
        raise RequestError("Formato de data inválido. Use YYYY-MM-DD") from None
