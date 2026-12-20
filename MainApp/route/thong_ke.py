"""UC_6: Thống kê – báo cáo (sĩ số, tổng thu theo tháng, tỷ lệ nam/nữ bằng Chart.js)."""
from datetime import date

from flask import Blueprint, flash, render_template, request

from MainApp import dao
from MainApp.bao_cao import DANH_SACH_BAO_CAO
from MainApp.data.enums import VaiTroEnum
from MainApp.utils import yeu_cau_vai_tro

thong_ke_bp = Blueprint("thong_ke", __name__, url_prefix="/thong-ke")


@thong_ke_bp.route("/")
@yeu_cau_vai_tro(VaiTroEnum.GIAO_VIEN, VaiTroEnum.QUAN_TRI_VIEN)
def thong_ke():
    today = date.today()
    thang = request.args.get("thang", type=int) or today.month
    nam = request.args.get("nam", type=int) or today.year
    lop_id = request.args.get("lop_id", type=int)  # None = toàn trường (biểu đồ nam/nữ)

    try:
        si_so = DANH_SACH_BAO_CAO["si_so"].tao_bao_cao(thang, nam)
        doanh_thu = DANH_SACH_BAO_CAO["doanh_thu"].tao_bao_cao(thang, nam)
    except ValueError as ex:
        flash(str(ex), "danger")
        thang, nam = today.month, today.year
        si_so = DANH_SACH_BAO_CAO["si_so"].tao_bao_cao(thang, nam)
        doanh_thu = DANH_SACH_BAO_CAO["doanh_thu"].tao_bao_cao(thang, nam)
    gioi_tinh = DANH_SACH_BAO_CAO["gioi_tinh"].tao_bao_cao(thang, nam, lop_id)

    return render_template("chuc_nang_layout/thong_ke.html", ds_lop=dao.lay_danh_sach_lop(), lop_id=lop_id,
                           thang=thang, nam=nam, si_so=si_so, doanh_thu=doanh_thu, gioi_tinh=gioi_tinh)
