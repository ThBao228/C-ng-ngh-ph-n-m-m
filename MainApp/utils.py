"""Các hàm dùng chung: kiểm tra vai trò, chọn lớp, định dạng tiền."""
from decimal import Decimal
from functools import wraps

from flask import flash, redirect, url_for
from flask_login import current_user, login_required

from MainApp import app, dao, db
from MainApp.data.enums import VaiTroEnum
from MainApp.models import Tre


def yeu_cau_vai_tro(*ds_vai_tro):
    """Bắt phải đăng nhập và đúng vai trò mới vào được trang, vd @yeu_cau_vai_tro(VaiTroEnum.GIAO_VIEN)."""
    def decorator(view):
        @wraps(view)
        @login_required
        def wrapper(*args, **kwargs):
            if current_user.vai_tro not in ds_vai_tro:
                flash("Bạn không có quyền sử dụng chức năng này.", "danger")
                return redirect(url_for("index"))
            return view(*args, **kwargs)
        return wrapper
    return decorator


def ds_lop_duoc_phep():
    """Giáo viên chỉ thấy lớp mình phụ trách, quản trị viên thấy hết."""
    ds_lop = dao.lay_danh_sach_lop()
    if current_user.vai_tro == VaiTroEnum.GIAO_VIEN:
        ds_lop = [l for l in ds_lop if l.giao_vien_id == current_user.id]
    return ds_lop


def chon_lop(ds_lop, lop_id):
    """Lấy lớp theo id, không có thì lấy lớp đầu tiên."""
    return next((l for l in ds_lop if l.id == lop_id), ds_lop[0] if ds_lop else None)


def kiem_tra_tre_thuoc_lop(tre_id, ds_lop):
    tre = db.session.get(Tre, tre_id)
    if not tre or tre.lop_id not in {l.id for l in ds_lop}:
        raise ValueError("Bạn không phụ trách lớp của trẻ này.")
    return tre


@app.template_filter("so")
def dinh_dang_so(so) -> str:
    """1500000 thành 1.500.000, 37.50 thành 37,5"""
    so = Decimal(str(so or 0))
    chuoi = f"{so:,.0f}" if so == so.to_integral_value() else f"{so:,.2f}".rstrip("0")
    return chuoi.replace(",", "X").replace(".", ",").replace("X", ".")


@app.template_filter("tien")
def dinh_dang_tien(so) -> str:
    """1500000 thành 1.500.000đ"""
    return dinh_dang_so(so) + "đ"
