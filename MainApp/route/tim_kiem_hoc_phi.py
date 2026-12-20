from flask import Blueprint, render_template, request

tim_kiem_hoc_phi_bp = Blueprint("tim_kiem_hoc_phi", __name__, url_prefix="/tim-kiem-hoc-phi")


@tim_kiem_hoc_phi_bp.route("")
def tim_kiem_hoc_phi():
    # kw = request.args.get("kw")
    # trang_thai = request.args.get("trang_thai")  # ví dụ: 'da_dong' hoặc 'chua_dong'
    return render_template("/chuc_nang_layout/tim_kiem_hoc_phi.html")