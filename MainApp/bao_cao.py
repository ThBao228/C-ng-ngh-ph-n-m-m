"""Các báo cáo thống kê – cài đặt theo interface IBaoCao trong sơ đồ lớp.

Muốn thêm báo cáo mới: viết 1 lớp kế thừa IBaoCao rồi thêm vào DANH_SACH_BAO_CAO.
Route / giao diện không cần sửa logic (nguyên lý mở rộng – đóng sửa đổi).
"""
from abc import ABC, abstractmethod

from MainApp import dao


class IBaoCao(ABC):
    ma = ""
    ten = ""

    @abstractmethod
    def tao_bao_cao(self, thang: int, nam: int, lop_id: int | None = None):
        ...


class ThongKeSiSo(IBaoCao):
    ma, ten = "si_so", "Sĩ số từng lớp"

    def tao_bao_cao(self, thang, nam, lop_id=None):
        return dao.uc6_thong_ke_si_so()


class ThongKeDoanhThu(IBaoCao):
    ma, ten = "doanh_thu", "Tổng thu theo tháng"

    def tao_bao_cao(self, thang, nam, lop_id=None):
        return dao.uc6_thong_ke_doanh_thu_thang(thang, nam)


class ThongKeGioiTinh(IBaoCao):
    ma, ten = "gioi_tinh", "Tỷ lệ nam / nữ"

    def tao_bao_cao(self, thang, nam, lop_id=None):
        return dao.uc6_thong_ke_ty_le_gioi_tinh(lop_id)


class ThongKeCongNo(IBaoCao):
    ma, ten = "cong_no", "Trẻ chưa đóng học phí"

    def tao_bao_cao(self, thang, nam, lop_id=None):
        return dao.uc5_tra_cuu_hoc_phi(thang, nam, lop_id=lop_id, da_dong=False)


DANH_SACH_BAO_CAO = {bc.ma: bc for bc in (ThongKeSiSo(), ThongKeDoanhThu(), ThongKeGioiTinh(), ThongKeCongNo())}


def tao_tat_ca_bao_cao(thang: int, nam: int, lop_id: int | None = None) -> dict:
    return {ma: bc.tao_bao_cao(thang, nam, lop_id) for ma, bc in DANH_SACH_BAO_CAO.items()}
