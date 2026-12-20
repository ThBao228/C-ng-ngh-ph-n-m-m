"""Các lớp model (ORM) – ánh xạ 1-1 với lược đồ CSDL trong báo cáo.

Ghi chú chọn kiểu dữ liệu:
- Tiền dùng Numeric(12, 2) (DECIMAL) để không bị sai số như FLOAT/DOUBLE.
- Ngày dùng Date, thời điểm dùng DateTime.
- Số điện thoại dùng String để giữ số 0 ở đầu.
- Giá trị có tập cố định (giới tính, vai trò, ...) dùng Enum.
"""
from datetime import date, datetime
from decimal import Decimal

from flask_login import UserMixin
from sqlalchemy import CheckConstraint, Index, UniqueConstraint
from werkzeug.security import check_password_hash, generate_password_hash

from MainApp import app, db
from MainApp.data.enums import GioiTinh, HinhThucThanhToan, TrangThaiTre, VaiTroEnum


# ---------------------------------------------------------------------------
# Tài khoản (kế thừa: GiaoVien, QuanTriVien)
# ---------------------------------------------------------------------------
class TaiKhoan(db.Model, UserMixin):
    __tablename__ = "tai_khoan"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    ho_ten = db.Column(db.String(100), nullable=False)
    ten_dang_nhap = db.Column(db.String(50), unique=True, nullable=False)
    mat_khau = db.Column(db.String(255), nullable=False)  # chỉ lưu chuỗi đã băm
    vai_tro = db.Column(db.Enum(VaiTroEnum), nullable=False)
    dang_hoat_dong = db.Column(db.Boolean, default=True, nullable=False)

    __mapper_args__ = {"polymorphic_on": vai_tro}

    def dat_mat_khau(self, mat_khau: str):
        self.mat_khau = generate_password_hash(mat_khau)

    def kiem_tra_mat_khau(self, mat_khau: str) -> bool:
        return check_password_hash(self.mat_khau, mat_khau)

    @property
    def is_active(self) -> bool:
        return bool(self.dang_hoat_dong)

    def __str__(self):
        return self.ho_ten


class GiaoVien(TaiKhoan):
    __tablename__ = "giao_vien"

    id = db.Column(db.Integer, db.ForeignKey("tai_khoan.id", ondelete="CASCADE"), primary_key=True)
    so_dien_thoai = db.Column(db.String(15), nullable=True)
    email = db.Column(db.String(100), nullable=True)

    ds_lop = db.relationship("Lop", backref="giao_vien", lazy=True)
    ds_hoa_don = db.relationship("HoaDon", backref="giao_vien", lazy=True)

    __mapper_args__ = {"polymorphic_identity": VaiTroEnum.GIAO_VIEN}


class QuanTriVien(TaiKhoan):
    __tablename__ = "quan_tri_vien"

    id = db.Column(db.Integer, db.ForeignKey("tai_khoan.id", ondelete="CASCADE"), primary_key=True)
    chuc_vu = db.Column(db.String(100), nullable=True)

    ds_lich_su_quy_dinh = db.relationship("LichSuQuyDinh", backref="quan_tri_vien", lazy=True)

    __mapper_args__ = {"polymorphic_identity": VaiTroEnum.QUAN_TRI_VIEN}


# ---------------------------------------------------------------------------
# Lớp – Trẻ – Hồ sơ sức khoẻ
# ---------------------------------------------------------------------------
class Lop(db.Model):
    """Lớp học. Sĩ số tối đa KHÔNG lưu ở đây mà lấy từ quy định SI_SO_TOI_DA
    (một nguồn dữ liệu duy nhất, quản trị viên đổi 1 lần áp dụng cho mọi lớp)."""
    __tablename__ = "lop"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    ten_lop = db.Column(db.String(50), unique=True, nullable=False)
    khoi = db.Column(db.String(30), nullable=False, default="Mầm")
    giao_vien_id = db.Column(db.Integer, db.ForeignKey("giao_vien.id"), nullable=True)

    ds_tre = db.relationship("Tre", backref="lop", lazy=True)

    def __str__(self):
        return self.ten_lop


class Tre(db.Model):
    """Hồ sơ trẻ (thông tin phụ huynh lưu trực tiếp trên trẻ như biểu mẫu của đề)."""
    __tablename__ = "tre"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    ho_ten = db.Column(db.String(100), nullable=False, index=True)
    ngay_sinh = db.Column(db.Date, nullable=False)
    gioi_tinh = db.Column(db.Enum(GioiTinh), nullable=False)
    ten_phu_huynh = db.Column(db.String(100), nullable=False)
    sdt_phu_huynh = db.Column(db.String(15), nullable=False, index=True)
    dia_chi_phu_huynh = db.Column(db.String(200), nullable=False, default="")
    dang_ky_ban_tru = db.Column(db.Boolean, nullable=False, default=False)
    trang_thai = db.Column(db.Enum(TrangThaiTre), nullable=False, default=TrangThaiTre.DANG_HOC)
    lop_id = db.Column(db.Integer, db.ForeignKey("lop.id"), nullable=False)

    # Xoá trẻ = chuyển trạng thái DA_NGHI (xoá mềm) nên hồ sơ sức khoẻ & hoá đơn vẫn còn.
    ds_suc_khoe = db.relationship("HoSoSucKhoe", backref="tre", lazy=True, cascade="all, delete-orphan")
    ds_hoa_don = db.relationship("HoaDon", backref="tre", lazy=True)

    __table_args__ = (
        # Truy vấn hay dùng nhất: "trẻ đang học của lớp X"
        Index("ix_tre_lop_trang_thai", "lop_id", "trang_thai"),
    )

    def __str__(self):
        return self.ho_ten


class HoSoSucKhoe(db.Model):
    """Ghi nhận sức khoẻ: mỗi trẻ tối đa 1 bản ghi / ngày (UC_3)."""
    __tablename__ = "ho_so_suc_khoe"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    tre_id = db.Column(db.Integer, db.ForeignKey("tre.id", ondelete="CASCADE"), nullable=False)
    ngay_ghi_nhan = db.Column(db.Date, nullable=False, default=date.today, index=True)
    can_nang = db.Column(db.Numeric(5, 2), nullable=False)
    nhiet_do = db.Column(db.Numeric(4, 1), nullable=False)
    ghi_chu = db.Column(db.String(255), nullable=False, default="")
    canh_bao_sot = db.Column(db.Boolean, nullable=False, default=False)

    __table_args__ = (
        UniqueConstraint("tre_id", "ngay_ghi_nhan", name="uq_suc_khoe_tre_ngay"),
        CheckConstraint("can_nang > 0", name="ck_sk_can_nang_duong"),
        CheckConstraint("nhiet_do BETWEEN 34 AND 45", name="ck_sk_nhiet_do_hop_le"),
    )


# ---------------------------------------------------------------------------
# Quy định & lịch sử thay đổi (UC_7)
# ---------------------------------------------------------------------------
class QuyDinh(db.Model):
    """Mỗi dòng là 1 tham số quy định (mã – giá trị).
    Thêm quy định mới = thêm dòng, không cần ALTER TABLE."""
    __tablename__ = "quy_dinh"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    ma_quy_dinh = db.Column(db.String(50), unique=True, nullable=False)
    ten_quy_dinh = db.Column(db.String(100), nullable=False)
    gia_tri = db.Column(db.Numeric(12, 2), nullable=False)
    don_vi = db.Column(db.String(20), nullable=False, default="")
    ngay_hieu_luc = db.Column(db.DateTime, nullable=False, default=datetime.now)

    ds_lich_su = db.relationship(
        "LichSuQuyDinh", backref="quy_dinh", lazy=True, order_by="LichSuQuyDinh.thoi_gian_doi.desc()"
    )

    __table_args__ = (CheckConstraint("gia_tri > 0", name="ck_quy_dinh_gia_tri_duong"),)

    def __str__(self):
        return self.ten_quy_dinh


class LichSuQuyDinh(db.Model):
    """Lưu vết: ai đổi, lúc nào, giá trị cũ -> mới."""
    __tablename__ = "lich_su_quy_dinh"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    quy_dinh_id = db.Column(db.Integer, db.ForeignKey("quy_dinh.id"), nullable=False, index=True)
    quan_tri_vien_id = db.Column(db.Integer, db.ForeignKey("quan_tri_vien.id"), nullable=False)
    gia_tri_cu = db.Column(db.Numeric(12, 2), nullable=False)
    gia_tri_moi = db.Column(db.Numeric(12, 2), nullable=False)
    thoi_gian_doi = db.Column(db.DateTime, nullable=False, default=datetime.now)


# ---------------------------------------------------------------------------
# Hoá đơn học phí (UC_4)
# ---------------------------------------------------------------------------
class HoaDon(db.Model):
    """Hoá đơn học phí tháng của 1 trẻ.

    Đơn giá học phí và tiền ăn được CHỤP LẠI tại thời điểm thu, nên khi quản trị
    viên đổi quy định thì các hoá đơn cũ vẫn giữ đúng số tiền đã thu.
    Có hoá đơn = trẻ đã đóng học phí tháng đó.
    """
    __tablename__ = "hoa_don"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    ma_hoa_don = db.Column(db.String(32), unique=True, nullable=False)
    tre_id = db.Column(db.Integer, db.ForeignKey("tre.id"), nullable=False)
    giao_vien_id = db.Column(db.Integer, db.ForeignKey("giao_vien.id"), nullable=False)

    thang = db.Column(db.SmallInteger, nullable=False)
    nam = db.Column(db.SmallInteger, nullable=False)
    ngay_thu = db.Column(db.DateTime, nullable=False, default=datetime.now)

    tien_hoc_phi = db.Column(db.Numeric(12, 2), nullable=False)
    don_gia_an = db.Column(db.Numeric(12, 2), nullable=False, default=Decimal("0"))
    so_ngay_an = db.Column(db.SmallInteger, nullable=False, default=0)
    tien_an = db.Column(db.Numeric(12, 2), nullable=False, default=Decimal("0"))
    tong_tien = db.Column(db.Numeric(12, 2), nullable=False)
    hinh_thuc_thanh_toan = db.Column(db.Enum(HinhThucThanhToan), nullable=False)

    __table_args__ = (
        # Mỗi trẻ chỉ có 1 hoá đơn / tháng -> chặn thu trùng ngay ở tầng CSDL
        UniqueConstraint("tre_id", "thang", "nam", name="uq_hoa_don_tre_thang_nam"),
        Index("ix_hoa_don_thang_nam", "nam", "thang"),
        CheckConstraint("thang BETWEEN 1 AND 12", name="ck_hd_thang_hop_le"),
        CheckConstraint("nam BETWEEN 2000 AND 2100", name="ck_hd_nam_hop_le"),
        CheckConstraint("so_ngay_an BETWEEN 0 AND 31", name="ck_hd_so_ngay_an"),
        CheckConstraint("tien_hoc_phi >= 0 AND don_gia_an >= 0 AND tien_an >= 0", name="ck_hd_tien_khong_am"),
        CheckConstraint("tien_an = don_gia_an * so_ngay_an", name="ck_hd_tien_an_dung"),
        CheckConstraint("tong_tien = tien_hoc_phi + tien_an", name="ck_hd_tong_tien_dung"),
    )


if __name__ == "__main__":
    with app.app_context():
        db.create_all()
