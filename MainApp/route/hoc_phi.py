"""UC_4: Thu học phí & xuất hoá đơn."""
from datetime import date

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user

from MainApp import dao, db
from MainApp.data.enums import HinhThucThanhToan, MaQuyDinh, VaiTroEnum
from MainApp.models import HoaDon
from MainApp.utils import chon_lop, ds_lop_duoc_phep, kiem_tra_tre_thuoc_lop, yeu_cau_vai_tro

hoc_phi_bp = Blueprint("hoc_phi", __name__, url_prefix="/hoc-phi")


@hoc_phi_bp.route("/", methods=["GET", "POST"])
@yeu_cau_vai_tro(VaiTroEnum.GIAO_VIEN)
def thu_hoc_phi():
    today = date.today()
    ds_lop = ds_lop_duoc_phep()
    du_lieu = request.form if request.method == "POST" else request.args
    lop = chon_lop(ds_lop, du_lieu.get("lop_id", type=int))
    thang = du_lieu.get("thang", type=int) or today.month
    nam = du_lieu.get("nam", type=int) or today.year
    tre_id = du_lieu.get("tre_id", type=int)

    if request.method == "POST":
        try:
            kiem_tra_tre_thuoc_lop(tre_id, ds_lop)
            try:
                hinh_thuc = HinhThucThanhToan[request.form.get("hinh_thuc_thanh_toan", "")]
            except KeyError:
                raise ValueError("Hình thức thanh toán không hợp lệ.")
            hoa_don = dao.uc4_thu_hoc_phi(
                tre_id=tre_id, giao_vien_id=current_user.id, thang=thang, nam=nam,
                co_an_ban_tru=request.form.get("co_an_ban_tru") == "1",
                so_ngay_an=request.form.get("so_ngay_an", type=int) or 0,
                hinh_thuc_thanh_toan=hinh_thuc)
            flash(f"Đã thu tiền và xuất hoá đơn {hoa_don.ma_hoa_don}.", "success")
            return redirect(url_for("hoc_phi.xem_hoa_don", hoa_don_id=hoa_don.id))
        except ValueError as ex:
            db.session.rollback()
            flash(str(ex), "danger")
        return redirect(url_for("hoc_phi.thu_hoc_phi", lop_id=lop.id if lop else None,
                                tre_id=tre_id, thang=thang, nam=nam))

    ds_tre = dao.uc2_danh_sach_tre(lop.id)["danh_sach"] if lop else []
    tre_chon = next((t for t in ds_tre if t.id == tre_id), ds_tre[0] if ds_tre else None)
    if not (1 <= thang <= 12 and 2000 <= nam <= 2100):
        flash("Kỳ thu không hợp lệ, đã chuyển về tháng hiện tại.", "warning")
        thang, nam = today.month, today.year
    hoa_don_thang = dao.lay_hoa_don(tre_chon.id, thang, nam) if tre_chon else None

    return render_template("chuc_nang_layout/hoc_phi.html", ds_lop=ds_lop, lop=lop, ds_tre=ds_tre,
                           tre_chon=tre_chon, thang=thang, nam=nam, hoa_don_thang=hoa_don_thang,
                           hinh_thuc_list=list(HinhThucThanhToan),
                           hoc_phi=dao.lay_gia_tri_quy_dinh(MaQuyDinh.HOC_PHI_CO_BAN),
                           don_gia_an=dao.lay_gia_tri_quy_dinh(MaQuyDinh.TIEN_AN_NGAY))


@hoc_phi_bp.route("/hoa-don/<int:hoa_don_id>")
@yeu_cau_vai_tro(VaiTroEnum.GIAO_VIEN, VaiTroEnum.QUAN_TRI_VIEN)
def xem_hoa_don(hoa_don_id):
    """Trang hoá đơn để in (Ctrl+P)."""
    hoa_don = db.session.get(HoaDon, hoa_don_id) or abort(404)
    if current_user.vai_tro == VaiTroEnum.GIAO_VIEN:
        try:
            kiem_tra_tre_thuoc_lop(hoa_don.tre_id, ds_lop_duoc_phep())
        except ValueError:
            # giáo viên vẫn xem được hoá đơn do chính mình lập
            if hoa_don.giao_vien_id != current_user.id:
                abort(403)
    return render_template("chuc_nang_layout/hoa_don.html", hd=hoa_don)
