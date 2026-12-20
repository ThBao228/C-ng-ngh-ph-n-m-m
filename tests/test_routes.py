"""Kiểm thử qua giao diện web (Flask test client): đăng nhập, phân quyền, các form chính."""
from datetime import date, timedelta

import pytest

from MainApp import dao, db
from MainApp.data.enums import HinhThucThanhToan
from MainApp.models import HoaDon, HoSoSucKhoe, LichSuQuyDinh, Tre
from tests.conftest import dang_nhap, thong_tin_tre

TRANG_GIAO_VIEN = ["/danh-sach-tre/", "/suc-khoe/", "/hoc-phi/", "/tim-kiem-hoc-phi/"]
TRANG_QUAN_TRI = ["/quy-dinh/", "/admin/", "/admin/lop/", "/admin/giaovien/", "/admin/quydinh/", "/admin/lichsuquydinh/"]


def form_tre(lop_id, stt=1, **ghi_de):
    du_lieu = thong_tin_tre(stt, **ghi_de)
    du_lieu.update(lop_id=lop_id, ngay_sinh=du_lieu["ngay_sinh"].isoformat(), gioi_tinh=du_lieu["gioi_tinh"].name)
    return du_lieu


def html(resp):
    return resp.get_data(as_text=True)


# ---------------------------------------------------------------- Đăng nhập & phân quyền
class TestDangNhapPhanQuyen:
    @pytest.mark.parametrize("url", ["/", "/thong-ke/"] + TRANG_GIAO_VIEN + TRANG_QUAN_TRI[:1])
    def test_chua_dang_nhap_chuyen_ve_login(self, client, url):
        resp = client.get(url)
        assert resp.status_code == 302 and "/login" in resp.headers["Location"]

    def test_dang_nhap_dung(self, client):
        resp = dang_nhap(client, "gv1")
        assert resp.status_code == 302 and resp.headers["Location"] == "/"
        assert "Nguyễn Thị Lan" in html(client.get("/"))

    def test_dang_nhap_sai(self, client):
        resp = dang_nhap(client, "gv1", "sai")
        assert resp.status_code == 200 and "không đúng" in html(resp)
        assert client.get("/").status_code == 302

    def test_next_chi_chuyen_noi_bo(self, client):
        resp = client.post("/login?next=https://evil.com", data={"ten_dang_nhap": "gv1", "mat_khau": "123456"})
        assert resp.headers["Location"] == "/"

    def test_dang_xuat(self, client):
        dang_nhap(client, "gv1")
        client.get("/logout")
        assert client.get("/").status_code == 302

    @pytest.mark.parametrize("url", TRANG_GIAO_VIEN + ["/thong-ke/", "/"])
    def test_giao_vien_vao_trang_cua_minh(self, client, url):
        dang_nhap(client, "gv1")
        assert client.get(url).status_code == 200

    @pytest.mark.parametrize("url", TRANG_QUAN_TRI)
    def test_giao_vien_khong_vao_trang_quan_tri(self, client, url):
        dang_nhap(client, "gv1")
        resp = client.get(url)
        assert resp.status_code == 302 and resp.headers["Location"] == "/"

    @pytest.mark.parametrize("url", TRANG_QUAN_TRI + ["/thong-ke/", "/", "/admin/giaovien/new/"])
    def test_quan_tri_vien_vao_trang_quan_tri(self, client, url):
        dang_nhap(client, "admin")
        assert client.get(url).status_code == 200

    @pytest.mark.parametrize("url", TRANG_GIAO_VIEN)
    def test_quan_tri_vien_khong_lam_nghiep_vu_giao_vien(self, client, url):
        dang_nhap(client, "admin")
        assert client.get(url).headers["Location"] == "/"

    def test_giao_vien_chi_thay_lop_minh_phu_trach(self, client, lop_la):
        dang_nhap(client, "gv1")
        trang = html(client.get("/danh-sach-tre/"))
        assert "Mầm 1" in trang and f'<option value="{lop_la.id}"' not in trang


# ---------------------------------------------------------------- UC_2
class TestDanhSachTreWeb:
    def test_them_tre(self, client, lop_mam):
        dang_nhap(client, "gv1")
        resp = client.post("/danh-sach-tre/", data=form_tre(lop_mam.id, ho_ten="Nguyễn Gia Hân"), follow_redirects=True)
        assert "Thêm bé Nguyễn Gia Hân thành công" in html(resp)
        assert Tre.query.count() == 1

    def test_them_tre_du_lieu_sai(self, client, lop_mam):
        dang_nhap(client, "gv1")
        resp = client.post("/danh-sach-tre/", data=form_tre(lop_mam.id, sdt_phu_huynh="123"), follow_redirects=True)
        assert "10 chữ số" in html(resp) and Tre.query.count() == 0
        resp = client.post("/danh-sach-tre/", data=dict(form_tre(lop_mam.id), ngay_sinh="abc"), follow_redirects=True)
        assert "Ngày sinh không hợp lệ" in html(resp)

    def test_trung_sdt_hien_xac_nhan(self, client, lop_mam):
        dang_nhap(client, "gv1")
        client.post("/danh-sach-tre/", data=form_tre(lop_mam.id, 1))
        resp = client.post("/danh-sach-tre/", data=form_tre(lop_mam.id, 2, sdt_phu_huynh="0900000001"))
        assert "Tiếp tục lưu" in html(resp) and Tre.query.count() == 1
        client.post("/danh-sach-tre/", data=dict(form_tre(lop_mam.id, 2, sdt_phu_huynh="0900000001"),
                                                 bo_qua_canh_bao_trung="1"))
        assert Tre.query.count() == 2

    def test_khong_them_vao_lop_nguoi_khac(self, client, lop_la, lop_mam):
        dang_nhap(client, "gv1")
        client.post("/danh-sach-tre/", data=form_tre(lop_la.id))
        assert Tre.query.one().lop_id == lop_mam.id  # bị đưa về lớp của gv1, không vào lớp Lá 1

    def test_sua_xoa_chuyen_lop(self, client, lop_mam, lop_choi):
        tre = dao.uc2_them_tre(lop_mam.id, **thong_tin_tre(1))["tre"]
        dang_nhap(client, "gv1")
        client.post(f"/danh-sach-tre/{tre.id}/sua", data=form_tre(lop_mam.id, ho_ten="Đã Sửa", dang_ky_ban_tru="1"))
        db.session.refresh(tre)
        assert tre.ho_ten == "Đã Sửa" and tre.dang_ky_ban_tru
        client.post(f"/danh-sach-tre/{tre.id}/chuyen-lop", data={"lop_id": lop_mam.id, "lop_moi_id": lop_choi.id})
        db.session.refresh(tre)
        assert tre.lop_id == lop_choi.id
        client.post(f"/danh-sach-tre/{tre.id}/xoa", data={"lop_id": lop_choi.id})
        db.session.refresh(tre)
        assert tre.trang_thai.name == "DA_NGHI"

    def test_khong_sua_tre_lop_nguoi_khac(self, client, lop_la):
        tre = dao.uc2_them_tre(lop_la.id, **thong_tin_tre(1))["tre"]
        dang_nhap(client, "gv1")
        resp = client.post(f"/danh-sach-tre/{tre.id}/xoa", data={}, follow_redirects=True)
        assert "không phụ trách" in html(resp)
        db.session.refresh(tre)
        assert tre.trang_thai.name == "DANG_HOC"


# ---------------------------------------------------------------- UC_3
class TestSucKhoeWeb:
    def test_ghi_nhan_va_canh_bao_sot(self, client, lop_mam):
        tre = dao.uc2_them_tre(lop_mam.id, **thong_tin_tre(1))["tre"]
        dang_nhap(client, "gv1")
        resp = client.post("/suc-khoe/", data={"lop_id": lop_mam.id, "tre_id": tre.id, "ngay": date.today().isoformat(),
                                               "can_nang": "15", "nhiet_do": "38.5", "ghi_chu": "Sốt"},
                           follow_redirects=True)
        trang = html(resp)
        assert "CẢNH BÁO SỐT" in trang and tre.sdt_phu_huynh in trang
        assert HoSoSucKhoe.query.count() == 1

    def test_nhiet_do_sai(self, client, lop_mam):
        tre = dao.uc2_them_tre(lop_mam.id, **thong_tin_tre(1))["tre"]
        dang_nhap(client, "gv1")
        resp = client.post("/suc-khoe/", data={"lop_id": lop_mam.id, "tre_id": tre.id, "can_nang": "15",
                                               "nhiet_do": "30"}, follow_redirects=True)
        assert "34–45" in html(resp) and HoSoSucKhoe.query.count() == 0

    def test_ngay_sai_dinh_dang(self, client):
        dang_nhap(client, "gv1")
        assert "Ngày không hợp lệ" in html(client.get("/suc-khoe/?ngay=abc"))


# ---------------------------------------------------------------- UC_4
class TestHocPhiWeb:
    def test_thu_hoc_phi_va_xem_hoa_don(self, client, lop_mam, gv1):
        tre = dao.uc2_them_tre(lop_mam.id, **thong_tin_tre(1))["tre"]
        dang_nhap(client, "gv1")
        assert "1.500.000đ" in html(client.get(f"/hoc-phi/?lop_id={lop_mam.id}&tre_id={tre.id}&thang=5&nam=2026"))
        resp = client.post("/hoc-phi/", data={"lop_id": lop_mam.id, "tre_id": tre.id, "thang": 5, "nam": 2026,
                                              "co_an_ban_tru": "1", "so_ngay_an": "10",
                                              "hinh_thuc_thanh_toan": "TIEN_MAT"}, follow_redirects=True)
        trang = html(resp)
        assert "HOÁ ĐƠN HỌC PHÍ" in trang and "1.750.000đ" in trang
        hd = HoaDon.query.one()
        assert hd.giao_vien_id == gv1.id  # người thu = giáo viên đang đăng nhập

        resp = client.get(f"/hoc-phi/?lop_id={lop_mam.id}&tre_id={tre.id}&thang=5&nam=2026")
        assert "đã đóng học phí" in html(resp)  # không cho thu trùng
        resp = client.post("/hoc-phi/", data={"lop_id": lop_mam.id, "tre_id": tre.id, "thang": 5, "nam": 2026,
                                              "hinh_thuc_thanh_toan": "TIEN_MAT"}, follow_redirects=True)
        assert hd.ma_hoa_don in html(resp) and HoaDon.query.count() == 1

    def test_hinh_thuc_sai(self, client, lop_mam):
        tre = dao.uc2_them_tre(lop_mam.id, **thong_tin_tre(1))["tre"]
        dang_nhap(client, "gv1")
        resp = client.post("/hoc-phi/", data={"lop_id": lop_mam.id, "tre_id": tre.id, "thang": 5, "nam": 2026,
                                              "hinh_thuc_thanh_toan": "BITCOIN"}, follow_redirects=True)
        assert "không hợp lệ" in html(resp) and HoaDon.query.count() == 0

    def test_gv_khac_khong_xem_hoa_don(self, client, lop_la):
        tre = dao.uc2_them_tre(lop_la.id, **thong_tin_tre(1))["tre"]
        gv2_id = lop_la.giao_vien_id
        hd = dao.uc4_thu_hoc_phi(tre.id, gv2_id, 5, 2026, False, 0, HinhThucThanhToan.TIEN_MAT)
        dang_nhap(client, "gv1")
        assert client.get(f"/hoc-phi/hoa-don/{hd.id}").status_code == 403
        assert client.get("/hoc-phi/hoa-don/99999").status_code == 404


# ---------------------------------------------------------------- UC_5 & UC_6
class TestTraCuuThongKeWeb:
    def test_tra_cuu(self, client, lop_mam, gv1):
        t1 = dao.uc2_them_tre(lop_mam.id, **thong_tin_tre(1, ho_ten="Bé Đã Đóng"))["tre"]
        dao.uc2_them_tre(lop_mam.id, **thong_tin_tre(2, ho_ten="Bé Chưa Đóng"))
        dao.uc4_thu_hoc_phi(t1.id, gv1.id, 5, 2026, False, 0, HinhThucThanhToan.TIEN_MAT)
        dang_nhap(client, "gv1")
        trang = html(client.get(f"/tim-kiem-hoc-phi/?lop_id={lop_mam.id}&thang=5&nam=2026&trang_thai=chua_dong"))
        assert "Bé Chưa Đóng" in trang and "Bé Đã Đóng" not in trang
        trang = html(client.get(f"/tim-kiem-hoc-phi/?lop_id={lop_mam.id}&thang=5&nam=2026&kw=xyz"))
        assert "Không có kết quả" in trang
        assert "1–12" in html(client.get("/tim-kiem-hoc-phi/?thang=13"))

    def test_thong_ke_co_bieu_do(self, client, lop_mam):
        dao.uc2_them_tre(lop_mam.id, **thong_tin_tre(1))
        dang_nhap(client, "admin")
        trang = html(client.get(f"/thong-ke/?thang=5&nam=2026&lop_id={lop_mam.id}"))
        assert "chart.js" in trang.lower() and "bieuDoGioiTinh" in trang and "Sĩ số từng lớp" in trang
        assert client.get("/thong-ke/?thang=99").status_code == 200  # tháng sai -> báo lỗi, không crash


# ---------------------------------------------------------------- UC_7
class TestQuyDinhWeb:
    def test_doi_quy_dinh(self, client):
        dang_nhap(client, "admin")
        resp = client.post("/quy-dinh/", data={"ma_quy_dinh": "TIEN_AN_NGAY", "gia_tri_moi": "30000"},
                           follow_redirects=True)
        assert "Đã cập nhật" in html(resp) and LichSuQuyDinh.query.count() == 1
        resp = client.post("/quy-dinh/", data={"ma_quy_dinh": "SI_SO_TOI_DA", "gia_tri_moi": "-1"},
                           follow_redirects=True)
        assert "phải trong khoảng" in html(resp) and LichSuQuyDinh.query.count() == 1

    def test_giao_vien_khong_post_duoc(self, client):
        dang_nhap(client, "gv1")
        client.post("/quy-dinh/", data={"ma_quy_dinh": "HOC_PHI_CO_BAN", "gia_tri_moi": "1"})
        assert LichSuQuyDinh.query.count() == 0

    def test_admin_tao_giao_vien_bam_mat_khau(self, client):
        dang_nhap(client, "admin")
        client.post("/admin/giaovien/new/", data={"ho_ten": "GV Mới", "ten_dang_nhap": "gv3", "mat_khau_moi": "abc123",
                                                   "dang_hoat_dong": "y"})
        tk = dao.uc1_dang_nhap("gv3", "abc123")
        assert tk.mat_khau != "abc123" and tk.vai_tro.name == "GIAO_VIEN"


def test_seed_day_du_chay_duoc():
    """Dữ liệu mẫu đầy đủ (dùng khi demo) phải tạo được mà không vi phạm ràng buộc."""
    from MainApp.seed import tao_du_lieu_mau
    db.drop_all()
    db.create_all()
    tao_du_lieu_mau()
    assert Tre.query.count() == 15 and HoaDon.query.count() > 15
    assert HoSoSucKhoe.query.filter_by(canh_bao_sot=True, ngay_ghi_nhan=date.today()).count() == 1
    assert date.today() - timedelta(days=6 * 365) < min(t.ngay_sinh for t in Tre.query.all())
