from collections import Counter
from datetime import timedelta

from database import db
from models.category import Category
from models.task import TASK_STATUSES, Task
from models.user import User
from utils.clock import utc_now
from controllers.users import profile, tasks_for
from utils.validation import RequestError, by_id, text


def percentage(done, total):
    return round(done / total * 100, 2) if total else 0


def status_counts(tasks):
    counts = Counter(task.status for task in tasks)
    return {status: counts[status] for status in TASK_STATUSES}


def summary():
    now = utc_now()
    recent = now - timedelta(days=7)
    tasks = db.session.scalars(db.select(Task).order_by(Task.id)).all()
    priorities = Counter(task.priority for task in tasks)
    overdue = [{"id": task.id, "title": task.title, "due_date": str(task.due_date),
                "days_overdue": (now - task.due_date).days}
               for task in tasks if task.is_overdue(now)]
    totals = Counter(task.user_id for task in tasks)
    completed = Counter(task.user_id for task in tasks if task.status == "done")
    users = db.session.scalars(db.select(User).order_by(User.id)).all()
    category_count = db.session.scalar(db.select(db.func.count(Category.id)))
    return {
        "generated_at": str(now),
        "overview": {"total_tasks": len(tasks), "total_users": len(users), "total_categories": category_count},
        "tasks_by_status": status_counts(tasks),
        "tasks_by_priority": dict(zip(("critical", "high", "medium", "low", "minimal"),
                                      (priorities[i] for i in range(1, 6)))),
        "overdue": {"count": len(overdue), "tasks": overdue},
        "recent_activity": {
            "tasks_created_last_7_days": sum(bool(t.created_at and t.created_at >= recent) for t in tasks),
            "tasks_completed_last_7_days": sum(bool(t.status == "done" and t.updated_at and t.updated_at >= recent)
                                              for t in tasks),
        },
        "user_productivity": [
            {"user_id": u.id, "user_name": u.name, "total_tasks": totals[u.id],
             "completed_tasks": completed[u.id], "completion_rate": percentage(completed[u.id], totals[u.id])}
            for u in users
        ],
    }


def user_report(user_id):
    user = profile(user_id)
    tasks = tasks_for(user_id)
    now = utc_now()
    counts = status_counts(tasks)
    return {
        "user": {"id": user.id, "name": user.name, "email": user.email},
        "statistics": {
            "total_tasks": len(tasks), **counts,
            "overdue": sum(t.is_overdue(now) for t in tasks),
            "high_priority": sum(t.priority is not None and t.priority <= 2 for t in tasks),
            "completion_rate": percentage(counts["done"], len(tasks)),
        },
    }


def list_categories(principal):
    if principal is None:
        return [category.to_dict() for category in db.session.scalars(db.select(Category).order_by(Category.id))]
    count = db.select(Task.category_id, db.func.count(Task.id).label("total"))
    if not principal.is_admin():
        count = count.where(Task.user_id == principal.id)
    count = count.group_by(Task.category_id).subquery()
    query = db.select(Category, db.func.coalesce(count.c.total, 0)).outerjoin(
        count, count.c.category_id == Category.id
    ).order_by(Category.id)
    return [{**category.to_dict(), "task_count": total} for category, total in db.session.execute(query)]


def update_category_fields(category, data):
    for name in ("name", "description", "color"):
        if name in data:
            setattr(category, name, text(data[name], optional=name != "name"))


def create_category(data):
    if not data.get("name"):
        raise RequestError("Nome é obrigatório")
    category = Category(description="", color="#000000")
    update_category_fields(category, data)
    db.session.add(category)
    db.session.commit()
    return category.to_dict()


def category_by_id(category_id):
    return by_id(Category, category_id, "Categoria não encontrada")


def update_category(category, data):
    update_category_fields(category, data)
    db.session.commit()
    return category.to_dict()


def delete_category(category_id):
    db.session.delete(category_by_id(category_id))
    db.session.commit()
