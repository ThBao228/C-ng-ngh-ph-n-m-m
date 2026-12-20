"""UC_2: Lập danh sách trẻ (xem, tìm kiếm, thêm, sửa, xoá, chuyển lớp)."""
from datetime import date, datetime

from flask import Blueprint, flash, redirect, render_template, request, url_for

from MainApp import dao, db
from MainApp.data.enums import GioiTinh, VaiTroEnum
from MainApp.utils import chon_lop, ds_lop_duoc_phep, kiem_tra_tre_thuoc_lop, yeu_cau_vai_tro

danh_sach_tre_bp = Blueprint("danh_sach_tre", __name__, url_prefix="/danh-sach-tre")


def _doc_form_tre(form):
    """Đọc dữ liệu trẻ từ form; ngày sinh / giới tính sai định dạng -> ValueError."""
    try:
        ngay_sinh = datetime.strptime(form.get("ngay_sinh", ""), "%Y-%m-%d").date()
    except ValueError:
        raise ValueError("Ngày sinh không hợp lệ.")
    try:
        gioi_tinh = GioiTinh[form.get("gioi_tinh", "")]
    except KeyError:
        raise ValueError("Giới tính không hợp lệ.")
    return {
        "ho_ten": form.get("ho_ten", ""),
        "ngay_sinh": ngay_sinh,
        "gioi_tinh": gioi_tinh,
        "ten_phu_huynh": form.get("ten_phu_huynh", ""),
        "sdt_phu_huynh": form.get("sdt_phu_huynh", ""),
        "dia_chi_phu_huynh": form.get("dia_chi_phu_huynh", ""),
        "dang_ky_ban_tru": form.get("dang_ky_ban_tru") == "1",
    }


def _hien_thi(ds_lop, lop, **them):
    kw = request.args.get("kw", "")
    thong_tin = dao.uc2_danh_sach_tre(lop.id, kw) if lop else {
        "si_so_hien_tai": 0, "si_so_toi_da": dao.lay_si_so_toi_da(), "danh_sach": []}
    edit_id = request.args.get("edit_id", type=int)
    tre_dang_sua = next((t for t in thong_tin["danh_sach"] if t.id == edit_id), None)
    return render_template("chuc_nang_layout/danh_sach_tre.html", ds_lop=ds_lop, ds_lop_tat_ca=dao.lay_danh_sach_lop(),
                           lop=lop, ds_tre=thong_tin["danh_sach"], si_so_hien_tai=thong_tin["si_so_hien_tai"],
                           si_so_toi_da=thong_tin["si_so_toi_da"], tre_dang_sua=tre_dang_sua, kw=kw,
                           gioi_tinh_list=list(GioiTinh), today=date.today().isoformat(), **them)


@danh_sach_tre_bp.route("/", methods=["GET", "POST"])
@yeu_cau_vai_tro(VaiTroEnum.GIAO_VIEN)
def danh_sach_tre():
    ds_lop = ds_lop_duoc_phep()
    lop_id = request.form.get("lop_id", type=int) if request.method == "POST" else request.args.get("lop_id", type=int)
    lop = chon_lop(ds_lop, lop_id)

    if request.method == "POST":
        if not lop:
            flash("Bạn chưa được phân công lớp nào.", "danger")
            return redirect(url_for("danh_sach_tre.danh_sach_tre"))
        try:
            ket_qua = dao.uc2_them_tre(lop_id=lop.id, **_doc_form_tre(request.form),
                                       bo_qua_canh_bao_trung=request.form.get("bo_qua_canh_bao_trung") == "1")
            if ket_qua["can_xac_nhan_trung"]:
                return _hien_thi(ds_lop, lop, can_xac_nhan_trung=True, tre_trung=ket_qua["tre_trung"],
                                 form_data=request.form.to_dict())
            flash(f"Thêm bé {ket_qua['tre'].ho_ten} thành công!", "success")
        except ValueError as ex:
            db.session.rollback()
            flash(str(ex), "danger")
        return redirect(url_for("danh_sach_tre.danh_sach_tre", lop_id=lop.id))

    return _hien_thi(ds_lop, lop)


@danh_sach_tre_bp.route("/<int:tre_id>/sua", methods=["POST"])
@yeu_cau_vai_tro(VaiTroEnum.GIAO_VIEN)
def sua_tre(tre_id):
    lop_id = request.form.get("lop_id", type=int)
    try:
        kiem_tra_tre_thuoc_lop(tre_id, ds_lop_duoc_phep())
        tre = dao.uc2_sua_tre(tre_id, **_doc_form_tre(request.form))
        flash(f"Cập nhật thông tin bé {tre.ho_ten} thành công!", "success")
    except ValueError as ex:
        db.session.rollback()
        flash(str(ex), "danger")
        return redirect(url_for("danh_sach_tre.danh_sach_tre", lop_id=lop_id, edit_id=tre_id))
    return redirect(url_for("danh_sach_tre.danh_sach_tre", lop_id=lop_id))


@danh_sach_tre_bp.route("/<int:tre_id>/xoa", methods=["POST"])
@yeu_cau_vai_tro(VaiTroEnum.GIAO_VIEN)
def xoa_tre(tre_id):
    lop_id = request.form.get("lop_id", type=int)
    try:
        kiem_tra_tre_thuoc_lop(tre_id, ds_lop_duoc_phep())
        tre = dao.uc2_xoa_tre(tre_id)
        flash(f"Đã xoá bé {tre.ho_ten} khỏi danh sách lớp (chuyển trạng thái Đã nghỉ).", "success")
    except ValueError as ex:
        db.session.rollback()
        flash(str(ex), "danger")
    return redirect(url_for("danh_sach_tre.danh_sach_tre", lop_id=lop_id))


@danh_sach_tre_bp.route("/<int:tre_id>/chuyen-lop", methods=["POST"])
@yeu_cau_vai_tro(VaiTroEnum.GIAO_VIEN)
def chuyen_lop(tre_id):
    lop_id = request.form.get("lop_id", type=int)
    try:
        kiem_tra_tre_thuoc_lop(tre_id, ds_lop_duoc_phep())
        tre = dao.uc2_chuyen_lop(tre_id, request.form.get("lop_moi_id", type=int))
        flash(f"Đã chuyển bé {tre.ho_ten} sang lớp {tre.lop.ten_lop}.", "success")
    except ValueError as ex:
        db.session.rollback()
        flash(str(ex), "danger")
    return redirect(url_for("danh_sach_tre.danh_sach_tre", lop_id=lop_id))
