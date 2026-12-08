from flask import Blueprint, jsonify

from auth import current_user, require_admin, require_profile
from controllers import users
from utils.validation import body

user_bp = Blueprint("users", __name__)


@user_bp.get("/users")
def get_users():
    require_admin()
    return jsonify(users.list_users())


@user_bp.get("/users/<int:user_id>")
def get_user(user_id):
    require_profile(user_id)
    return jsonify(users.get_profile(user_id))


@user_bp.post("/users")
def create_user():
    return jsonify(users.create_user(body(), current_user(optional=True))), 201


@user_bp.put("/users/<int:user_id>")
def update_user(user_id):
    principal = require_profile(user_id)
    user = users.profile(user_id)
    return jsonify(users.update_user(user, body(), principal))


@user_bp.delete("/users/<int:user_id>")
def delete_user(user_id):
    require_admin()
    users.delete_user(user_id)
    return jsonify(message="Usuário deletado com sucesso")


@user_bp.get("/users/<int:user_id>/tasks")
def get_user_tasks(user_id):
    require_profile(user_id)
    return jsonify(users.list_user_tasks(user_id))


@user_bp.post("/login")
def login():
    return jsonify(users.login(body()))
