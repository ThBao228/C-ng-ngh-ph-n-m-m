from enum import Enum as PyEnum

class VaiTroEnum(str, PyEnum):
    GIAO_VIEN = "GIAO_VIEN"
    QUAN_TRI_VIEN = "QUAN_TRI_VIEN"
class GioiTinh(str, PyEnum):
    NAM = "NAM"
    NU = "NU"
class TrangThaiTre(str, PyEnum):
    DANG_HOC = "DANG_HOC"
    DA_NGHI = "DA_NGHI"
class LoaiQuyDinh(str, PyEnum):
    HOC_PHI = "HOC_PHI"
    DON_GIA_AN = "DON_GIA_AN"
    SI_SO = "SI_SO"
    NHIET_DO_SOT = "NHIET_DO_SOT"
class HinhThucThanhToan(str, PyEnum):
    TIEN_MAT = "TIEN_MAT"
    CHUYEN_KHOAN = "CHUYEN_KHOAN"