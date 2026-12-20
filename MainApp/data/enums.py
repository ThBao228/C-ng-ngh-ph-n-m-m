"""Các kiểu liệt kê (enum) dùng chung.

- Tên (NAM, NU, ...) được lưu xuống CSDL (cột ENUM của MySQL).
- Giá trị ("Nam", "Nữ", ...) dùng để hiển thị trên giao diện.
"""
from enum import Enum as PyEnum


class VaiTroEnum(str, PyEnum):
    GIAO_VIEN = "Giáo viên"
    QUAN_TRI_VIEN = "Quản trị viên"


class GioiTinh(str, PyEnum):
    NAM = "Nam"
    NU = "Nữ"


class TrangThaiTre(str, PyEnum):
    DANG_HOC = "Đang học"
    DA_NGHI = "Đã nghỉ"


class HinhThucThanhToan(str, PyEnum):
    TIEN_MAT = "Tiền mặt"
    CHUYEN_KHOAN = "Chuyển khoản"


class MaQuyDinh(str, PyEnum):
    """Mã các quy định mà code nghiệp vụ đang dùng.

    Bảng quy_dinh lưu theo dạng (mã, giá trị) nên muốn thêm quy định mới
    chỉ cần thêm 1 dòng dữ liệu, KHÔNG phải sửa cấu trúc bảng.
    """
    HOC_PHI_CO_BAN = "HOC_PHI_CO_BAN"
    TIEN_AN_NGAY = "TIEN_AN_NGAY"
    SI_SO_TOI_DA = "SI_SO_TOI_DA"
    NGUONG_SOT = "NGUONG_SOT"
