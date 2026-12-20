from datetime import datetime
from flask import Blueprint, flash, redirect, render_template, request, url_for
from MainApp import dao, db
from MainApp.data.enums import GioiTinh
from MainApp.models import Tre

danh_sach_tre_bp = Blueprint("danh_sach_tre", __name__, url_prefix="/danh-sach-tre")


@danh_sach_tre_bp.route("/", methods=["GET", "POST"])
def danh_sach_tre():
    ds_lop = dao.lay_danh_sach_lop()

    edit_id = request.args.get("edit_id", type=int)
    tre_dang_sua = db.session.get(Tre, edit_id) if edit_id else None

    if request.method == "POST":
        lop_id_raw = request.form.get("lop_id") or (str(ds_lop[0].id) if ds_lop else None)
        if not lop_id_raw:
            flash("Chưa có lớp học nào để thêm trẻ.", "danger")
            return redirect(url_for("danh_sach_tre.danh_sach_tre"))

        lop_id = int(lop_id_raw)
        try:
            ngay_sinh = datetime.strptime(request.form["ngay_sinh"], "%Y-%m-%d").date()
            gioi_tinh = GioiTinh[request.form["gioi_tinh"]]
            bo_qua_trung = request.form.get("bo_qua_canh_bao_trung") == "1"

            ket_qua = dao.uc2_them_tre(
                lop_id=lop_id,
                ho_ten=request.form["ho_ten"],
                ngay_sinh=ngay_sinh,
                gioi_tinh=gioi_tinh,
                ten_phu_huynh=request.form["ten_phu_huynh"],
                sdt_phu_huynh=request.form["sdt_phu_huynh"],
                dia_chi_phu_huynh=request.form.get("dia_chi_phu_huynh", ""),
                bo_qua_canh_bao_trung=bo_qua_trung,
            )

            if ket_qua.get("can_xac_nhan_trung"):
                thong_tin_lop = dao.uc2_danh_sach_tre(lop_id=lop_id)
                return render_template(
                    "chuc_nang_layout/danh_sach_tre.html",
                    ds_lop=ds_lop,
                    lop=thong_tin_lop["lop"],
                    ds_tre=thong_tin_lop["danh_sach"],
                    si_so_hien_tai=thong_tin_lop["si_so_hien_tai"],
                    si_so_toi_da=thong_tin_lop["si_so_toi_da"],
                    tre_dang_sua=tre_dang_sua,
                    can_xac_nhan_trung=True,
                    form_data=request.form.to_dict(),
                )

            flash("Thêm trẻ thành công!", "success")
        except Exception as ex:
            db.session.rollback()
            flash(str(ex), "danger")

        return redirect(url_for("danh_sach_tre.danh_sach_tre", lop_id=lop_id))

    lop_id = request.args.get("lop_id", type=int) or (ds_lop[0].id if ds_lop else None)
    kw = request.args.get("kw")

    if lop_id:
        thong_tin_lop = dao.uc2_danh_sach_tre(lop_id=lop_id, kw=kw)
        return render_template(
            "chuc_nang_layout/danh_sach_tre.html",
            ds_lop=ds_lop,
            lop=thong_tin_lop["lop"],
            ds_tre=thong_tin_lop["danh_sach"],
            si_so_hien_tai=thong_tin_lop["si_so_hien_tai"],
            si_so_toi_da=thong_tin_lop["si_so_toi_da"],
            tre_dang_sua=tre_dang_sua,
        )

    return render_template(
        "chuc_nang_layout/danh_sach_tre.html",
        ds_lop=ds_lop,
        lop=None,
        ds_tre=[],
        si_so_hien_tai=0,
        si_so_toi_da=25,
        tre_dang_sua=tre_dang_sua,
    )


@danh_sach_tre_bp.route("/<int:tre_id>/xoa", methods=["POST"])
def xoa_tre(tre_id: int):
    lop_id = request.form.get("lop_id", type=int)
    try:
        tre = dao.uc2_xoa_tre(tre_id)
        lop_id = lop_id or tre.lop_id
        flash(f"Đã chuyển trạng thái nghỉ học cho bé {tre.ho_ten}.", "success")
    except Exception as ex:
        db.session.rollback()
        flash(str(ex), "danger")

    if lop_id:
        return redirect(url_for("danh_sach_tre.danh_sach_tre", lop_id=lop_id))
    return redirect(url_for("danh_sach_tre.danh_sach_tre"))


@danh_sach_tre_bp.route("/<int:tre_id>/sua", methods=["POST"])
def sua_tre(tre_id: int):
    lop_id = request.form.get("lop_id", type=int)
    try:
        ngay_sinh = datetime.strptime(request.form["ngay_sinh"], "%Y-%m-%d").date()
        gioi_tinh = GioiTinh[request.form["gioi_tinh"]]

        tre = dao.uc2_sua_tre(
            tre_id=tre_id,
            ho_ten=request.form["ho_ten"],
            ngay_sinh=ngay_sinh,
            gioi_tinh=gioi_tinh,
            ten_phu_huynh=request.form["ten_phu_huynh"],
            sdt_phu_huynh=request.form["sdt_phu_huynh"],
            dia_chi_phu_huynh=request.form.get("dia_chi_phu_huynh", ""),
        )
        lop_id = lop_id or tre.lop_id
        flash(f"Cập nhật thông tin bé {tre.ho_ten} thành công!", "success")
    except Exception as ex:
        db.session.rollback()
        flash(str(ex), "danger")

    if lop_id:
        return redirect(url_for("danh_sach_tre.danh_sach_tre", lop_id=lop_id))
    return redirect(url_for("danh_sach_tre.danh_sach_tre"))