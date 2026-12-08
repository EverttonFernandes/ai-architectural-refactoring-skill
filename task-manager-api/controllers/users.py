from sqlalchemy.exc import IntegrityError

from auth import issue_token
from database import db
from models.task import Task
from models.user import User
from utils.clock import utc_now
from utils.validation import RequestError, by_id, email, text

ROLES = ("user", "admin", "manager")


def profile(user_id):
    return by_id(User, user_id, "Usuário não encontrado")


def tasks_for(user_id):
    return db.session.scalars(db.select(Task).where(Task.user_id == user_id).order_by(Task.id)).all()


def get_profile(user_id):
    result = profile(user_id).to_dict()
    result["tasks"] = [task.to_dict() for task in tasks_for(user_id)]
    return result


def list_users():
    query = db.select(User, db.func.count(Task.id)).outerjoin(Task).group_by(User.id).order_by(User.id)
    return [{**user.to_dict(), "task_count": count} for user, count in db.session.execute(query)]


def list_user_tasks(user_id):
    profile(user_id)
    now = utc_now()
    fields = ("id", "title", "description", "status", "priority", "created_at", "due_date")
    output = []
    for task in tasks_for(user_id):
        data = task.to_dict()
        output.append({**{field: data[field] for field in fields}, "overdue": task.is_overdue(now)})
    return output


def find_email(address):
    return db.session.scalar(db.select(User).where(User.email == address))


def set_address(user, address):
    address = email(address)
    existing = find_email(address)
    if existing is not None and existing.id != user.id:
        raise RequestError("Email já cadastrado", 409)
    user.email = address


def set_password(user, value, message="Senha muito curta"):
    password = text(value, "Senha inválida")
    if len(password) < 4:
        raise RequestError(message)
    user.set_password(password)


def set_role(user, role, *, admin):
    if role not in ROLES:
        raise RequestError("Role inválido")
    if not admin and role != "user":
        raise RequestError("Acesso negado", 403)
    user.role = role


def commit_user():
    try:
        db.session.commit()
    except IntegrityError as error:
        db.session.rollback()
        if getattr(error.orig, "sqlite_errorname", None) == "SQLITE_CONSTRAINT_UNIQUE":
            raise RequestError("Email já cadastrado", 409) from None
        raise


def create_user(data, principal):
    for field, label in (("name", "Nome"), ("email", "Email"), ("password", "Senha")):
        if not data.get(field):
            raise RequestError(f"{label} {'é obrigatória' if field == 'password' else 'é obrigatório'}")
    user = User(name=text(data["name"]))
    set_address(user, data["email"])
    set_role(user, data.get("role", "user"), admin=principal is not None and principal.is_admin())
    set_password(user, data["password"], "Senha deve ter no mínimo 4 caracteres")
    db.session.add(user)
    commit_user()
    return user.to_dict()


def update_user(user, data, principal):
    admin = principal.is_admin()
    if not admin and {"role", "active"} & data.keys():
        raise RequestError("Acesso negado", 403)
    if "name" in data:
        user.name = text(data["name"])
    if "email" in data:
        set_address(user, data["email"])
    if "password" in data:
        set_password(user, data["password"])
    if "role" in data:
        set_role(user, data["role"], admin=admin)
    if "active" in data:
        if type(data["active"]) is not bool:
            raise RequestError("Estado ativo inválido")
        user.active = data["active"]
    commit_user()
    return user.to_dict()


def delete_user(user_id):
    user = profile(user_id)
    for task in tasks_for(user_id):
        db.session.delete(task)
    db.session.delete(user)
    db.session.commit()


def login(data):
    address, password = data.get("email"), data.get("password")
    if not address or not password:
        raise RequestError("Email e senha são obrigatórios")
    user = find_email(text(address))
    if user is None or not user.check_password(text(password)):
        raise RequestError("Credenciais inválidas", 401)
    if not user.active:
        raise RequestError("Usuário inativo", 403)
    return {"message": "Login realizado com sucesso", "user": user.to_dict(), "token": issue_token(user)}
