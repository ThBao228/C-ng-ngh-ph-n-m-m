"""UC_5: Tìm kiếm / lập danh sách trẻ đã đóng hoặc chưa đóng học phí."""
from datetime import date

from flask import Blueprint, flash, render_template, request

from MainApp import dao
from MainApp.data.enums import VaiTroEnum
from MainApp.utils import chon_lop, ds_lop_duoc_phep, yeu_cau_vai_tro

tim_kiem_hoc_phi_bp = Blueprint("tim_kiem_hoc_phi", __name__, url_prefix="/tim-kiem-hoc-phi")

TRANG_THAI_LOC = {"da_dong": True, "chua_dong": False, "tat_ca": None}


@tim_kiem_hoc_phi_bp.route("/")
@yeu_cau_vai_tro(VaiTroEnum.GIAO_VIEN)
def tim_kiem_hoc_phi():
    today = date.today()
    ds_lop = ds_lop_duoc_phep()
    lop = chon_lop(ds_lop, request.args.get("lop_id", type=int))
    thang = request.args.get("thang", type=int) or today.month
    nam = request.args.get("nam", type=int) or today.year
    trang_thai = request.args.get("trang_thai", "tat_ca")
    kw = request.args.get("kw", "")

    ket_qua = None
    if lop:
        try:
            ket_qua = dao.uc5_tra_cuu_hoc_phi(thang, nam, lop_id=lop.id,
                                              da_dong=TRANG_THAI_LOC.get(trang_thai), kw=kw)
        except ValueError as ex:
            flash(str(ex), "danger")

    return render_template("chuc_nang_layout/tim_kiem_hoc_phi.html", ds_lop=ds_lop, lop=lop, thang=thang,
                           nam=nam, trang_thai=trang_thai, kw=kw, ket_qua=ket_qua)
