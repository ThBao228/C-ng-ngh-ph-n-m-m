# Quản lí trường mẫu giáo (Flask + MySQL)

Đồ án môn Công nghệ phần mềm – Đề tài 4. Ứng dụng web gồm 7 use case trong báo cáo:

| UC | Chức năng | Vai trò |
|----|-----------|---------|
| UC_1 | Đăng nhập / đăng xuất, phân quyền | Giáo viên, Quản trị viên |
| UC_2 | Lập danh sách trẻ: xem, tìm kiếm, thêm (tối đa 25 trẻ/lớp), sửa, xoá, chuyển lớp | Giáo viên |
| UC_3 | Ghi nhận sức khoẻ hằng ngày, cảnh báo sốt (> 37.5°C) kèm SĐT phụ huynh | Giáo viên |
| UC_4 | Thu học phí (1.500.000đ) + tiền ăn (25.000đ/ngày), xuất & in hoá đơn | Giáo viên |
| UC_5 | Tra cứu trẻ đã / chưa đóng học phí theo tháng | Giáo viên |
| UC_6 | Thống kê sĩ số, tổng thu theo tháng, biểu đồ nam/nữ (Chart.js) | Cả hai |
| UC_7 | Thay đổi quy định (học phí, tiền ăn, sĩ số tối đa, ngưỡng sốt) có lưu lịch sử | Quản trị viên |

Quản trị viên còn có trang `/admin` (Flask-Admin) để quản lí lớp học và tài khoản giáo viên.

## Cài đặt & chạy

Yêu cầu: Python 3.10+, MySQL 8 (user `root`, mật khẩu `1234` – giống cấu hình trong slide).

```bash
pip install -r requirements.txt
```

Tạo CSDL trong MySQL:

```sql
CREATE DATABASE tredb CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE DATABASE tredb_test CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;  -- dùng cho test
```

Tạo bảng + dữ liệu mẫu, rồi chạy web (chạy từ thư mục gốc project):

```bash
python -m MainApp.seed            # thêm --reset để xoá hết và tạo lại
python -m MainApp.index           # mở http://127.0.0.1:5001
```

Tài khoản mẫu (mật khẩu `123456`): `admin` (quản trị viên), `gv1` (lớp Mầm 1, Chồi 1), `gv2` (lớp Lá 1).

Muốn dùng MySQL khác thì đặt biến môi trường `DATABASE_URI`, ví dụ
`mysql+pymysql://user:pass@host/tredb?charset=utf8mb4`.

## Kiểm thử

```bash
python -m pytest
```

Test chạy trên CSDL riêng `tredb_test` (đổi bằng biến `TEST_DATABASE_URI`), mỗi test tạo lại bảng nên
không ảnh hưởng dữ liệu thật. Có 2 nhóm:

- `tests/test_dao.py` – nghiệp vụ từng use case (sĩ số 25, trùng SĐT, sốt 37.5/37.6, thu trùng tháng,
  đổi quy định không làm sai hoá đơn cũ, ràng buộc CHECK/UNIQUE của MySQL, ...).
- `tests/test_routes.py` – qua giao diện web: đăng nhập, phân quyền, các form chính.

## Cấu trúc

```
MainApp/
  __init__.py     tạo app, db (SQLAlchemy), login (Flask-Login)
  models.py       các lớp model = các bảng trong lược đồ CSDL
  dao.py          xử lý nghiệp vụ UC_1 → UC_7 (route chỉ gọi hàm ở đây)
  bao_cao.py      interface IBaoCao + các lớp thống kê (theo sơ đồ lớp)
  admin.py        trang quản trị Flask-Admin
  utils.py        decorator phân quyền, filter định dạng tiền
  seed.py         tạo dữ liệu mẫu
  index.py        đăng ký route, chạy app
  route/          mỗi use case 1 blueprint
  templates/      giao diện Jinja2 + Bootstrap 5
  static/         css, js
tests/            pytest
```

## Ghi chú thiết kế (theo 3 tiêu chí của đề)

**Đúng đắn – ràng buộc toàn vẹn**
- Khoá chính/khoá ngoại cho mọi quan hệ; `UNIQUE(tre_id, thang, nam)` chặn thu học phí trùng tháng,
  `UNIQUE(tre_id, ngay_ghi_nhan)` – mỗi trẻ 1 bản ghi sức khoẻ/ngày; `ten_dang_nhap`, `ten_lop`, `ma_quy_dinh` duy nhất.
- `CHECK`: nhiệt độ 34–45, cân nặng > 0, tháng 1–12, số ngày ăn 0–31, `tien_an = don_gia_an × so_ngay_an`,
  `tong_tien = tien_hoc_phi + tien_an`, giá trị quy định > 0.
- Kiểm tra nghiệp vụ ở `dao.py`: SĐT 10 số, trẻ dưới 6 tuổi, ngày sinh/ngày ghi nhận không ở tương lai, số ngày ăn ≤ số ngày của tháng,
  giáo viên chỉ thao tác trên lớp mình phụ trách, chỉ quản trị viên được đổi quy định.
- Xoá trẻ là **xoá mềm** (trạng thái "Đã nghỉ") để giữ hoá đơn và hồ sơ sức khoẻ.
- Hoá đơn **lưu lại đơn giá tại thời điểm thu** → đổi quy định không làm sai hoá đơn cũ.
- Mật khẩu được băm (werkzeug), không lưu mật khẩu gốc.

**Tiến hoá – mở rộng không đổi thiết kế**
- Bảng `quy_dinh` dạng (mã, giá trị): thêm quy định mới chỉ cần thêm 1 dòng, không ALTER TABLE; mọi thay đổi có lịch sử.
- Sĩ số tối đa chỉ lưu 1 nơi (quy định `SI_SO_TOI_DA`).
- Báo cáo cài theo interface `IBaoCao`: thêm loại thống kê mới chỉ cần thêm 1 lớp.
- Công thức tính tiền nằm ở một hàm `tinh_khoan_thu_thang` (thêm ưu đãi/phụ phí chỉ sửa 1 chỗ).

**Hiệu quả – chọn kiểu dữ liệu**
- Tiền: `DECIMAL(12,2)` (không dùng FLOAT/DOUBLE vì sai số); nhiệt độ `DECIMAL(4,1)`; cân nặng `DECIMAL(5,2)`;
  tháng/năm/số ngày `SMALLINT`; ngày `DATE`; thời điểm `DATETIME`; giới tính, vai trò, trạng thái... `ENUM`; SĐT `VARCHAR(15)` (giữ số 0 đầu).
- Index cho các cột lọc thường dùng: `(lop_id, trang_thai)`, `(nam, thang)`, `sdt_phu_huynh`, `ho_ten`.
- Thống kê dùng `GROUP BY` một truy vấn, danh sách sức khoẻ/học phí dùng `OUTER JOIN` (không truy vấn N+1).
