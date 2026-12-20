"""Trang quản trị dùng Flask-Admin, chỉ quản trị viên mới vào được."""
from flask import flash, redirect, url_for
from flask_admin import Admin, AdminIndexView, BaseView, expose
from flask_admin.contrib.sqla import ModelView
from flask_admin.theme import Bootstrap4Theme
from flask_login import current_user
from wtforms import PasswordField

from MainApp import app, dao, db
from MainApp.data.enums import VaiTroEnum
from MainApp.models import GiaoVien, LichSuQuyDinh, Lop, QuyDinh


def la_quan_tri_vien():
    return current_user.is_authenticated and current_user.vai_tro == VaiTroEnum.QUAN_TRI_VIEN


def chuyen_khi_khong_co_quyen():
    if current_user.is_authenticated:
        flash("Bạn không có quyền sử dụng chức năng này.", "danger")
        return redirect(url_for("index"))
    return redirect(url_for("auth.dang_nhap"))


class QuanTriIndexView(AdminIndexView):
    @expose("/")
    def index(self):
        return self.render("admin/tong_quan.html", tq=dao.thong_ke_tong_quan())

    def is_accessible(self):
        return la_quan_tri_vien()

    def inaccessible_callback(self, name, **kwargs):
        return chuyen_khi_khong_co_quyen()


class QuanTriModelView(ModelView):
    page_size = 20

    def is_accessible(self):
        return la_quan_tri_vien()

    def inaccessible_callback(self, name, **kwargs):
        return chuyen_khi_khong_co_quyen()


class LopView(QuanTriModelView):
    column_list = ["ten_lop", "khoi", "giao_vien"]
    column_labels = {"ten_lop": "Tên lớp", "khoi": "Khối", "giao_vien": "Giáo viên phụ trách"}
    form_columns = ["ten_lop", "khoi", "giao_vien"]
    column_searchable_list = ["ten_lop"]
    can_delete = False  # lớp đã có trẻ / hoá đơn không được xoá


class GiaoVienView(QuanTriModelView):
    column_list = ["ho_ten", "ten_dang_nhap", "so_dien_thoai", "email", "dang_hoat_dong"]
    column_labels = {"ho_ten": "Họ tên", "ten_dang_nhap": "Tên đăng nhập", "so_dien_thoai": "Số điện thoại",
                     "email": "Email", "dang_hoat_dong": "Đang hoạt động", "mat_khau_moi": "Mật khẩu mới"}
    form_columns = ["ho_ten", "ten_dang_nhap", "mat_khau_moi", "so_dien_thoai", "email", "dang_hoat_dong"]
    form_extra_fields = {"mat_khau_moi": PasswordField("Mật khẩu mới")}
    column_searchable_list = ["ho_ten", "ten_dang_nhap"]
    can_delete = False  # khoá tài khoản bằng cách bỏ chọn "Đang hoạt động"

    def on_model_change(self, form, model, is_created):
        mk = form.mat_khau_moi.data
        if is_created and not mk:
            raise ValueError("Vui lòng nhập mật khẩu cho tài khoản mới.")
        if mk:
            model.dat_mat_khau(mk)


class ChiXemView(QuanTriModelView):
    """Chỉ cho xem, muốn đổi quy định thì vào trang Thay đổi quy định để còn lưu lịch sử."""
    can_create = can_edit = can_delete = False


class QuyDinhView(ChiXemView):
    column_list = ["ma_quy_dinh", "ten_quy_dinh", "gia_tri", "don_vi", "ngay_hieu_luc"]
    column_labels = {"ma_quy_dinh": "Mã", "ten_quy_dinh": "Tên quy định", "gia_tri": "Giá trị",
                     "don_vi": "Đơn vị", "ngay_hieu_luc": "Ngày hiệu lực"}


class LichSuQuyDinhView(ChiXemView):
    column_list = ["quy_dinh", "gia_tri_cu", "gia_tri_moi", "quan_tri_vien", "thoi_gian_doi"]
    column_labels = {"quy_dinh": "Quy định", "gia_tri_cu": "Giá trị cũ", "gia_tri_moi": "Giá trị mới",
                     "quan_tri_vien": "Người đổi", "thoi_gian_doi": "Thời gian"}
    column_default_sort = ("thoi_gian_doi", True)


class LienKetView(BaseView):
    """Link sang trang thay đổi quy định và về trang chủ."""

    def __init__(self, ten, endpoint_dich, **kwargs):
        self.endpoint_dich = endpoint_dich
        super().__init__(name=ten, **kwargs)

    def is_accessible(self):
        return la_quan_tri_vien()

    @expose("/")
    def index(self):
        return redirect(url_for(self.endpoint_dich))


admin = Admin(app, name="Quản trị nhà trẻ", theme=Bootstrap4Theme(), index_view=QuanTriIndexView(name="Tổng quan"))
admin.add_view(LopView(Lop, db, name="Lớp học"))
admin.add_view(GiaoVienView(GiaoVien, db, name="Giáo viên"))
admin.add_view(QuyDinhView(QuyDinh, db, name="Quy định"))
admin.add_view(LichSuQuyDinhView(LichSuQuyDinh, db, name="Lịch sử quy định"))
admin.add_view(LienKetView("Thay đổi quy định", "quy_dinh.thay_doi_quy_dinh", endpoint="lk_quy_dinh"))
admin.add_view(LienKetView("Về trang chủ", "index", endpoint="lk_trang_chu"))
