"""Tạo bảng và dữ liệu mẫu.

Chạy:  python -m MainApp.seed          (tạo bảng nếu chưa có, thêm dữ liệu nếu CSDL trống)
       python -m MainApp.seed --reset  (XOÁ toàn bộ bảng rồi tạo lại từ đầu)

Tài khoản mẫu (mật khẩu đều là 123456):
  admin  – Quản trị viên
  gv1    – Giáo viên phụ trách lớp Mầm 1, Chồi 1
  gv2    – Giáo viên phụ trách lớp Lá 1
"""
import sys
from datetime import date, timedelta
from decimal import Decimal

from MainApp import app, dao, db
from MainApp.data.enums import GioiTinh, HinhThucThanhToan, MaQuyDinh
from MainApp.models import GiaoVien, Lop, QuanTriVien, QuyDinh, Tre

MAT_KHAU_MAU = "123456"

# (họ tên, giới tính, số tháng tuổi, tên phụ huynh, sđt, đăng ký bán trú)
TRE_MAU = {
    "Mầm 1": [
        ("Nguyễn Gia Hân", GioiTinh.NU, 30, "Nguyễn Triều Nguyệt", "0965544789", True),
        ("Trần Minh Khang", GioiTinh.NAM, 32, "Trần Văn Hùng", "0901234501", True),
        ("Lê Bảo Ngọc", GioiTinh.NU, 28, "Lê Thị Mai", "0901234502", False),
        ("Phạm Đức Anh", GioiTinh.NAM, 34, "Phạm Quốc Toàn", "0901234503", True),
        ("Võ Khánh Linh", GioiTinh.NU, 31, "Võ Thanh Tâm", "0901234504", False),
    ],
    "Chồi 1": [
        ("Đặng Hoàng Nam", GioiTinh.NAM, 45, "Đặng Văn Lực", "0912345601", True),
        ("Bùi Thảo Vy", GioiTinh.NU, 44, "Bùi Thị Hằng", "0912345602", True),
        ("Hồ Gia Bảo", GioiTinh.NAM, 47, "Hồ Văn Phúc", "0912345603", False),
        ("Ngô Minh Thư", GioiTinh.NU, 43, "Ngô Thị Lan", "0912345604", True),
        ("Đỗ Tuấn Kiệt", GioiTinh.NAM, 46, "Đỗ Minh Tuấn", "0912345605", True),
    ],
    "Lá 1": [
        ("Huỳnh Anh Thư", GioiTinh.NU, 58, "Huỳnh Văn Sơn", "0923456701", True),
        ("Phan Quốc Bảo", GioiTinh.NAM, 60, "Phan Thị Hoa", "0923456702", False),
        ("Trương Ngọc Ánh", GioiTinh.NU, 57, "Trương Văn Đức", "0923456703", True),
        ("Lý Thành Đạt", GioiTinh.NAM, 62, "Lý Thị Thu", "0923456704", True),
        ("Mai Phương Nhi", GioiTinh.NU, 59, "Mai Văn Bình", "0923456705", False),
    ],
}


def _ngay_sinh(so_thang_tuoi: int) -> date:
    return date.today() - timedelta(days=int(so_thang_tuoi * 30.4))


def tao_du_lieu_mau(co_du_lieu_nghiep_vu: bool = True):
    """Thêm tài khoản, quy định, lớp, trẻ (+ sức khoẻ, hoá đơn mẫu). Giả định CSDL đang trống."""
    qtv = QuanTriVien(ho_ten="Quản Trị Viên", ten_dang_nhap="admin", chuc_vu="Hiệu trưởng")
    gv1 = GiaoVien(ho_ten="Nguyễn Thị Lan", ten_dang_nhap="gv1", so_dien_thoai="0909000001", email="gv1@nhatre.vn")
    gv2 = GiaoVien(ho_ten="Trần Thị Hoa", ten_dang_nhap="gv2", so_dien_thoai="0909000002", email="gv2@nhatre.vn")
    for tk in (qtv, gv1, gv2):
        tk.dat_mat_khau(MAT_KHAU_MAU)
    db.session.add_all([qtv, gv1, gv2])

    for ma, (ten, gia_tri, don_vi) in dao.QUY_DINH_MAC_DINH.items():
        db.session.add(QuyDinh(ma_quy_dinh=ma.value, ten_quy_dinh=ten, gia_tri=gia_tri, don_vi=don_vi))

    lop_map = {
        "Mầm 1": Lop(ten_lop="Mầm 1", khoi="Mầm", giao_vien=gv1),
        "Chồi 1": Lop(ten_lop="Chồi 1", khoi="Chồi", giao_vien=gv1),
        "Lá 1": Lop(ten_lop="Lá 1", khoi="Lá", giao_vien=gv2),
    }
    db.session.add_all(lop_map.values())
    db.session.commit()

    if not co_du_lieu_nghiep_vu:
        return

    ds_tre = []
    for ten_lop, ds in TRE_MAU.items():
        for ho_ten, gt, thang_tuoi, ph, sdt, ban_tru in ds:
            tre = Tre(ho_ten=ho_ten, ngay_sinh=_ngay_sinh(thang_tuoi), gioi_tinh=gt, ten_phu_huynh=ph,
                      sdt_phu_huynh=sdt, dia_chi_phu_huynh="TP. Hồ Chí Minh", dang_ky_ban_tru=ban_tru,
                      lop=lop_map[ten_lop])
            ds_tre.append(tre)
    db.session.add_all(ds_tre)
    db.session.commit()

    # Sức khoẻ hôm nay cho lớp Mầm 1 (1 bé sốt để thấy cảnh báo)
    for i, tre in enumerate(ds_tre[:4]):
        dao.uc3_ghi_nhan_suc_khoe(tre.id, Decimal("13.5") + i, Decimal("38.2") if i == 1 else Decimal("36.8"),
                                  "Sốt nhẹ" if i == 1 else "Bình thường")

    # Hoá đơn: tháng trước – tất cả trẻ đã đóng; tháng này – mỗi lớp còn vài trẻ chưa đóng
    hom_nay = date.today()
    thang_truoc = (hom_nay.replace(day=1) - timedelta(days=1))
    for i, tre in enumerate(ds_tre):
        gv_id = tre.lop.giao_vien_id
        for (thang, nam), dong in (((thang_truoc.month, thang_truoc.year), True),
                                    ((hom_nay.month, hom_nay.year), i % 5 < 3)):
            if dong:
                dao.uc4_thu_hoc_phi(tre.id, gv_id, thang, nam, tre.dang_ky_ban_tru, 20 if tre.dang_ky_ban_tru else 0,
                                    HinhThucThanhToan.TIEN_MAT if i % 2 else HinhThucThanhToan.CHUYEN_KHOAN)


def khoi_tao(reset: bool = False):
    with app.app_context():
        if reset:
            db.drop_all()
        db.create_all()
        if QuyDinh.query.first() is None:
            tao_du_lieu_mau()
            print("Đã tạo dữ liệu mẫu. Đăng nhập: admin / gv1 / gv2 – mật khẩu 123456")
        else:
            print("CSDL đã có dữ liệu, bỏ qua. Dùng --reset để tạo lại từ đầu.")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")  # để console Windows in được tiếng Việt
    khoi_tao(reset="--reset" in sys.argv)
