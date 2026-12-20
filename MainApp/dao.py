import json
from pathlib import Path
from MainApp import db
from MainApp.data.enums import VaiTroEnum, GioiTinh, TrangThaiTre, LoaiQuyDinh, HinhThucThanhToan
from MainApp.models import TaiKhoan, GiaoVien, Lop, Tre, HoSoSucKhoe, QuyDinh, LichSuQuyDinh, HoaDon
from datetime import date, datetime
from decimal import Decimal
from sqlalchemy import func
from uuid import uuid4

BASE_DIR = Path(__file__).resolve().parent
FEATURES_PATH = BASE_DIR / "data" / "features.json"


def _lay_gia_tri_quy_dinh(ma_quy_dinh: str, mac_dinh: str) -> Decimal:
    """Lấy giá trị quy định hiện hành dưới dạng Decimal chính xác."""
    qd = QuyDinh.query.filter_by(ma_quy_dinh=ma_quy_dinh).first()
    return Decimal(str(qd.gia_tri)) if qd else Decimal(mac_dinh)


def _tinh_khoan_thu_thang(co_an_ban_tru: bool, so_ngay_an: int) -> dict:
    """Helper tách riêng công thức tính học phí & tiền ăn để dễ mở rộng ưu đãi/phụ phí."""
    tien_hoc_phi = _lay_gia_tri_quy_dinh("HOC_PHI_CO_BAN", "1500000.00")
    don_gia_an = _lay_gia_tri_quy_dinh("TIEN_AN_NGAY", "35000.00")

    so_ngay = int(so_ngay_an) if co_an_ban_tru else 0
    if co_an_ban_tru and so_ngay <= 0:
        raise ValueError("Số ngày ăn bán trú phải lớn hơn 0.")

    tien_an = don_gia_an * so_ngay
    return {
        "so_ngay_an": so_ngay,
        "tien_hoc_phi": tien_hoc_phi,
        "tien_an": tien_an,
        "tong_tien": tien_hoc_phi + tien_an,
    }


def uc2_danh_sach_tre(lop_id: int, kw: str | None = None):
    lop = Lop.query.get_or_404(lop_id)
    query = Tre.query.filter_by(lop_id=lop_id, trang_thai=TrangThaiTre.DANG_HOC)

    if kw:
        pattern = f"%{kw.strip()}%"
        query = query.filter(
            db.or_(
                Tre.ho_ten.ilike(pattern),
                Tre.ten_phu_huynh.ilike(pattern),
                Tre.sdt_phu_huynh.ilike(pattern),
            )
        )

    ds_tre = query.order_by(Tre.id.asc()).all()
    return {
        "lop": lop,
        "si_so_hien_tai": len(ds_tre),
        "si_so_toi_da": lop.si_so_toi_da,
        "danh_sach": ds_tre,
    }


def uc2_them_tre(
        lop_id: int,
        ho_ten: str,
        ngay_sinh: date,
        gioi_tinh: GioiTinh,
        ten_phu_huynh: str,
        sdt_phu_huynh: str,
        dia_chi_phu_huynh: str = "",
        bo_qua_canh_bao_trung: bool = False,
):
    lop = Lop.query.get(lop_id)
    if not lop:
        raise ValueError("Lớp học không tồn tại.")

    si_so_hien_tai = Tre.query.filter_by(
        lop_id=lop_id, trang_thai=TrangThaiTre.DANG_HOC
    ).count()
    si_so_quy_dinh = int(_lay_gia_tri_quy_dinh("SI_SO_TOI_DA", str(lop.si_so_toi_da)))
    gioi_han = min(lop.si_so_toi_da, si_so_quy_dinh)
    if si_so_hien_tai >= gioi_han:
        raise ValueError(f"Lớp {lop.ten_lop} đã đủ sĩ số tối đa ({gioi_han} trẻ).")

    sdt = sdt_phu_huynh.strip()
    if not ho_ten.strip() or not ten_phu_huynh.strip() or not sdt:
        raise ValueError("Vui lòng nhập đầy đủ thông tin bắt buộc.")

    tre_trung = Tre.query.filter_by(sdt_phu_huynh=sdt).first()
    if tre_trung and not bo_qua_canh_bao_trung:
        return {"can_xac_nhan_trung": True, "tre_trung": tre_trung}

    tre = Tre(
        ho_ten=ho_ten.strip(),
        ngay_sinh=ngay_sinh,
        gioi_tinh=gioi_tinh,
        ten_phu_huynh=ten_phu_huynh.strip(),
        sdt_phu_huynh=sdt,
        dia_chi_phu_huynh=dia_chi_phu_huynh.strip(),
        lop_id=lop_id,
        trang_thai=TrangThaiTre.DANG_HOC,
    )
    db.session.add(tre)
    db.session.commit()
    return {"can_xac_nhan_trung": False, "tre": tre}


def uc2_xoa_tre(tre_id: int):
    tre = Tre.query.get(tre_id)
    if not tre:
        raise ValueError("Không tìm thấy trẻ.")
    tre.trang_thai = TrangThaiTre.DA_NGHI
    db.session.commit()
    return tre


def uc2_sua_tre(tre_id: int,ho_ten: str,ngay_sinh,gioi_tinh: GioiTinh,ten_phu_huynh: str,sdt_phu_huynh: str,dia_chi_phu_huynh: str = "", ):
    tre = db.session.get(Tre, tre_id)
    if not tre:
        raise ValueError("Không tìm thấy trẻ.")
    try:
        tre.ho_ten = ho_ten.strip()
        tre.ngay_sinh = ngay_sinh
        tre.gioi_tinh = gioi_tinh
        tre.ten_phu_huynh = ten_phu_huynh.strip()
        tre.sdt_phu_huynh = sdt_phu_huynh.strip()
        tre.dia_chi_phu_huynh = (dia_chi_phu_huynh or "").strip()
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise
    return tre


# =====================================================================
# UC_3: GHI NHẬN SỨC KHỎE HÀNG NGÀY
# =====================================================================
def uc3_ghi_nhan_suc_khoe(
        tre_id: int,
        can_nang: float | Decimal,
        nhiet_do: float | Decimal,
        ghi_chu: str = "",
        ngay_ghi_nhan: date | None = None,
        cho_phep_cap_nhat: bool = True,
):
    tre = Tre.query.get(tre_id)
    if not tre:
        raise ValueError("Không tìm thấy trẻ.")

    cn = Decimal(str(can_nang))
    nd = Decimal(str(nhiet_do))
    if cn <= 0 or nd < Decimal("34") or nd > Decimal("45"):
        raise ValueError("Cân nặng phải > 0 và nhiệt độ trong khoảng 34–45°C.")

    ngay = ngay_ghi_nhan or date.today()
    nguong_sot = _lay_gia_tri_quy_dinh("NGUONG_SOT", "37.50")
    canh_bao_sot = nd > nguong_sot

    ban_ghi = HoSoSucKhoe.query.filter_by(tre_id=tre_id, ngay_ghi_nhan=ngay).first()
    if ban_ghi:
        if not cho_phep_cap_nhat:
            raise ValueError("Trẻ đã có bản ghi sức khỏe trong ngày.")
        ban_ghi.can_nang = cn
        ban_ghi.nhiet_do = nd
        ban_ghi.ghi_chu = ghi_chu
        ban_ghi.canh_bao_sot = canh_bao_sot
    else:
        ban_ghi = HoSoSucKhoe(
            tre_id=tre_id,
            ngay_ghi_nhan=ngay,
            can_nang=cn,
            nhiet_do=nd,
            ghi_chu=ghi_chu,
            canh_bao_sot=canh_bao_sot,
        )
        db.session.add(ban_ghi)

    db.session.commit()
    return {
        "ban_ghi": ban_ghi,
        "canh_bao_sot": canh_bao_sot,
        "lien_he_phu_huynh": {
            "ho_ten_tre": tre.ho_ten,
            "ten_phu_huynh": tre.ten_phu_huynh,
            "sdt_phu_huynh": tre.sdt_phu_huynh,
        }
        if canh_bao_sot
        else None,
    }


# =====================================================================
# UC_4: THU HỌC PHÍ & XUẤT HÓA ĐƠN
# =====================================================================
def uc4_thu_hoc_phi(
        tre_id: int,
        giao_vien_id: int,
        thang: int,
        nam: int,
        co_an_ban_tru: bool,
        so_ngay_an: int,
        hinh_thuc_thanh_toan: HinhThucThanhToan,
):
    if not (1 <= int(thang) <= 12):
        raise ValueError("Tháng thu phải nằm trong khoảng 1–12.")

    tre = Tre.query.get(tre_id)
    if not tre:
        raise ValueError("Không tìm thấy trẻ.")

    hoa_don_cu = HoaDon.query.filter_by(tre_id=tre_id, thang=thang, nam=nam).first()
    if hoa_don_cu:
        raise ValueError(
            f"Trẻ đã đóng học phí tháng {thang}/{nam} (Mã HĐ: {hoa_don_cu.ma_hoa_don})."
        )

    qd_hp = QuyDinh.query.filter_by(ma_quy_dinh="HOC_PHI_CO_BAN").first()
    chi_tiet = _tinh_khoan_thu_thang(co_an_ban_tru, so_ngay_an)

    hoa_don = HoaDon(
        ma_hoa_don=f"HD{nam}{thang:02d}-{uuid4().hex[:6].upper()}",
        tre_id=tre_id,
        giao_vien_id=giao_vien_id,
        quy_dinh_id=qd_hp.id if qd_hp else None,
        thang=thang,
        nam=nam,
        so_ngay_an=chi_tiet["so_ngay_an"],
        tien_hoc_phi=chi_tiet["tien_hoc_phi"],
        tien_an=chi_tiet["tien_an"],
        tong_tien=chi_tiet["tong_tien"],
        hinh_thuc_thanh_toan=hinh_thuc_thanh_toan,
        da_thanh_toan=True,
    )
    db.session.add(hoa_don)
    db.session.commit()
    return hoa_don


# =====================================================================
# UC_5: TÌM KIẾM / LẬP DANH SÁCH TRẺ ĐÃ ĐÓNG HOẶC CHƯA ĐÓNG HỌC PHÍ
# =====================================================================
def uc5_tra_cuu_hoc_phi(
        thang: int,
        nam: int,
        lop_id: int | None = None,
        da_dong: bool | None = None,
        kw: str | None = None,
):
    hoc_phi_co_ban = _lay_gia_tri_quy_dinh("HOC_PHI_CO_BAN", "1500000.00")

    query = (
        db.session.query(Tre, Lop.ten_lop, HoaDon)
        .join(Lop, Lop.id == Tre.lop_id)
        .outerjoin(
            HoaDon,
            (HoaDon.tre_id == Tre.id)
            & (HoaDon.thang == thang)
            & (HoaDon.nam == nam),
        )
        .filter(Tre.trang_thai == TrangThaiTre.DANG_HOC)
    )

    if lop_id:
        query = query.filter(Tre.lop_id == lop_id)
    if kw:
        query = query.filter(Tre.ho_ten.ilike(f"%{kw.strip()}%"))
    if da_dong is True:
        query = query.filter(HoaDon.id.isnot(None), HoaDon.da_thanh_toan.is_(True))
    elif da_dong is False:
        query = query.filter(
            db.or_(HoaDon.id.is_(None), HoaDon.da_thanh_toan.is_(False))
        )

    rows = query.order_by(Lop.id.asc(), Tre.ho_ten.asc()).all()
    items = []
    tong_da_thu = Decimal("0.00")
    tong_du_kien_chua_dong = Decimal("0.00")

    for tre, ten_lop, hd in rows:
        trang_thai_dong = bool(hd and hd.da_thanh_toan)
        da_dong_tien = Decimal(str(hd.tong_tien)) if trang_thai_dong else Decimal("0.00")
        con_no = Decimal("0.00") if trang_thai_dong else hoc_phi_co_ban

        tong_da_thu += da_dong_tien
        tong_du_kien_chua_dong += con_no

        items.append(
            {
                "tre_id": tre.id,
                "ho_ten": tre.ho_ten,
                "ten_lop": ten_lop,
                "trang_thai": "DA_DONG" if trang_thai_dong else "CHUA_DONG",
                "so_tien_da_dong": float(da_dong_tien),
                "con_no_co_ban": float(con_no),
                "ma_hoa_don": hd.ma_hoa_don if hd else None,
            }
        )

    return {
        "tong_so_tre": len(items),
        "tong_da_thu": float(tong_da_thu),
        "tong_con_no_co_ban": float(tong_du_kien_chua_dong),
        "items": items,
    }


# =====================================================================
# UC_6: THỐNG KÊ – BÁO CÁO (1 QUERY, KHÔNG N+1)
# =====================================================================
def uc6_thong_ke_si_so():
    si_so_quy_dinh = int(_lay_gia_tri_quy_dinh("SI_SO_TOI_DA", "25"))
    rows = (
        db.session.query(
            Lop.id,
            Lop.ten_lop,
            Lop.si_so_toi_da,
            func.count(Tre.id).label("hien_co"),
        )
        .outerjoin(
            Tre,
            (Tre.lop_id == Lop.id) & (Tre.trang_thai == TrangThaiTre.DANG_HOC),
        )
        .group_by(Lop.id, Lop.ten_lop, Lop.si_so_toi_da)
        .order_by(Lop.id.asc())
        .all()
    )
    return [
        {
            "lop_id": r.id,
            "ten_lop": r.ten_lop,
            "hien_co": r.hien_co,
            "si_so_toi_da": min(r.si_so_toi_da, si_so_quy_dinh),
            "con_trong": max(0, min(r.si_so_toi_da, si_so_quy_dinh) - r.hien_co),
        }
        for r in rows
    ]


def uc6_thong_ke_doanh_thu_thang(thang: int, nam: int):
    row = (
        db.session.query(
            func.coalesce(func.sum(HoaDon.tien_hoc_phi), 0),
            func.coalesce(func.sum(HoaDon.tien_an), 0),
            func.coalesce(func.sum(HoaDon.tong_tien), 0),
        )
        .filter(
            HoaDon.thang == thang,
            HoaDon.nam == nam,
            HoaDon.da_thanh_toan.is_(True),
        )
        .first()
    )
    return {
        "thang": thang,
        "nam": nam,
        "tong_hoc_phi": float(row[0]),
        "tong_tien_an": float(row[1]),
        "tong_thu": float(row[2]),
    }


def uc6_thong_ke_ty_le_gioi_tinh(lop_id: int | None = None):
    query = db.session.query(
        Tre.gioi_tinh,
        func.count(Tre.id).label("so_luong"),
    ).filter(Tre.trang_thai == TrangThaiTre.DANG_HOC)

    if lop_id:
        query = query.filter(Tre.lop_id == lop_id)

    dem = {gt: sl for gt, sl in query.group_by(Tre.gioi_tinh).all()}
    nam_cnt = dem.get(GioiTinh.NAM, 0)
    nu_cnt = dem.get(GioiTinh.NU, 0)
    tong = nam_cnt + nu_cnt

    return {
        "tong": tong,
        "nam": {"so_luong": nam_cnt, "ty_le": round(nam_cnt * 100 / tong, 2) if tong else 0.0},
        "nu": {"so_luong": nu_cnt, "ty_le": round(nu_cnt * 100 / tong, 2) if tong else 0.0},
    }


# =====================================================================
# UC_7: THAY ĐỔI QUY ĐỊNH (KHÔNG GHI ĐÈ CỨNG LỚP CŨ)
# =====================================================================
def uc7_thay_doi_quy_dinh(
        ma_quy_dinh: str,
        gia_tri_moi: float | Decimal,
        quan_tri_vien_id: int,
):
    moi = Decimal(str(gia_tri_moi))
    if moi <= 0:
        raise ValueError("Giá trị quy định phải lớn hơn 0.")

    qd = QuyDinh.query.filter_by(ma_quy_dinh=ma_quy_dinh).first()
    if not qd:
        raise ValueError(f"Không tìm thấy quy định {ma_quy_dinh}.")

    gia_tri_cu = Decimal(str(qd.gia_tri))
    qd.gia_tri = moi
    qd.ngay_hieu_luc = datetime.utcnow()

    lich_su = LichSuQuyDinh(
        quy_dinh_id=qd.id,
        quan_tri_vien_id=quan_tri_vien_id,
        gia_tri_cu=gia_tri_cu,
        gia_tri_moi=moi,
    )
    db.session.add(lich_su)
    db.session.commit()
    return {"quy_dinh": qd, "lich_su": lich_su}


def lay_danh_sach_lop():
    return Lop.query.order_by(Lop.id.asc()).all()


def load_features(feat=None):
    with open(FEATURES_PATH, encoding="utf-8") as f:
        feat = json.load(f)

        return feat
