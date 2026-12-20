"""UC_7: Thay đổi quy định (chỉ quản trị viên)."""
from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user

from MainApp import dao, db
from MainApp.data.enums import VaiTroEnum
from MainApp.utils import dinh_dang_so, yeu_cau_vai_tro

quy_dinh_bp = Blueprint("quy_dinh", __name__, url_prefix="/quy-dinh")


@quy_dinh_bp.route("/", methods=["GET", "POST"])
@yeu_cau_vai_tro(VaiTroEnum.QUAN_TRI_VIEN)
def thay_doi_quy_dinh():
    if request.method == "POST":
        try:
            kq = dao.uc7_thay_doi_quy_dinh(request.form.get("ma_quy_dinh", ""),
                                           request.form.get("gia_tri_moi", ""), current_user.id)
            qd = kq["quy_dinh"]
            flash(f"Đã cập nhật '{qd.ten_quy_dinh}': {dinh_dang_so(kq['lich_su'].gia_tri_cu)} → {dinh_dang_so(qd.gia_tri)} {qd.don_vi}. "
                  f"Quy định mới áp dụng cho các hoá đơn / danh sách lập từ bây giờ.", "success")
        except ValueError as ex:
            db.session.rollback()
            flash(str(ex), "danger")
        return redirect(url_for("quy_dinh.thay_doi_quy_dinh"))

    return render_template("chuc_nang_layout/quy_dinh.html", ds_quy_dinh=dao.lay_ds_quy_dinh(),
                           lich_su=dao.lay_lich_su_quy_dinh(), si_so=dao.uc6_thong_ke_si_so())
