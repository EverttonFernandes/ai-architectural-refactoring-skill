from flask import Blueprint, jsonify

from auth import current_user, require_admin, require_profile
from controllers import reports
from utils.validation import body

report_bp = Blueprint("reports", __name__)


@report_bp.get("/reports/summary")
def summary_report():
    require_admin()
    return jsonify(reports.summary())


@report_bp.get("/reports/user/<int:user_id>")
def user_report(user_id):
    require_profile(user_id)
    return jsonify(reports.user_report(user_id))


@report_bp.get("/categories")
def get_categories():
    return jsonify(reports.list_categories(current_user(optional=True)))


@report_bp.post("/categories")
def create_category():
    require_admin()
    return jsonify(reports.create_category(body())), 201


@report_bp.put("/categories/<int:cat_id>")
def update_category(cat_id):
    require_admin()
    category = reports.category_by_id(cat_id)
    return jsonify(reports.update_category(category, body(allow_empty=True)))


@report_bp.delete("/categories/<int:cat_id>")
def delete_category(cat_id):
    require_admin()
    reports.delete_category(cat_id)
    return jsonify(message="Categoria deletada")
