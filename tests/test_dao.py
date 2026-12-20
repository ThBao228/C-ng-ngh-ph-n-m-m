"""Kiểm thử nghiệp vụ (tầng dao) – mỗi test ứng với 1 luồng trong đặc tả use case."""
from datetime import date, timedelta
from decimal import Decimal

import pytest
from sqlalchemy.exc import DBAPIError, IntegrityError

from MainApp import dao, db
from MainApp.bao_cao import DANH_SACH_BAO_CAO, IBaoCao, tao_tat_ca_bao_cao
from MainApp.data.enums import GioiTinh, HinhThucThanhToan, MaQuyDinh, TrangThaiTre
from MainApp.models import HoaDon, HoSoSucKhoe, LichSuQuyDinh, Tre
from tests.conftest import thong_tin_tre

TIEN_MAT = HinhThucThanhToan.TIEN_MAT


def them_tre(lop, stt=1, **ghi_de):
    kq = dao.uc2_them_tre(lop.id, **thong_tin_tre(stt, **ghi_de))
    assert kq["can_xac_nhan_trung"] is False
    return kq["tre"]


# ---------------------------------------------------------------- UC_1
class TestDangNhap:
    def test_dung_thong_tin(self):
        assert dao.uc1_dang_nhap("gv1", "123456").ten_dang_nhap == "gv1"

    @pytest.mark.parametrize("ten, mk", [("gv1", "sai"), ("khong_co", "123456"), ("", "123456"), ("gv1", "")])
    def test_sai_hoac_thieu_thong_tin(self, ten, mk):
        with pytest.raises(ValueError):
            dao.uc1_dang_nhap(ten, mk)

    def test_mat_khau_duoc_bam(self, gv1):
        assert gv1.mat_khau != "123456" and gv1.kiem_tra_mat_khau("123456")

    def test_tai_khoan_bi_khoa(self, gv1):
        gv1.dang_hoat_dong = False
        db.session.commit()
        with pytest.raises(ValueError, match="khoá"):
            dao.uc1_dang_nhap("gv1", "123456")


# ---------------------------------------------------------------- UC_2
class TestLapDanhSachTre:
    def test_them_tre_thanh_cong(self, lop_mam):
        tre = them_tre(lop_mam)
        assert tre.id and tre.trang_thai == TrangThaiTre.DANG_HOC
        assert dao.uc2_danh_sach_tre(lop_mam.id)["si_so_hien_tai"] == 1

    def test_lop_du_25_tre_tu_choi_tre_thu_26(self, lop_mam):
        for i in range(25):
            them_tre(lop_mam, stt=i + 1)
        with pytest.raises(ValueError, match="đủ sĩ số"):
            dao.uc2_them_tre(lop_mam.id, **thong_tin_tre(99))
        assert dao.dem_si_so(lop_mam.id) == 25

    def test_tre_da_nghi_khong_tinh_vao_si_so(self, lop_mam):
        for i in range(25):
            them_tre(lop_mam, stt=i + 1)
        dao.uc2_xoa_tre(Tre.query.first().id)
        them_tre(lop_mam, stt=99)  # có chỗ trống lại
        assert dao.dem_si_so(lop_mam.id) == 25

    def test_trung_sdt_can_xac_nhan(self, lop_mam):
        them_tre(lop_mam, stt=1)
        kq = dao.uc2_them_tre(lop_mam.id, **thong_tin_tre(2, sdt_phu_huynh="0900000001"))
        assert kq["can_xac_nhan_trung"] is True and Tre.query.count() == 1
        kq = dao.uc2_them_tre(lop_mam.id, **thong_tin_tre(2, sdt_phu_huynh="0900000001"), bo_qua_canh_bao_trung=True)
        assert kq["can_xac_nhan_trung"] is False and Tre.query.count() == 2

    @pytest.mark.parametrize("ghi_de, thong_bao", [
        ({"ho_ten": "   "}, "đầy đủ"),
        ({"ten_phu_huynh": ""}, "đầy đủ"),
        ({"sdt_phu_huynh": "12345"}, "10 chữ số"),
        ({"sdt_phu_huynh": "1234567890"}, "10 chữ số"),
        ({"sdt_phu_huynh": "09abc12345"}, "10 chữ số"),
        ({"ngay_sinh": date.today() + timedelta(days=1)}, "tương lai"),
        ({"ngay_sinh": date.today() - timedelta(days=7 * 365)}, "dưới 6 tuổi"),
    ])
    def test_du_lieu_khong_hop_le(self, lop_mam, ghi_de, thong_bao):
        with pytest.raises(ValueError, match=thong_bao):
            dao.uc2_them_tre(lop_mam.id, **thong_tin_tre(1, **ghi_de))
        assert Tre.query.count() == 0

    def test_lop_khong_ton_tai(self):
        with pytest.raises(ValueError, match="không tồn tại"):
            dao.uc2_them_tre(9999, **thong_tin_tre(1))

    def test_tim_kiem_theo_ten_phu_huynh_sdt(self, lop_mam):
        them_tre(lop_mam, 1, ho_ten="Nguyễn Gia Hân", ten_phu_huynh="Nguyễn Triều Nguyệt", sdt_phu_huynh="0965544789")
        them_tre(lop_mam, 2, ho_ten="Trần Minh Khang")
        for kw in ("Gia Hân", "Triều Nguyệt", "0965544789"):
            ds = dao.uc2_danh_sach_tre(lop_mam.id, kw)["danh_sach"]
            assert [t.ho_ten for t in ds] == ["Nguyễn Gia Hân"]
        assert dao.uc2_danh_sach_tre(lop_mam.id, "không có ai")["danh_sach"] == []

    def test_sua_tre(self, lop_mam):
        tre = them_tre(lop_mam)
        dao.uc2_sua_tre(tre.id, **thong_tin_tre(1, ho_ten="Tên Mới", gioi_tinh=GioiTinh.NU), dang_ky_ban_tru=True)
        db.session.refresh(tre)
        assert tre.ho_ten == "Tên Mới" and tre.gioi_tinh == GioiTinh.NU and tre.dang_ky_ban_tru

    def test_sua_tre_du_lieu_sai_khong_luu(self, lop_mam):
        tre = them_tre(lop_mam)
        with pytest.raises(ValueError):
            dao.uc2_sua_tre(tre.id, **thong_tin_tre(1, sdt_phu_huynh="abc"))
        db.session.rollback()
        assert db.session.get(Tre, tre.id).sdt_phu_huynh == "0900000001"

    def test_xoa_mem_giu_lai_lich_su(self, lop_mam, gv1):
        tre = them_tre(lop_mam)
        dao.uc3_ghi_nhan_suc_khoe(tre.id, 14, 36.8)
        dao.uc4_thu_hoc_phi(tre.id, gv1.id, 1, 2026, False, 0, TIEN_MAT)
        dao.uc2_xoa_tre(tre.id)
        assert db.session.get(Tre, tre.id).trang_thai == TrangThaiTre.DA_NGHI
        assert dao.uc2_danh_sach_tre(lop_mam.id)["danh_sach"] == []
        assert HoaDon.query.count() == 1 and HoSoSucKhoe.query.count() == 1
        with pytest.raises(ValueError):
            dao.uc2_xoa_tre(tre.id)  # xoá lần 2

    def test_chuyen_lop(self, lop_mam, lop_choi):
        tre = them_tre(lop_mam)
        dao.uc2_chuyen_lop(tre.id, lop_choi.id)
        assert db.session.get(Tre, tre.id).lop_id == lop_choi.id

    def test_chuyen_vao_lop_da_day_bi_chan(self, lop_mam, lop_choi):
        for i in range(25):
            them_tre(lop_choi, stt=i + 1)
        tre = them_tre(lop_mam, stt=50)
        with pytest.raises(ValueError, match="đủ sĩ số"):
            dao.uc2_chuyen_lop(tre.id, lop_choi.id)
        with pytest.raises(ValueError, match="đang học ở lớp này"):
            dao.uc2_chuyen_lop(tre.id, lop_mam.id)


# ---------------------------------------------------------------- UC_3
class TestSucKhoe:
    def test_ghi_nhan_binh_thuong(self, lop_mam):
        tre = them_tre(lop_mam)
        kq = dao.uc3_ghi_nhan_suc_khoe(tre.id, "15", "36.8", "Bình thường")
        assert kq["canh_bao_sot"] is False and kq["lien_he_phu_huynh"] is None
        assert kq["ban_ghi"].can_nang == Decimal("15.00")

    def test_nguong_sot_37_5(self, lop_mam):
        tre = them_tre(lop_mam)
        assert dao.uc3_ghi_nhan_suc_khoe(tre.id, 15, 37.5)["canh_bao_sot"] is False  # bằng ngưỡng: không sốt
        kq = dao.uc3_ghi_nhan_suc_khoe(tre.id, 15, 37.6)
        assert kq["canh_bao_sot"] is True
        assert kq["lien_he_phu_huynh"]["sdt_phu_huynh"] == tre.sdt_phu_huynh  # có SĐT để liên hệ

    def test_mot_ngay_chi_mot_ban_ghi(self, lop_mam):
        tre = them_tre(lop_mam)
        dao.uc3_ghi_nhan_suc_khoe(tre.id, 15, 36.8)
        kq = dao.uc3_ghi_nhan_suc_khoe(tre.id, 15.5, 38)
        assert kq["la_cap_nhat"] is True
        assert HoSoSucKhoe.query.count() == 1 and kq["ban_ghi"].nhiet_do == Decimal("38.0")
        dao.uc3_ghi_nhan_suc_khoe(tre.id, 15, 36.8, ngay_ghi_nhan=date.today() - timedelta(days=1))
        assert HoSoSucKhoe.query.count() == 2

    @pytest.mark.parametrize("can_nang, nhiet_do", [(0, 36.5), (-1, 36.5), (15, 33.9), (15, 45.1), ("abc", 36), (15, "")])
    def test_du_lieu_khong_hop_le(self, lop_mam, can_nang, nhiet_do):
        tre = them_tre(lop_mam)
        with pytest.raises(ValueError):
            dao.uc3_ghi_nhan_suc_khoe(tre.id, can_nang, nhiet_do)
        assert HoSoSucKhoe.query.count() == 0

    def test_khong_ghi_ngay_tuong_lai_va_tre_da_nghi(self, lop_mam):
        tre = them_tre(lop_mam)
        with pytest.raises(ValueError, match="tương lai"):
            dao.uc3_ghi_nhan_suc_khoe(tre.id, 15, 36.5, ngay_ghi_nhan=date.today() + timedelta(days=1))
        dao.uc2_xoa_tre(tre.id)
        with pytest.raises(ValueError):
            dao.uc3_ghi_nhan_suc_khoe(tre.id, 15, 36.5)

    def test_danh_sach_suc_khoe_theo_lop(self, lop_mam):
        t1, t2 = them_tre(lop_mam, 1), them_tre(lop_mam, 2)
        dao.uc3_ghi_nhan_suc_khoe(t1.id, 15, 38)
        ds = dao.uc3_danh_sach_suc_khoe(lop_mam.id, date.today())
        assert [(r["tre"].id, r["ho_so"] is not None) for r in ds] == [(t1.id, True), (t2.id, False)]

    def test_rang_buoc_csdl_chan_ban_ghi_trung(self, lop_mam):
        tre = them_tre(lop_mam)
        db.session.add_all([HoSoSucKhoe(tre_id=tre.id, can_nang=15, nhiet_do=36.5),
                            HoSoSucKhoe(tre_id=tre.id, can_nang=15, nhiet_do=36.5)])
        with pytest.raises(IntegrityError):
            db.session.commit()
        db.session.rollback()

    def test_rang_buoc_csdl_check_nhiet_do(self, lop_mam):  # MySQL báo lỗi CHECK bằng OperationalError
        tre = them_tre(lop_mam)
        db.session.add(HoSoSucKhoe(tre_id=tre.id, can_nang=15, nhiet_do=50))
        with pytest.raises(DBAPIError):  # CHECK constraint của MySQL
            db.session.commit()
        db.session.rollback()


# ---------------------------------------------------------------- UC_4
class TestThuHocPhi:
    def test_khong_an_ban_tru(self, lop_mam, gv1):
        tre = them_tre(lop_mam)
        hd = dao.uc4_thu_hoc_phi(tre.id, gv1.id, 5, 2026, False, 10, TIEN_MAT)
        assert hd.tien_hoc_phi == Decimal("1500000") and hd.tien_an == 0 and hd.so_ngay_an == 0
        assert hd.tong_tien == Decimal("1500000") and hd.ma_hoa_don.startswith("HD202605-")

    def test_co_an_ban_tru_10_ngay(self, lop_mam, gv1):
        tre = them_tre(lop_mam)
        hd = dao.uc4_thu_hoc_phi(tre.id, gv1.id, 5, 2026, True, 10, HinhThucThanhToan.CHUYEN_KHOAN)
        assert hd.don_gia_an == Decimal("25000") and hd.tien_an == Decimal("250000")
        assert hd.tong_tien == Decimal("1750000")

    def test_khong_thu_trung_thang(self, lop_mam, gv1):
        tre = them_tre(lop_mam)
        hd = dao.uc4_thu_hoc_phi(tre.id, gv1.id, 5, 2026, False, 0, TIEN_MAT)
        with pytest.raises(ValueError, match=hd.ma_hoa_don):
            dao.uc4_thu_hoc_phi(tre.id, gv1.id, 5, 2026, True, 5, TIEN_MAT)
        dao.uc4_thu_hoc_phi(tre.id, gv1.id, 6, 2026, False, 0, TIEN_MAT)  # tháng khác vẫn thu được
        assert HoaDon.query.count() == 2

    @pytest.mark.parametrize("thang, nam, co_an, so_ngay", [
        (13, 2026, False, 0), (0, 2026, False, 0), (5, 1999, False, 0),
        (5, 2026, True, 0), (5, 2026, True, -1), (2, 2026, True, 29), (4, 2026, True, 31),
    ])
    def test_du_lieu_khong_hop_le(self, lop_mam, gv1, thang, nam, co_an, so_ngay):
        tre = them_tre(lop_mam)
        with pytest.raises(ValueError):
            dao.uc4_thu_hoc_phi(tre.id, gv1.id, thang, nam, co_an, so_ngay, TIEN_MAT)
        assert HoaDon.query.count() == 0

    def test_thang_2_nam_nhuan_duoc_29_ngay(self, lop_mam, gv1):
        tre = them_tre(lop_mam)
        assert dao.uc4_thu_hoc_phi(tre.id, gv1.id, 2, 2028, True, 29, TIEN_MAT).so_ngay_an == 29

    def test_chi_giao_vien_lap_hoa_don(self, lop_mam, qtv):
        tre = them_tre(lop_mam)
        with pytest.raises(ValueError, match="giáo viên"):
            dao.uc4_thu_hoc_phi(tre.id, qtv.id, 5, 2026, False, 0, TIEN_MAT)

    def test_khong_thu_tre_da_nghi(self, lop_mam, gv1):
        tre = them_tre(lop_mam)
        dao.uc2_xoa_tre(tre.id)
        with pytest.raises(ValueError):
            dao.uc4_thu_hoc_phi(tre.id, gv1.id, 5, 2026, False, 0, TIEN_MAT)

    def test_rang_buoc_csdl_tong_tien_phai_dung(self, lop_mam, gv1):
        tre = them_tre(lop_mam)
        db.session.add(HoaDon(ma_hoa_don="X1", tre_id=tre.id, giao_vien_id=gv1.id, thang=1, nam=2026,
                              tien_hoc_phi=1500000, don_gia_an=25000, so_ngay_an=2, tien_an=50000,
                              tong_tien=1, hinh_thuc_thanh_toan=TIEN_MAT))
        with pytest.raises(DBAPIError):
            db.session.commit()
        db.session.rollback()


# ---------------------------------------------------------------- UC_5
class TestTraCuuHocPhi:
    def test_loc_da_dong_chua_dong(self, lop_mam, lop_choi, gv1):
        t1 = them_tre(lop_mam, 1, ho_ten="An")
        them_tre(lop_mam, 2, ho_ten="Bình")
        them_tre(lop_choi, 3, ho_ten="Cường")
        dao.uc4_thu_hoc_phi(t1.id, gv1.id, 5, 2026, True, 10, TIEN_MAT)

        tat_ca = dao.uc5_tra_cuu_hoc_phi(5, 2026, lop_id=lop_mam.id)
        assert tat_ca["tong_so_tre"] == 2
        assert tat_ca["tong_da_thu"] == Decimal("1750000") and tat_ca["tong_con_no"] == Decimal("1500000")

        da_dong = dao.uc5_tra_cuu_hoc_phi(5, 2026, lop_id=lop_mam.id, da_dong=True)
        assert [i["ho_ten"] for i in da_dong["danh_sach"]] == ["An"]
        chua_dong = dao.uc5_tra_cuu_hoc_phi(5, 2026, da_dong=False)  # toàn trường
        assert sorted(i["ho_ten"] for i in chua_dong["danh_sach"]) == ["Bình", "Cường"]

        assert dao.uc5_tra_cuu_hoc_phi(6, 2026, lop_id=lop_mam.id, da_dong=True)["tong_so_tre"] == 0  # tháng khác

    def test_tim_theo_ten_va_khong_co_ket_qua(self, lop_mam):
        them_tre(lop_mam, 1, ho_ten="Nguyễn Gia Hân")
        assert dao.uc5_tra_cuu_hoc_phi(5, 2026, kw="gia hân")["tong_so_tre"] == 1
        kq = dao.uc5_tra_cuu_hoc_phi(5, 2026, kw="xyz")
        assert kq["tong_so_tre"] == 0 and kq["danh_sach"] == []


# ---------------------------------------------------------------- UC_6
class TestThongKe:
    def test_si_so_tung_lop(self, lop_mam):
        for i in range(3):
            them_tre(lop_mam, i + 1)
        ss = {r["ten_lop"]: r for r in dao.uc6_thong_ke_si_so()}
        assert ss["Mầm 1"]["hien_co"] == 3 and ss["Mầm 1"]["con_trong"] == 22
        assert ss["Lá 1"]["hien_co"] == 0  # lớp trống vẫn hiện

    def test_doanh_thu_thang_tach_hoc_phi_tien_an_theo_lop(self, lop_mam, lop_choi, gv1):
        t1, t2, t3 = them_tre(lop_mam, 1), them_tre(lop_mam, 2), them_tre(lop_choi, 3)
        dao.uc4_thu_hoc_phi(t1.id, gv1.id, 5, 2026, True, 20, TIEN_MAT)   # 2.000.000
        dao.uc4_thu_hoc_phi(t2.id, gv1.id, 5, 2026, False, 0, TIEN_MAT)   # 1.500.000
        dao.uc4_thu_hoc_phi(t3.id, gv1.id, 5, 2026, True, 2, TIEN_MAT)    # 1.550.000
        dao.uc4_thu_hoc_phi(t3.id, gv1.id, 6, 2026, False, 0, TIEN_MAT)   # tháng khác
        dt = dao.uc6_thong_ke_doanh_thu_thang(5, 2026)
        assert dt["tong_hoc_phi"] == Decimal("4500000") and dt["tong_tien_an"] == Decimal("550000")
        assert dt["tong_thu"] == Decimal("5050000") and dt["so_hoa_don"] == 3
        assert {c["ten_lop"]: c["tong_thu"] for c in dt["chi_tiet"]} == {
            "Mầm 1": Decimal("3500000"), "Chồi 1": Decimal("1550000")}

    def test_doanh_thu_khong_co_du_lieu(self):
        dt = dao.uc6_thong_ke_doanh_thu_thang(1, 2020)
        assert dt["tong_thu"] == 0 and dt["chi_tiet"] == []

    def test_ty_le_nam_nu(self, lop_mam, lop_choi):
        them_tre(lop_mam, 1, gioi_tinh=GioiTinh.NAM)
        them_tre(lop_mam, 2, gioi_tinh=GioiTinh.NU)
        them_tre(lop_mam, 3, gioi_tinh=GioiTinh.NU)
        them_tre(lop_choi, 4, gioi_tinh=GioiTinh.NAM)
        toan_truong = dao.uc6_thong_ke_ty_le_gioi_tinh()
        assert toan_truong["nam"] == {"so_luong": 2, "ty_le": 50.0}
        lop = dao.uc6_thong_ke_ty_le_gioi_tinh(lop_mam.id)
        assert lop["nu"] == {"so_luong": 2, "ty_le": 66.67} and lop["tong"] == 3
        assert dao.uc6_thong_ke_ty_le_gioi_tinh(9999)["tong"] == 0

    def test_bao_cao_theo_interface(self, lop_mam):
        them_tre(lop_mam)
        assert all(isinstance(bc, IBaoCao) for bc in DANH_SACH_BAO_CAO.values())
        kq = tao_tat_ca_bao_cao(5, 2026)
        assert set(kq) == {"si_so", "doanh_thu", "gioi_tinh", "cong_no"}
        assert kq["cong_no"]["tong_so_tre"] == 1


# ---------------------------------------------------------------- UC_7
class TestThayDoiQuyDinh:
    def test_doi_hoc_phi_hoa_don_cu_giu_gia_hoa_don_moi_dung_gia_moi(self, lop_mam, gv1, qtv):
        tre = them_tre(lop_mam)
        hd_cu = dao.uc4_thu_hoc_phi(tre.id, gv1.id, 5, 2026, True, 10, TIEN_MAT)
        dao.uc7_thay_doi_quy_dinh("HOC_PHI_CO_BAN", "1800000", qtv.id)
        dao.uc7_thay_doi_quy_dinh("TIEN_AN_NGAY", 30000, qtv.id)
        hd_moi = dao.uc4_thu_hoc_phi(tre.id, gv1.id, 6, 2026, True, 10, TIEN_MAT)

        db.session.refresh(hd_cu)
        assert hd_cu.tong_tien == Decimal("1750000")      # không đổi
        assert hd_moi.tong_tien == Decimal("2100000")     # 1.800.000 + 10 x 30.000
        ls = LichSuQuyDinh.query.order_by(LichSuQuyDinh.id).all()
        assert len(ls) == 2 and ls[0].gia_tri_cu == Decimal("1500000") and ls[0].gia_tri_moi == Decimal("1800000")
        assert ls[0].quan_tri_vien_id == qtv.id

    def test_giam_si_so_khong_xoa_tre_chi_chan_them(self, lop_mam, qtv):
        for i in range(5):
            them_tre(lop_mam, i + 1)
        dao.uc7_thay_doi_quy_dinh("SI_SO_TOI_DA", 3, qtv.id)
        assert dao.dem_si_so(lop_mam.id) == 5
        with pytest.raises(ValueError, match="đủ sĩ số"):
            dao.uc2_them_tre(lop_mam.id, **thong_tin_tre(10))

    def test_doi_nguong_sot(self, lop_mam, qtv):
        tre = them_tre(lop_mam)
        dao.uc7_thay_doi_quy_dinh("NGUONG_SOT", "38", qtv.id)
        assert dao.uc3_ghi_nhan_suc_khoe(tre.id, 15, 37.8)["canh_bao_sot"] is False

    @pytest.mark.parametrize("ma, gia_tri", [
        ("HOC_PHI_CO_BAN", 0), ("HOC_PHI_CO_BAN", -5), ("HOC_PHI_CO_BAN", "abc"), ("HOC_PHI_CO_BAN", "1500000.5"),
        ("SI_SO_TOI_DA", "2.5"), ("SI_SO_TOI_DA", 0), ("NGUONG_SOT", 50), ("KHONG_CO", 10),
        ("HOC_PHI_CO_BAN", 1500000),  # trùng giá trị cũ
    ])
    def test_gia_tri_khong_hop_le_giu_nguyen_quy_dinh(self, qtv, ma, gia_tri):
        with pytest.raises(ValueError):
            dao.uc7_thay_doi_quy_dinh(ma, gia_tri, qtv.id)
        db.session.rollback()
        assert dao.lay_gia_tri_quy_dinh(MaQuyDinh.HOC_PHI_CO_BAN) == Decimal("1500000")
        assert LichSuQuyDinh.query.count() == 0

    def test_chi_quan_tri_vien_duoc_doi(self, gv1):
        with pytest.raises(ValueError, match="quản trị viên"):
            dao.uc7_thay_doi_quy_dinh("HOC_PHI_CO_BAN", 2000000, gv1.id)


def test_trang_chu_loc_chuc_nang_theo_vai_tro():
    from MainApp.data.enums import VaiTroEnum
    gv = {f["endpoint"] for f in dao.load_features(VaiTroEnum.GIAO_VIEN)}
    qt = {f["endpoint"] for f in dao.load_features(VaiTroEnum.QUAN_TRI_VIEN)}
    assert "hoc_phi.thu_hoc_phi" in gv and "quy_dinh.thay_doi_quy_dinh" not in gv
    assert "quy_dinh.thay_doi_quy_dinh" in qt and "thong_ke.thong_ke" in qt and "hoc_phi.thu_hoc_phi" not in qt
