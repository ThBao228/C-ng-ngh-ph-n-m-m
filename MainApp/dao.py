"""Tầng xử lý nghiệp vụ (DAO). Route chỉ đọc form rồi gọi các hàm ở đây.

Quy ước: dữ liệu sai nghiệp vụ -> raise ValueError(thông báo tiếng Việt),
route bắt lỗi và flash thông báo cho người dùng.
"""
import calendar
import json
import re
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
from uuid import uuid4

from sqlalchemy import func
from sqlalchemy.exc import IntegrityError

from MainApp import db
from MainApp.data.enums import GioiTinh, HinhThucThanhToan, MaQuyDinh, TrangThaiTre, VaiTroEnum
from MainApp.models import HoaDon, HoSoSucKhoe, LichSuQuyDinh, Lop, QuyDinh, TaiKhoan, Tre

BASE_DIR = Path(__file__).resolve().parent
FEATURES_PATH = BASE_DIR / "data" / "features.json"

SDT_HOP_LE = re.compile(r"^0\d{9}$")  # 10 chữ số, bắt đầu bằng 0
TUOI_TOI_DA = 6                        # trẻ mầm non: dưới 6 tuổi

# Giá trị mặc định (theo đề) – dùng khi CSDL chưa có dòng quy định tương ứng.
QUY_DINH_MAC_DINH = {
    MaQuyDinh.HOC_PHI_CO_BAN: ("Học phí cơ bản / tháng", Decimal("1500000"), "đồng"),
    MaQuyDinh.TIEN_AN_NGAY: ("Tiền ăn bán trú / ngày", Decimal("25000"), "đồng"),
    MaQuyDinh.SI_SO_TOI_DA: ("Số trẻ tối đa / lớp", Decimal("25"), "trẻ"),
    MaQuyDinh.NGUONG_SOT: ("Ngưỡng nhiệt độ cảnh báo sốt", Decimal("37.5"), "°C"),
}

# Ràng buộc giá trị hợp lệ của từng quy định: (nhỏ nhất, lớn nhất, bắt buộc số nguyên).
# Thêm quy định mới chỉ cần thêm 1 dòng ở đây + 1 dòng dữ liệu.
RANG_BUOC_QUY_DINH = {
    MaQuyDinh.HOC_PHI_CO_BAN: (Decimal("1000"), Decimal("100000000"), True),
    MaQuyDinh.TIEN_AN_NGAY: (Decimal("1000"), Decimal("1000000"), True),
    MaQuyDinh.SI_SO_TOI_DA: (Decimal("1"), Decimal("100"), True),
    MaQuyDinh.NGUONG_SOT: (Decimal("36"), Decimal("40"), False),
}


# =====================================================================
# QUY ĐỊNH (dùng chung)
# =====================================================================
def lay_gia_tri_quy_dinh(ma: MaQuyDinh) -> Decimal:
    qd = QuyDinh.query.filter_by(ma_quy_dinh=ma.value).first()
    return Decimal(qd.gia_tri) if qd else QUY_DINH_MAC_DINH[ma][1]


def lay_si_so_toi_da() -> int:
    return int(lay_gia_tri_quy_dinh(MaQuyDinh.SI_SO_TOI_DA))


def lay_ds_quy_dinh():
    return QuyDinh.query.order_by(QuyDinh.id).all()


def lay_lich_su_quy_dinh(gioi_han: int = 50):
    return LichSuQuyDinh.query.order_by(LichSuQuyDinh.thoi_gian_doi.desc(), LichSuQuyDinh.id.desc()).limit(gioi_han).all()


def _chuyen_so(gia_tri, ten: str) -> Decimal:
    try:
        so = Decimal(str(gia_tri).strip())
    except (InvalidOperation, AttributeError):
        raise ValueError(f"{ten} phải là số.")
    if not so.is_finite():
        raise ValueError(f"{ten} phải là số.")
    return so


# =====================================================================
# UC_1: ĐĂNG NHẬP
# =====================================================================
def uc1_dang_nhap(ten_dang_nhap: str, mat_khau: str):
    """Trả về tài khoản nếu đúng thông tin và đang hoạt động, ngược lại raise ValueError."""
    ten_dang_nhap = (ten_dang_nhap or "").strip()
    if not ten_dang_nhap or not mat_khau:
        raise ValueError("Vui lòng nhập đầy đủ tên đăng nhập và mật khẩu.")
    tk = TaiKhoan.query.filter_by(ten_dang_nhap=ten_dang_nhap).first()
    if not tk or not tk.kiem_tra_mat_khau(mat_khau):
        raise ValueError("Tên đăng nhập hoặc mật khẩu không đúng.")
    if not tk.dang_hoat_dong:
        raise ValueError("Tài khoản đã bị khoá.")
    return tk


def lay_tai_khoan(tai_khoan_id: int):
    return db.session.get(TaiKhoan, tai_khoan_id)


# =====================================================================
# UC_2: LẬP DANH SÁCH TRẺ
# =====================================================================
def lay_danh_sach_lop():
    return Lop.query.order_by(Lop.id).all()


def dem_si_so(lop_id: int) -> int:
    return Tre.query.filter_by(lop_id=lop_id, trang_thai=TrangThaiTre.DANG_HOC).count()


def uc2_danh_sach_tre(lop_id: int, kw: str | None = None):
    lop = db.session.get(Lop, lop_id)
    if not lop:
        raise ValueError("Lớp học không tồn tại.")

    query = Tre.query.filter_by(lop_id=lop_id, trang_thai=TrangThaiTre.DANG_HOC)
    if kw and kw.strip():
        pattern = f"%{kw.strip()}%"
        query = query.filter(db.or_(Tre.ho_ten.ilike(pattern),
                                    Tre.ten_phu_huynh.ilike(pattern),
                                    Tre.sdt_phu_huynh.ilike(pattern)))
    return {
        "lop": lop,
        "si_so_hien_tai": dem_si_so(lop_id),
        "si_so_toi_da": lay_si_so_toi_da(),
        "danh_sach": query.order_by(Tre.id).all(),
    }


def _tinh_tuoi(ngay_sinh: date, hom_nay: date) -> int:
    return hom_nay.year - ngay_sinh.year - ((hom_nay.month, hom_nay.day) < (ngay_sinh.month, ngay_sinh.day))


def _kiem_tra_thong_tin_tre(ho_ten, ngay_sinh, gioi_tinh, ten_phu_huynh, sdt_phu_huynh, dia_chi_phu_huynh):
    """Kiểm tra & chuẩn hoá dữ liệu nhập của trẻ. Trả về dict đã làm sạch."""
    ho_ten = (ho_ten or "").strip()
    ten_phu_huynh = (ten_phu_huynh or "").strip()
    sdt = (sdt_phu_huynh or "").strip().replace(" ", "")
    dia_chi = (dia_chi_phu_huynh or "").strip()

    if not ho_ten or not ten_phu_huynh or not sdt or not ngay_sinh or not gioi_tinh:
        raise ValueError("Vui lòng nhập đầy đủ thông tin bắt buộc.")
    if len(ho_ten) > 100 or len(ten_phu_huynh) > 100 or len(dia_chi) > 200:
        raise ValueError("Họ tên / địa chỉ quá dài.")
    if not SDT_HOP_LE.match(sdt):
        raise ValueError("Số điện thoại phải gồm 10 chữ số và bắt đầu bằng 0.")
    if not isinstance(gioi_tinh, GioiTinh):
        raise ValueError("Giới tính không hợp lệ.")

    hom_nay = date.today()
    if ngay_sinh > hom_nay:
        raise ValueError("Ngày sinh không được ở tương lai.")
    if _tinh_tuoi(ngay_sinh, hom_nay) >= TUOI_TOI_DA:
        raise ValueError(f"Trẻ phải dưới {TUOI_TOI_DA} tuổi.")

    return {"ho_ten": ho_ten, "ngay_sinh": ngay_sinh, "gioi_tinh": gioi_tinh,
            "ten_phu_huynh": ten_phu_huynh, "sdt_phu_huynh": sdt, "dia_chi_phu_huynh": dia_chi}


def _kiem_tra_con_cho(lop: Lop):
    gioi_han = lay_si_so_toi_da()
    if dem_si_so(lop.id) >= gioi_han:
        raise ValueError(f"Lớp {lop.ten_lop} đã đủ sĩ số tối đa ({gioi_han} trẻ).")


def uc2_them_tre(lop_id: int, ho_ten: str, ngay_sinh: date, gioi_tinh: GioiTinh,
                 ten_phu_huynh: str, sdt_phu_huynh: str, dia_chi_phu_huynh: str = "",
                 dang_ky_ban_tru: bool = False, bo_qua_canh_bao_trung: bool = False):
    lop = db.session.get(Lop, lop_id)
    if not lop:
        raise ValueError("Lớp học không tồn tại.")
    _kiem_tra_con_cho(lop)
    du_lieu = _kiem_tra_thong_tin_tre(ho_ten, ngay_sinh, gioi_tinh, ten_phu_huynh,
                                      sdt_phu_huynh, dia_chi_phu_huynh)

    # Trùng số điện thoại phụ huynh -> hỏi giáo viên có muốn tiếp tục không (anh/chị em ruột).
    tre_trung = Tre.query.filter_by(sdt_phu_huynh=du_lieu["sdt_phu_huynh"],
                                    trang_thai=TrangThaiTre.DANG_HOC).first()
    if tre_trung and not bo_qua_canh_bao_trung:
        return {"can_xac_nhan_trung": True, "tre_trung": tre_trung}

    tre = Tre(**du_lieu, lop_id=lop_id, dang_ky_ban_tru=bool(dang_ky_ban_tru),
              trang_thai=TrangThaiTre.DANG_HOC)
    db.session.add(tre)
    db.session.commit()
    return {"can_xac_nhan_trung": False, "tre": tre}


def uc2_sua_tre(tre_id: int, ho_ten: str, ngay_sinh: date, gioi_tinh: GioiTinh,
                ten_phu_huynh: str, sdt_phu_huynh: str, dia_chi_phu_huynh: str = "",
                dang_ky_ban_tru: bool = False):
    tre = db.session.get(Tre, tre_id)
    if not tre or tre.trang_thai != TrangThaiTre.DANG_HOC:
        raise ValueError("Không tìm thấy trẻ.")
    du_lieu = _kiem_tra_thong_tin_tre(ho_ten, ngay_sinh, gioi_tinh, ten_phu_huynh,
                                      sdt_phu_huynh, dia_chi_phu_huynh)
    for truong, gia_tri in du_lieu.items():
        setattr(tre, truong, gia_tri)
    tre.dang_ky_ban_tru = bool(dang_ky_ban_tru)
    db.session.commit()
    return tre


def uc2_xoa_tre(tre_id: int):
    """Xoá mềm: chuyển trạng thái Đã nghỉ, giữ lại hoá đơn và hồ sơ sức khoẻ."""
    tre = db.session.get(Tre, tre_id)
    if not tre or tre.trang_thai != TrangThaiTre.DANG_HOC:
        raise ValueError("Không tìm thấy trẻ.")
    tre.trang_thai = TrangThaiTre.DA_NGHI
    db.session.commit()
    return tre


def uc2_chuyen_lop(tre_id: int, lop_moi_id: int):
    tre = db.session.get(Tre, tre_id)
    if not tre or tre.trang_thai != TrangThaiTre.DANG_HOC:
        raise ValueError("Không tìm thấy trẻ.")
    lop_moi = db.session.get(Lop, lop_moi_id)
    if not lop_moi:
        raise ValueError("Lớp học không tồn tại.")
    if lop_moi.id == tre.lop_id:
        raise ValueError("Trẻ đang học ở lớp này rồi.")
    _kiem_tra_con_cho(lop_moi)
    tre.lop_id = lop_moi.id
    db.session.commit()
    return tre


# =====================================================================
# UC_3: GHI NHẬN SỨC KHOẺ HẰNG NGÀY
# =====================================================================
def uc3_ghi_nhan_suc_khoe(tre_id: int, can_nang, nhiet_do, ghi_chu: str = "",
                          ngay_ghi_nhan: date | None = None):
    tre = db.session.get(Tre, tre_id)
    if not tre or tre.trang_thai != TrangThaiTre.DANG_HOC:
        raise ValueError("Không tìm thấy trẻ.")

    cn = _chuyen_so(can_nang, "Cân nặng")
    nd = _chuyen_so(nhiet_do, "Nhiệt độ")
    if cn <= 0 or cn >= 100:
        raise ValueError("Cân nặng phải lớn hơn 0 và nhỏ hơn 100 kg.")
    if nd < 34 or nd > 45:
        raise ValueError("Nhiệt độ phải trong khoảng 34–45°C.")
    ghi_chu = (ghi_chu or "").strip()
    if len(ghi_chu) > 255:
        raise ValueError("Ghi chú tối đa 255 ký tự.")

    ngay = ngay_ghi_nhan or date.today()
    if ngay > date.today():
        raise ValueError("Không thể ghi nhận sức khoẻ cho ngày trong tương lai.")

    canh_bao_sot = nd > lay_gia_tri_quy_dinh(MaQuyDinh.NGUONG_SOT)

    # Đã có bản ghi trong ngày -> cập nhật, không tạo bản ghi thứ 2.
    ban_ghi = HoSoSucKhoe.query.filter_by(tre_id=tre_id, ngay_ghi_nhan=ngay).first()
    la_cap_nhat = ban_ghi is not None
    if not ban_ghi:
        ban_ghi = HoSoSucKhoe(tre_id=tre_id, ngay_ghi_nhan=ngay)
        db.session.add(ban_ghi)
    ban_ghi.can_nang = cn.quantize(Decimal("0.01"))
    ban_ghi.nhiet_do = nd.quantize(Decimal("0.1"))
    ban_ghi.ghi_chu = ghi_chu
    ban_ghi.canh_bao_sot = canh_bao_sot
    db.session.commit()

    return {
        "ban_ghi": ban_ghi,
        "la_cap_nhat": la_cap_nhat,
        "canh_bao_sot": canh_bao_sot,
        "lien_he_phu_huynh": {"ho_ten_tre": tre.ho_ten, "ten_phu_huynh": tre.ten_phu_huynh,
                              "sdt_phu_huynh": tre.sdt_phu_huynh} if canh_bao_sot else None,
    }


def uc3_danh_sach_suc_khoe(lop_id: int, ngay: date):
    """Danh sách trẻ đang học của lớp kèm bản ghi sức khoẻ trong ngày (1 truy vấn, outer join)."""
    rows = (db.session.query(Tre, HoSoSucKhoe)
            .outerjoin(HoSoSucKhoe, (HoSoSucKhoe.tre_id == Tre.id) & (HoSoSucKhoe.ngay_ghi_nhan == ngay))
            .filter(Tre.lop_id == lop_id, Tre.trang_thai == TrangThaiTre.DANG_HOC)
            .order_by(Tre.id).all())
    return [{"tre": tre, "ho_so": hs} for tre, hs in rows]


# =====================================================================
# UC_4: THU HỌC PHÍ & XUẤT HOÁ ĐƠN
# =====================================================================
def tinh_khoan_thu_thang(co_an_ban_tru: bool, so_ngay_an: int, thang: int, nam: int) -> dict:
    """Công thức tính tiền đặt ở MỘT chỗ: tổng = học phí + đơn giá ăn x số ngày.
    Sau này thêm ưu đãi / phụ phí chỉ cần sửa hàm này."""
    hoc_phi = lay_gia_tri_quy_dinh(MaQuyDinh.HOC_PHI_CO_BAN)
    don_gia_an = lay_gia_tri_quy_dinh(MaQuyDinh.TIEN_AN_NGAY)

    so_ngay = int(so_ngay_an or 0) if co_an_ban_tru else 0
    so_ngay_cua_thang = calendar.monthrange(nam, thang)[1]
    if co_an_ban_tru and not (1 <= so_ngay <= so_ngay_cua_thang):
        raise ValueError(f"Số ngày ăn bán trú phải từ 1 đến {so_ngay_cua_thang}.")

    tien_an = don_gia_an * so_ngay
    return {
        "tien_hoc_phi": hoc_phi,
        "don_gia_an": don_gia_an if co_an_ban_tru else Decimal("0"),
        "so_ngay_an": so_ngay,
        "tien_an": tien_an,
        "tong_tien": hoc_phi + tien_an,
    }


def _kiem_tra_ky_thu(thang, nam):
    thang, nam = int(thang), int(nam)
    if not 1 <= thang <= 12:
        raise ValueError("Tháng thu phải nằm trong khoảng 1–12.")
    if not 2000 <= nam <= 2100:
        raise ValueError("Năm thu không hợp lệ.")
    return thang, nam


def lay_hoa_don(tre_id: int, thang: int, nam: int):
    return HoaDon.query.filter_by(tre_id=tre_id, thang=thang, nam=nam).first()


def uc4_thu_hoc_phi(tre_id: int, giao_vien_id: int, thang: int, nam: int, co_an_ban_tru: bool,
                    so_ngay_an: int, hinh_thuc_thanh_toan: HinhThucThanhToan):
    thang, nam = _kiem_tra_ky_thu(thang, nam)
    tre = db.session.get(Tre, tre_id)
    if not tre or tre.trang_thai != TrangThaiTre.DANG_HOC:
        raise ValueError("Không tìm thấy trẻ đang học.")
    giao_vien = db.session.get(TaiKhoan, giao_vien_id)
    if not giao_vien or giao_vien.vai_tro != VaiTroEnum.GIAO_VIEN:
        raise ValueError("Chỉ giáo viên mới được lập hoá đơn.")
    if not isinstance(hinh_thuc_thanh_toan, HinhThucThanhToan):
        raise ValueError("Hình thức thanh toán không hợp lệ.")

    hoa_don_cu = lay_hoa_don(tre_id, thang, nam)
    if hoa_don_cu:
        raise ValueError(f"Trẻ đã đóng học phí tháng {thang}/{nam} (Mã HĐ: {hoa_don_cu.ma_hoa_don}).")

    tien = tinh_khoan_thu_thang(co_an_ban_tru, so_ngay_an, thang, nam)
    hoa_don = HoaDon(ma_hoa_don=f"HD{nam}{thang:02d}-{uuid4().hex[:8].upper()}",
                     tre_id=tre_id, giao_vien_id=giao_vien_id, thang=thang, nam=nam,
                     hinh_thuc_thanh_toan=hinh_thuc_thanh_toan, **tien)
    db.session.add(hoa_don)
    try:
        db.session.commit()
    except IntegrityError:  # 2 người thu cùng lúc -> ràng buộc UNIQUE ở CSDL chặn lại
        db.session.rollback()
        raise ValueError(f"Trẻ đã đóng học phí tháng {thang}/{nam}.")
    return hoa_don


# =====================================================================
# UC_5: TRA CỨU TRẺ ĐÃ / CHƯA ĐÓNG HỌC PHÍ
# =====================================================================
def uc5_tra_cuu_hoc_phi(thang: int, nam: int, lop_id: int | None = None,
                        da_dong: bool | None = None, kw: str | None = None):
    thang, nam = _kiem_tra_ky_thu(thang, nam)
    hoc_phi_co_ban = lay_gia_tri_quy_dinh(MaQuyDinh.HOC_PHI_CO_BAN)

    query = (db.session.query(Tre, Lop.ten_lop, HoaDon)
             .join(Lop, Lop.id == Tre.lop_id)
             .outerjoin(HoaDon, (HoaDon.tre_id == Tre.id) & (HoaDon.thang == thang) & (HoaDon.nam == nam))
             .filter(Tre.trang_thai == TrangThaiTre.DANG_HOC))
    if lop_id:
        query = query.filter(Tre.lop_id == lop_id)
    if kw and kw.strip():
        query = query.filter(Tre.ho_ten.ilike(f"%{kw.strip()}%"))
    if da_dong is True:
        query = query.filter(HoaDon.id.isnot(None))
    elif da_dong is False:
        query = query.filter(HoaDon.id.is_(None))

    items, tong_da_thu, tong_con_no = [], Decimal("0"), Decimal("0")
    for tre, ten_lop, hd in query.order_by(Lop.id, Tre.ho_ten).all():
        so_tien_da_dong = Decimal(hd.tong_tien) if hd else Decimal("0")
        con_no = Decimal("0") if hd else hoc_phi_co_ban
        tong_da_thu += so_tien_da_dong
        tong_con_no += con_no
        items.append({"tre_id": tre.id, "ho_ten": tre.ho_ten, "ten_lop": ten_lop,
                      "sdt_phu_huynh": tre.sdt_phu_huynh, "da_dong": hd is not None,
                      "so_tien_da_dong": so_tien_da_dong, "con_no": con_no,
                      "ma_hoa_don": hd.ma_hoa_don if hd else None, "hoa_don_id": hd.id if hd else None})
    return {"thang": thang, "nam": nam, "tong_so_tre": len(items),
            "tong_da_thu": tong_da_thu, "tong_con_no": tong_con_no, "danh_sach": items}


# =====================================================================
# UC_6: THỐNG KÊ – các truy vấn GROUP BY (1 truy vấn / báo cáo, không N+1)
# =====================================================================
def uc6_thong_ke_si_so():
    toi_da = lay_si_so_toi_da()
    rows = (db.session.query(Lop.id, Lop.ten_lop, func.count(Tre.id).label("hien_co"))
            .outerjoin(Tre, (Tre.lop_id == Lop.id) & (Tre.trang_thai == TrangThaiTre.DANG_HOC))
            .group_by(Lop.id, Lop.ten_lop).order_by(Lop.id).all())
    return [{"lop_id": r.id, "ten_lop": r.ten_lop, "hien_co": r.hien_co, "si_so_toi_da": toi_da,
             "con_trong": max(0, toi_da - r.hien_co)} for r in rows]


def uc6_thong_ke_doanh_thu_thang(thang: int, nam: int):
    thang, nam = _kiem_tra_ky_thu(thang, nam)
    rows = (db.session.query(Lop.ten_lop,
                             func.count(HoaDon.id),
                             func.coalesce(func.sum(HoaDon.tien_hoc_phi), 0),
                             func.coalesce(func.sum(HoaDon.tien_an), 0),
                             func.coalesce(func.sum(HoaDon.tong_tien), 0))
            .join(Tre, Tre.id == HoaDon.tre_id).join(Lop, Lop.id == Tre.lop_id)
            .filter(HoaDon.thang == thang, HoaDon.nam == nam)
            .group_by(Lop.id, Lop.ten_lop).order_by(Lop.id).all())
    chi_tiet = [{"ten_lop": r[0], "so_hoa_don": r[1], "tong_hoc_phi": Decimal(r[2]),
                 "tong_tien_an": Decimal(r[3]), "tong_thu": Decimal(r[4])} for r in rows]
    return {
        "thang": thang, "nam": nam, "chi_tiet": chi_tiet,
        "so_hoa_don": sum(c["so_hoa_don"] for c in chi_tiet),
        "tong_hoc_phi": sum((c["tong_hoc_phi"] for c in chi_tiet), Decimal("0")),
        "tong_tien_an": sum((c["tong_tien_an"] for c in chi_tiet), Decimal("0")),
        "tong_thu": sum((c["tong_thu"] for c in chi_tiet), Decimal("0")),
    }


def uc6_thong_ke_ty_le_gioi_tinh(lop_id: int | None = None):
    query = (db.session.query(Tre.gioi_tinh, func.count(Tre.id))
             .filter(Tre.trang_thai == TrangThaiTre.DANG_HOC))
    if lop_id:
        query = query.filter(Tre.lop_id == lop_id)
    dem = dict(query.group_by(Tre.gioi_tinh).all())
    so_nam, so_nu = dem.get(GioiTinh.NAM, 0), dem.get(GioiTinh.NU, 0)
    tong = so_nam + so_nu
    return {
        "tong": tong,
        "nam": {"so_luong": so_nam, "ty_le": round(so_nam * 100 / tong, 2) if tong else 0},
        "nu": {"so_luong": so_nu, "ty_le": round(so_nu * 100 / tong, 2) if tong else 0},
    }


# =====================================================================
# UC_7: THAY ĐỔI QUY ĐỊNH (có lưu lịch sử)
# =====================================================================
def uc7_thay_doi_quy_dinh(ma_quy_dinh: str, gia_tri_moi, quan_tri_vien_id: int):
    try:
        ma = MaQuyDinh(ma_quy_dinh)
    except ValueError:
        raise ValueError(f"Không tìm thấy quy định {ma_quy_dinh}.")
    qd = QuyDinh.query.filter_by(ma_quy_dinh=ma.value).first()
    if not qd:
        raise ValueError(f"Không tìm thấy quy định {ma_quy_dinh}.")
    qtv = db.session.get(TaiKhoan, quan_tri_vien_id)
    if not qtv or qtv.vai_tro != VaiTroEnum.QUAN_TRI_VIEN:
        raise ValueError("Chỉ quản trị viên mới được thay đổi quy định.")

    moi = _chuyen_so(gia_tri_moi, qd.ten_quy_dinh)
    nho_nhat, lon_nhat, so_nguyen = RANG_BUOC_QUY_DINH[ma]
    if so_nguyen and moi != moi.to_integral_value():
        raise ValueError(f"{qd.ten_quy_dinh} phải là số nguyên.")
    if not nho_nhat <= moi <= lon_nhat:
        raise ValueError(f"{qd.ten_quy_dinh} phải trong khoảng {nho_nhat:,} – {lon_nhat:,} {qd.don_vi}.")
    moi = moi.quantize(Decimal("0.01"))

    cu = Decimal(qd.gia_tri)
    if moi == cu:
        raise ValueError("Giá trị mới trùng với giá trị hiện hành.")

    qd.gia_tri = moi
    qd.ngay_hieu_luc = datetime.now()
    lich_su = LichSuQuyDinh(quy_dinh_id=qd.id, quan_tri_vien_id=qtv.id, gia_tri_cu=cu, gia_tri_moi=moi)
    db.session.add(lich_su)
    db.session.commit()
    return {"quy_dinh": qd, "lich_su": lich_su}


# =====================================================================
# Trang chủ
# =====================================================================
def load_features(vai_tro: VaiTroEnum | None = None):
    with open(FEATURES_PATH, encoding="utf-8") as f:
        features = json.load(f)
    if vai_tro is None:
        return features
    return [ft for ft in features if vai_tro.name in ft.get("roles", [])]
