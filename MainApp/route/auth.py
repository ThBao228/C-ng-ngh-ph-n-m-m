"""UC_1: Đăng nhập / đăng xuất."""
from urllib.parse import urlparse

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_user, logout_user

from MainApp import dao, login

auth_bp = Blueprint("auth", __name__)


@login.user_loader
def load_user(user_id):
    return dao.lay_tai_khoan(int(user_id))


@auth_bp.route("/login", methods=["GET", "POST"])
def dang_nhap():
    if current_user.is_authenticated:
        return redirect(url_for("index"))

    if request.method == "POST":
        try:
            tk = dao.uc1_dang_nhap(request.form.get("ten_dang_nhap"), request.form.get("mat_khau"))
            login_user(tk)
            flash(f"Đăng nhập thành công. Xin chào {tk.ho_ten} ({tk.vai_tro.value})!", "success")
            tiep = request.args.get("next")
            # chỉ cho chuyển về đường dẫn nội bộ (tránh open redirect)
            if tiep and not urlparse(tiep).netloc and tiep.startswith("/"):
                return redirect(tiep)
            return redirect(url_for("index"))
        except ValueError as ex:
            flash(str(ex), "danger")

    return render_template("login.html", ten_dang_nhap=request.form.get("ten_dang_nhap", ""))


@auth_bp.route("/logout")
def dang_xuat():
    logout_user()
    flash("Đã đăng xuất.", "info")
    return redirect(url_for("auth.dang_nhap"))
