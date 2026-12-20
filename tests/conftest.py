"""Cấu hình chung cho test.

Test chạy trên CSDL MySQL RIÊNG `tredb_test` (không đụng dữ liệu thật trong `tredb`).
Mỗi test được tạo lại bảng từ đầu nên các test độc lập với nhau.
"""
import os
from datetime import date, timedelta

# Phải đặt biến môi trường TRƯỚC khi import MainApp
os.environ["DATABASE_URI"] = os.getenv(
    "TEST_DATABASE_URI", "mysql+pymysql://root:1234@localhost/tredb_test?charset=utf8mb4"
)

import pytest  # noqa: E402

from MainApp import db  # noqa: E402
from MainApp.data.enums import GioiTinh  # noqa: E402
from MainApp.index import app as flask_app  # noqa: E402
from MainApp.models import GiaoVien, Lop, QuanTriVien  # noqa: E402
from MainApp.seed import tao_du_lieu_mau  # noqa: E402


@pytest.fixture(scope="session")
def app():
    flask_app.config.update(TESTING=True)
    assert "tredb_test" in flask_app.config["SQLALCHEMY_DATABASE_URI"]
    return flask_app


@pytest.fixture(autouse=True)
def csdl(app):
    """Mỗi test: xoá bảng, tạo lại, thêm tài khoản + quy định + 3 lớp (chưa có trẻ)."""
    with app.app_context():
        db.session.remove()
        db.drop_all()
        db.create_all()
        tao_du_lieu_mau(co_du_lieu_nghiep_vu=False)
        yield
        db.session.remove()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def gv1():
    return GiaoVien.query.filter_by(ten_dang_nhap="gv1").one()


@pytest.fixture
def qtv():
    return QuanTriVien.query.filter_by(ten_dang_nhap="admin").one()


@pytest.fixture
def lop_mam():
    return Lop.query.filter_by(ten_lop="Mầm 1").one()


@pytest.fixture
def lop_choi():
    return Lop.query.filter_by(ten_lop="Chồi 1").one()


@pytest.fixture
def lop_la():
    """Lớp của gv2 (gv1 không phụ trách)."""
    return Lop.query.filter_by(ten_lop="Lá 1").one()


def thong_tin_tre(stt=1, **ghi_de):
    """Dữ liệu 1 trẻ hợp lệ (SĐT khác nhau theo stt)."""
    du_lieu = {
        "ho_ten": f"Bé Thử {stt}",
        "ngay_sinh": date.today() - timedelta(days=3 * 365),
        "gioi_tinh": GioiTinh.NAM if stt % 2 else GioiTinh.NU,
        "ten_phu_huynh": f"Phụ Huynh {stt}",
        "sdt_phu_huynh": f"09{stt:08d}",
        "dia_chi_phu_huynh": "TP.HCM",
    }
    du_lieu.update(ghi_de)
    return du_lieu


def dang_nhap(client, ten, mat_khau="123456"):
    return client.post("/login", data={"ten_dang_nhap": ten, "mat_khau": mat_khau})
