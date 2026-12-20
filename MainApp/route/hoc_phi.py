from datetime import date
from flask import Blueprint, flash, redirect, render_template, request, url_for
from MainApp import dao, db
from MainApp.data.enums import HinhThucThanhToan, TrangThaiTre
from MainApp.models import GiaoVien, HoaDon, Lop, Tre

hoc_phi_bp = Blueprint("hoc_phi", __name__, url_prefix="/hoc-phi")


@hoc_phi_bp.route("/", methods=["GET", "POST"])
def thu_hoc_phi():
    today = date.today()
    ds_lop = Lop.query.order_by(Lop.id.asc()).all()
    ds_giao_vien = GiaoVien.query.order_by(GiaoVien.id.asc()).all()

    lop_id = (
        request.form.get("lop_id", type=int)
        if request.method == "POST"
        else request.args.get("lop_id", type=int)
    )
    if not lop_id and ds_lop:
        lop_id = ds_lop[0].id

    thang = (
        request.form.get("thang", type=int)
        if request.method == "POST"
        else request.args.get("thang", type=int)
    ) or today.month

    nam = (
        request.form.get("nam", type=int)
        if request.method == "POST"
        else request.args.get("nam", type=int)
    ) or today.year

    tre_id = (
        request.form.get("tre_id", type=int)
        if request.method == "POST"
        else request.args.get("tre_id", type=int)
    )

    if request.method == "POST":
        try:
            tre_id_post = int(request.form["tre_id"])
            giao_vien_id = int(request.form["giao_vien_id"])
            thang_post = int(request.form["thang"])
            nam_post = int(request.form["nam"])
            co_an_ban_tru = request.form.get("co_an_ban_tru") == "1"
            so_ngay_an = int(request.form.get("so_ngay_an") or 0)
            hinh_thuc = HinhThucThanhToan[request.form["hinh_thuc_thanh_toan"]]

            hoa_don = dao.uc4_thu_hoc_phi(
                tre_id=tre_id_post,
                giao_vien_id=giao_vien_id,
                thang=thang_post,
                nam=nam_post,
                co_an_ban_tru=co_an_ban_tru,
                so_ngay_an=so_ngay_an,
                hinh_thuc_thanh_toan=hinh_thuc,
            )
            flash(f"Đã xuất hóa đơn {hoa_don.ma_hoa_don}.", "success")
            return redirect(
                url_for(
                    "hoc_phi.thu_hoc_phi",
                    lop_id=lop_id,
                    tre_id=tre_id_post,
                    thang=thang_post,
                    nam=nam_post,
                    hoa_don_id=hoa_don.id,
                )
            )
        except Exception as ex:
            db.session.rollback()
            flash(str(ex), "danger")
            return redirect(
                url_for(
                    "hoc_phi.thu_hoc_phi",
                    lop_id=lop_id,
                    tre_id=tre_id,
                    thang=thang,
                    nam=nam,
                )
            )

    lop = db.session.get(Lop, lop_id) if lop_id else None
    ds_tre = (
        Tre.query.filter_by(lop_id=lop.id, trang_thai=TrangThaiTre.DANG_HOC)
        .order_by(Tre.ho_ten.asc())
        .all()
        if lop
        else []
    )
    if not tre_id and ds_tre:
        tre_id = ds_tre[0].id

    tre_chon = db.session.get(Tre, tre_id) if tre_id else None
    hoa_don_thang = (
        HoaDon.query.filter_by(tre_id=tre_chon.id, thang=thang, nam=nam).first()
        if tre_chon
        else None
    )

    hoa_don_id = request.args.get("hoa_don_id", type=int)
    hoa_don_xem = db.session.get(HoaDon, hoa_don_id) if hoa_don_id else hoa_don_thang

    return render_template(
        "chuc_nang_layout/hoc_phi.html",
        ds_lop=ds_lop,
        lop=lop,
        ds_tre=ds_tre,
        tre_chon=tre_chon,
        ds_giao_vien=ds_giao_vien,
        thang=thang,
        nam=nam,
        hoa_don_thang=hoa_don_thang,
        hoa_don_xem=hoa_don_xem,
        hinh_thuc_list=list(HinhThucThanhToan),
    )