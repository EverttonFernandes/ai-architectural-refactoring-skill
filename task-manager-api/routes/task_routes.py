from flask import Blueprint, jsonify, request

from auth import current_user
from controllers import tasks
from utils.validation import body

task_bp = Blueprint("tasks", __name__)


@task_bp.get("/tasks")
def get_tasks():
    return jsonify(tasks.list_tasks(current_user()))


@task_bp.get("/tasks/<int:task_id>")
def get_task(task_id):
    return jsonify(tasks.task_detail(task_id, current_user()))


@task_bp.post("/tasks")
def create_task():
    principal = current_user()
    return jsonify(tasks.create_task(body(), principal)), 201


@task_bp.put("/tasks/<int:task_id>")
def update_task(task_id):
    principal = current_user()
    task = tasks.get_task(task_id, principal)
    return jsonify(tasks.update_task(task, principal, body()))


@task_bp.delete("/tasks/<int:task_id>")
def delete_task(task_id):
    tasks.delete_task(task_id, current_user())
    return jsonify(message="Task deletada com sucesso")


@task_bp.get("/tasks/search")
def search_tasks():
    return jsonify(tasks.search_tasks(current_user(), request.args.get("q"), request.args.get("status"),
                                      request.args.get("priority"), request.args.get("user_id")))


@task_bp.get("/tasks/stats")
def task_stats():
    return jsonify(tasks.task_stats(current_user()))
