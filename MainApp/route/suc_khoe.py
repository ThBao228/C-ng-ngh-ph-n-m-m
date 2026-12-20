"""UC_3: Ghi nhận sức khoẻ hằng ngày."""
from datetime import date, datetime

from flask import Blueprint, flash, redirect, render_template, request, url_for

from MainApp import dao, db
from MainApp.data.enums import MaQuyDinh, VaiTroEnum
from MainApp.utils import chon_lop, ds_lop_duoc_phep, kiem_tra_tre_thuoc_lop, yeu_cau_vai_tro

suc_khoe_bp = Blueprint("suc_khoe", __name__, url_prefix="/suc-khoe")


def _doc_ngay(chuoi):
    try:
        return datetime.strptime(chuoi, "%Y-%m-%d").date() if chuoi else date.today()
    except ValueError:
        flash("Ngày không hợp lệ, đã chuyển về hôm nay.", "warning")
        return date.today()


@suc_khoe_bp.route("/", methods=["GET", "POST"])
@yeu_cau_vai_tro(VaiTroEnum.GIAO_VIEN)
def ghi_nhan_suc_khoe():
    ds_lop = ds_lop_duoc_phep()
    du_lieu = request.form if request.method == "POST" else request.args
    lop = chon_lop(ds_lop, du_lieu.get("lop_id", type=int))
    ngay = _doc_ngay(du_lieu.get("ngay"))

    if request.method == "POST":
        try:
            tre_id = request.form.get("tre_id", type=int)
            kiem_tra_tre_thuoc_lop(tre_id, ds_lop)
            kq = dao.uc3_ghi_nhan_suc_khoe(tre_id, request.form.get("can_nang"), request.form.get("nhiet_do"),
                                           request.form.get("ghi_chu", ""), ngay)
            flash("Đã cập nhật bản ghi sức khoẻ trong ngày." if kq["la_cap_nhat"]
                  else "Đã lưu bản ghi sức khoẻ thành công.", "success")
            if kq["canh_bao_sot"]:
                lh = kq["lien_he_phu_huynh"]
                flash(f"CẢNH BÁO SỐT: bé {lh['ho_ten_tre']} ({kq['ban_ghi'].nhiet_do}°C) – liên hệ phụ huynh "
                      f"{lh['ten_phu_huynh']}, SĐT {lh['sdt_phu_huynh']}.", "danger")
        except ValueError as ex:
            db.session.rollback()
            flash(str(ex), "danger")
        return redirect(url_for("suc_khoe.ghi_nhan_suc_khoe", lop_id=lop.id if lop else None, ngay=ngay.isoformat()))

    ds_ghi_nhan = dao.uc3_danh_sach_suc_khoe(lop.id, ngay) if lop else []
    canh_bao_sot_list = [r for r in ds_ghi_nhan if r["ho_so"] and r["ho_so"].canh_bao_sot]
    return render_template("chuc_nang_layout/suc_khoe.html", ds_lop=ds_lop, lop=lop, ngay_chon=ngay.isoformat(),
                           hom_nay=date.today().isoformat(), ds_ghi_nhan=ds_ghi_nhan,
                           canh_bao_sot_list=canh_bao_sot_list,
                           nguong_sot=dao.lay_gia_tri_quy_dinh(MaQuyDinh.NGUONG_SOT))
