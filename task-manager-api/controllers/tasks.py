from sqlalchemy.orm import joinedload

from database import db
from models.category import Category
from models.task import TASK_STATUSES, Task
from models.user import User
from utils.clock import utc_now
from utils.validation import RequestError, by_id, date, identifier, text


def visible_tasks(principal):
    query = db.select(Task)
    if not principal.is_admin():
        query = query.where(Task.user_id == principal.id)
    return query.order_by(Task.id)


def get_task(task_id, principal):
    task = by_id(Task, task_id, "Task não encontrada")
    if not principal.is_admin() and task.user_id != principal.id:
        raise RequestError("Task não encontrada", 404)
    return task


def list_tasks(principal):
    query = visible_tasks(principal).options(joinedload(Task.user), joinedload(Task.category))
    now = utc_now()
    return [{**task.to_dict(), "overdue": task.is_overdue(now),
             "user_name": task.user.name if task.user else None,
             "category_name": task.category.name if task.category else None}
            for task in db.session.scalars(query)]


def task_detail(task_id, principal):
    task = get_task(task_id, principal)
    return {**task.to_dict(), "overdue": task.is_overdue()}


def update_fields(task, data, principal):
    if "title" in data:
        title = text(data["title"])
        if len(title) < 3:
            raise RequestError("Título muito curto")
        if len(title) > 200:
            raise RequestError("Título muito longo")
        task.title = title
    if "description" in data:
        task.description = text(data["description"], optional=True)
    if "status" in data:
        if not task.validate_status(data["status"]):
            raise RequestError("Status inválido")
        task.status = data["status"]
    if "priority" in data:
        value = data["priority"]
        if not task.validate_priority(value):
            raise RequestError("Prioridade deve ser entre 1 e 5")
        task.priority = value
    if "user_id" in data:
        owner = identifier(data["user_id"], optional=True)
        if not principal.is_admin() and owner != principal.id:
            raise RequestError("Acesso negado", 403)
        if owner is not None:
            by_id(User, owner, "Usuário não encontrado")
        task.user_id = owner
    if "category_id" in data:
        category = identifier(data["category_id"], optional=True)
        if category is not None:
            by_id(Category, category, "Categoria não encontrada")
        task.category_id = category
    if "due_date" in data:
        task.due_date = date(data["due_date"])
    if "tags" in data:
        tags = data["tags"]
        task.tags = ",".join(text(tag) for tag in tags) if isinstance(tags, list) else text(tags, optional=True)


def create_task(data, principal):
    if not data.get("title"):
        raise RequestError("Título é obrigatório")
    task = Task(description="", user_id=None if principal.is_admin() else principal.id)
    update_fields(task, data, principal)
    db.session.add(task)
    db.session.commit()
    return task.to_dict()


def update_task(task, principal, data):
    update_fields(task, data, principal)
    task.updated_at = utc_now()
    db.session.commit()
    return task.to_dict()


def delete_task(task_id, principal):
    db.session.delete(get_task(task_id, principal))
    db.session.commit()


def query_integer(value):
    try:
        number = int(value)
        if number < -(2**63) or number >= 2**63:
            raise ValueError
        return number
    except (ValueError, TypeError):
        raise RequestError("Filtro numérico inválido") from None


def search_tasks(principal, term, status, priority, owner):
    query = visible_tasks(principal)
    if term:
        like = f"%{term}%"
        query = query.where(db.or_(Task.title.like(like), Task.description.like(like)))
    if status:
        query = query.where(Task.status == status)
    if priority:
        query = query.where(Task.priority == query_integer(priority))
    if owner:
        query = query.where(Task.user_id == query_integer(owner))
    return [task.to_dict() for task in db.session.scalars(query)]


def task_stats(principal):
    tasks = db.session.scalars(visible_tasks(principal)).all()
    now = utc_now()
    totals = {status: 0 for status in TASK_STATUSES}
    for task in tasks:
        if task.status in totals:
            totals[task.status] += 1
    return {"total": len(tasks), **totals, "overdue": sum(t.is_overdue(now) for t in tasks),
            "completion_rate": round(totals["done"] / len(tasks) * 100, 2) if tasks else 0}
