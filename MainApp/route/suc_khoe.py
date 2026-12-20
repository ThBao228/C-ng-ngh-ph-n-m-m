from datetime import date, datetime
from flask import Blueprint, flash, redirect, render_template, request, url_for
from MainApp import dao, db
from MainApp.data.enums import TrangThaiTre
from MainApp.models import HoSoSucKhoe, Tre

suc_khoe_bp = Blueprint("suc_khoe", __name__, url_prefix="/suc-khoe")


@suc_khoe_bp.route("/", methods=["GET", "POST"])
def ghi_nhan_suc_khoe():
    ds_lop = dao.lay_danh_sach_lop()
    lop_id = (
        request.form.get("lop_id", type=int)
        if request.method == "POST"
        else request.args.get("lop_id", type=int)
    )
    if not lop_id and ds_lop:
        lop_id = ds_lop[0].id

    ngay_str = (
        request.form.get("ngay")
        if request.method == "POST"
        else request.args.get("ngay")
    )
    try:
        ngay_chon = (
            datetime.strptime(ngay_str, "%Y-%m-%d").date()
            if ngay_str
            else date.today()
        )
    except ValueError:
        ngay_chon = date.today()
        flash("Ngày không hợp lệ, đã chuyển về hôm nay.", "warning")

    if request.method == "POST":
        try:
            tre_id = int(request.form["tre_id"])
            can_nang = float(request.form["can_nang"])
            nhiet_do = float(request.form["nhiet_do"])
            ghi_chu = (request.form.get("ghi_chu") or "").strip()
            cho_phep_cap_nhat = request.form.get("cho_phep_cap_nhat", "1") == "1"

            ket_qua = dao.uc3_ghi_nhan_suc_khoe(
                tre_id=tre_id,
                can_nang=can_nang,
                nhiet_do=nhiet_do,
                ghi_chu=ghi_chu,
                ngay_ghi_nhan=ngay_chon,
                cho_phep_cap_nhat=cho_phep_cap_nhat,
            )

            flash("Đã lưu bản ghi sức khoẻ thành công.", "success")
            if ket_qua["canh_bao_sot"] and ket_qua["lien_he_phu_huynh"]:
                lh = ket_qua["lien_he_phu_huynh"]
                flash(
                    f"Cảnh báo sốt cho bé {lh['ho_ten_tre']} ({ket_qua['ban_ghi'].nhiet_do}°C) "
                    f"— PH: {lh['ten_phu_huynh']} · SĐT: {lh['sdt_phu_huynh']}.",
                    "danger",
                )
        except Exception as ex:
            db.session.rollback()
            flash(str(ex), "danger")

        return redirect(
            url_for("suc_khoe.ghi_nhan_suc_khoe", lop_id=lop_id, ngay=ngay_chon.isoformat())
        )

    lop = next((l for l in ds_lop if l.id == lop_id), None)
    ds_tre = (
        Tre.query.filter_by(lop_id=lop.id, trang_thai=TrangThaiTre.DANG_HOC)
        .order_by(Tre.id.asc())
        .all()
        if lop
        else []
    )

    tre_ids = [t.id for t in ds_tre]
    ho_so_map = {}
    if tre_ids:
        ds_hs = HoSoSucKhoe.query.filter(
            HoSoSucKhoe.tre_id.in_(tre_ids),
            HoSoSucKhoe.ngay_ghi_nhan == ngay_chon,
        ).all()
        ho_so_map = {hs.tre_id: hs for hs in ds_hs}

    ds_ghi_nhan = [{"tre": t, "ho_so": ho_so_map.get(t.id)} for t in ds_tre]
    canh_bao_sot_list = [
        {
            "ho_ten_tre": t.ho_ten,
            "nhiet_do": hs.nhiet_do,
            "ten_phu_huynh": t.ten_phu_huynh or "",
            "sdt_phu_huynh": t.sdt_phu_huynh or "",
        }
        for t in ds_tre
        if (hs := ho_so_map.get(t.id)) is not None and hs.canh_bao_sot
    ]

    return render_template(
        "chuc_nang_layout/suc_khoe.html",
        lop=lop,
        ds_lop=ds_lop,
        ngay_chon=ngay_chon.isoformat(),
        ds_ghi_nhan=ds_ghi_nhan,
        canh_bao_sot_list=canh_bao_sot_list,
    )