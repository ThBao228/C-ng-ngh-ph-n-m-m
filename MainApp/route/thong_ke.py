from flask import Blueprint, render_template

thong_ke_bp = Blueprint("thong_ke", __name__, url_prefix="/thong-ke")


@thong_ke_bp.route("")
def thong_ke():
    return render_template("/chuc_nang_layout/thong_ke.html")