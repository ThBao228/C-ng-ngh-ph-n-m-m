from flask_login import UserMixin

from sqlalchemy import Column, Integer, INT, String, Date, Boolean, ForeignKey, UniqueConstraint, CheckConstraint
from sqlalchemy.orm import relationship
from datetime import datetime,date
from decimal import Decimal
from MainApp import db,app
from MainApp.data.enums import VaiTroEnum, GioiTinh, TrangThaiTre, LoaiQuyDinh, HinhThucThanhToan

class TaiKhoan(db.Model, UserMixin):
    __tablename__ = "tai_khoan"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    ho_ten = db.Column(db.String(100), nullable=False)
    ten_dang_nhap = db.Column(db.String(50), unique=True, nullable=False, index=True)
    mat_khau = db.Column(db.String(255), nullable=False)
    vai_tro = db.Column(db.Enum(VaiTroEnum), nullable=False)
    dang_hoat_dong = db.Column(db.Boolean, default=True, nullable=False)

    __mapper_args__ = {
        "polymorphic_identity": VaiTroEnum.QUAN_TRI_VIEN,
        "polymorphic_on": vai_tro,
    }

    @property
    def is_active(self) -> bool:
        return bool(self.dang_hoat_dong)


class GiaoVien(TaiKhoan):
    __tablename__ = "giao_vien"
    id = db.Column(db.Integer, db.ForeignKey("tai_khoan.id"), primary_key=True)

    ds_lop = db.relationship("Lop", backref="giao_vien", lazy=True, foreign_keys="Lop.giao_vien_id")
    ds_hoa_don = db.relationship("HoaDon", backref="giao_vien", lazy=True, foreign_keys="HoaDon.giao_vien_id")

    __mapper_args__ = {"polymorphic_identity": VaiTroEnum.GIAO_VIEN}


class QuanTriVien(TaiKhoan):
    __tablename__ = "quan_tri_vien"
    id = db.Column(db.Integer, db.ForeignKey("tai_khoan.id"), primary_key=True)

    ds_lich_su_quy_dinh = db.relationship(
        "LichSuQuyDinh",
        backref="quan_tri_vien",
        lazy=True,
        foreign_keys="LichSuQuyDinh.quan_tri_vien_id",
    )

    __mapper_args__ = {"polymorphic_identity": VaiTroEnum.QUAN_TRI_VIEN}

class Lop(db.Model):
    """Lớp học; sĩ số tối đa lấy từ quy định hoặc cấu hình riêng."""
    __tablename__ = "lop"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    ten_lop = db.Column(db.String(50), unique=True, nullable=False)
    si_so_toi_da = db.Column(db.Integer, default=25, nullable=False)
    giao_vien_id = db.Column(db.Integer, db.ForeignKey("giao_vien.id"), nullable=True)

    ds_tre = db.relationship("Tre", backref="lop", lazy=True)

    __table_args__ = (
        CheckConstraint("si_so_toi_da > 0", name="ck_lop_si_so_duong"),
    )


class Tre(db.Model):
    """Hồ sơ trẻ em (thông tin phụ huynh lưu trực tiếp trên Tre)."""
    __tablename__ = "tre"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    ho_ten = db.Column(db.String(100), nullable=False, index=True)
    ngay_sinh = db.Column(db.Date, nullable=False)
    gioi_tinh = db.Column(db.Enum(GioiTinh), nullable=False, index=True)
    ten_phu_huynh = db.Column(db.String(100), nullable=False)
    sdt_phu_huynh = db.Column(db.String(20), nullable=False, index=True)
    dia_chi_phu_huynh = db.Column(db.String(200), default="")
    trang_thai = db.Column(
        db.Enum(TrangThaiTre),
        default=TrangThaiTre.DANG_HOC,
        nullable=False,
        index=True,
    )

    lop_id = db.Column(db.Integer, db.ForeignKey("lop.id"), nullable=False, index=True)

    ds_suc_khoe = db.relationship(
        "HoSoSucKhoe", backref="tre", lazy=True, cascade="all, delete-orphan"
    )
    ds_hoa_don = db.relationship("HoaDon", backref="tre", lazy=True)


class HoSoSucKhoe(db.Model):
    """Ghi nhận sức khỏe theo từng ngày (UC_3)."""
    __tablename__ = "ho_so_suc_khoe"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    tre_id = db.Column(db.Integer, db.ForeignKey("tre.id"), nullable=False, index=True)
    ngay_ghi_nhan = db.Column(db.Date, default=date.today, nullable=False, index=True)
    can_nang = db.Column(db.Numeric(5, 2), nullable=False)
    nhiet_do = db.Column(db.Numeric(4, 2), nullable=False)
    ghi_chu = db.Column(db.Text, default="")
    canh_bao_sot = db.Column(db.Boolean, default=False, nullable=False)

    __table_args__ = (
        UniqueConstraint("tre_id", "ngay_ghi_nhan", name="uq_suc_khoe_tre_ngay"),
        CheckConstraint("can_nang > 0", name="ck_sk_can_nang_duong"),
        CheckConstraint("nhiet_do >= 34 AND nhiet_do <= 45", name="ck_sk_nhiet_do_hop_le"),
    )


class QuyDinh(db.Model):
    """Tham số quy định hiện hành theo mã (UC_7)."""
    __tablename__ = "quy_dinh"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    ma_quy_dinh = db.Column(db.String(50), unique=True, nullable=False, index=True)
    ten_quy_dinh = db.Column(db.String(100), nullable=False)
    gia_tri = db.Column(db.Numeric(12, 2), nullable=False)
    ngay_hieu_luc = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    ds_lich_su = db.relationship("LichSuQuyDinh", backref="quy_dinh", lazy=True)
    ds_hoa_don = db.relationship("HoaDon", backref="quy_dinh", lazy=True)

    __table_args__ = (
        CheckConstraint("gia_tri > 0", name="ck_quy_dinh_gia_tri_duong"),
    )


class LichSuQuyDinh(db.Model):
    """Lưu vết lịch sử thay đổi quy định (UC_7)."""
    __tablename__ = "lich_su_quy_dinh"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    quy_dinh_id = db.Column(db.Integer, db.ForeignKey("quy_dinh.id"), nullable=False, index=True)
    quan_tri_vien_id = db.Column(db.Integer, db.ForeignKey("quan_tri_vien.id"), nullable=False)
    gia_tri_cu = db.Column(db.Numeric(12, 2), nullable=False)
    gia_tri_moi = db.Column(db.Numeric(12, 2), nullable=False)
    thoi_gian_doi = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)


class HoaDon(db.Model):
    __tablename__ = "hoa_don"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    ma_hoa_don = db.Column(db.String(32), unique=True, nullable=False, index=True)
    tre_id = db.Column(db.Integer, db.ForeignKey("tre.id"), nullable=False, index=True)
    giao_vien_id = db.Column(db.Integer, db.ForeignKey("giao_vien.id"), nullable=False)
    quy_dinh_id = db.Column(db.Integer, db.ForeignKey("quy_dinh.id"), nullable=True)

    thang = db.Column(db.Integer, nullable=False, index=True)
    nam = db.Column(db.Integer, nullable=False, index=True)
    so_ngay_an = db.Column(db.Integer, default=0, nullable=False)

    tien_hoc_phi = db.Column(db.Numeric(12, 2), nullable=False)
    tien_an = db.Column(db.Numeric(12, 2), default=Decimal("0.00"), nullable=False)
    tong_tien = db.Column(db.Numeric(12, 2), nullable=False)

    hinh_thuc_thanh_toan = db.Column(db.Enum(HinhThucThanhToan), nullable=False)
    da_thanh_toan = db.Column(db.Boolean, default=True, nullable=False, index=True)
    ngay_lap = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    __table_args__ = (
        UniqueConstraint("tre_id", "thang", "nam", name="uq_hoa_don_tre_thang_nam"),
        CheckConstraint("thang >= 1 AND thang <= 12", name="ck_hd_thang_hop_le"),
        CheckConstraint("nam >= 2000", name="ck_hd_nam_hop_le"),
        CheckConstraint("so_ngay_an >= 0", name="ck_hd_so_ngay_an_khong_am"),
        CheckConstraint("tien_hoc_phi >= 0 AND tien_an >= 0 AND tong_tien >= 0", name="ck_hd_tien_khong_am"),
    )

if __name__ == "__main__":
    with app.app_context():
        db.create_all()

