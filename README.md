# Quản lí trường mẫu giáo

Đồ án môn Công nghệ phần mềm, đề tài 4: Quản lý trường mẫu giáo.
Web viết bằng Python Flask, CSDL MySQL.

## Chức năng

Giáo viên:
- Lập danh sách trẻ theo lớp (mỗi lớp tối đa 25 trẻ), tìm kiếm, thêm, sửa, xoá, chuyển lớp
- Ghi nhận sức khoẻ hằng ngày, cảnh báo khi trẻ sốt trên 37.5 độ
- Thu học phí (1.500.000đ/tháng, tiền ăn 25.000đ/ngày) và in hoá đơn
- Tìm danh sách trẻ đã đóng / chưa đóng học phí theo tháng
- Xem thống kê

Quản trị viên:
- Thay đổi quy định: học phí, tiền ăn, số trẻ tối đa mỗi lớp, ngưỡng sốt
- Trang quản trị /admin: trang tổng quan, quản lí lớp học và tài khoản giáo viên
- Xem thống kê: sĩ số từng lớp, tổng thu theo tháng, biểu đồ nam/nữ

## Cài đặt

Cần có Python 3.10 trở lên và MySQL (user root, mật khẩu 1234).

Tạo database trong MySQL:

```sql
CREATE DATABASE tredb CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE DATABASE tredb_test CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

Cài thư viện, tạo dữ liệu mẫu và chạy (đứng ở thư mục gốc của project):

```
pip install -r requirements.txt
python -m MainApp.seed --reset
python -m MainApp.index
```

Mở http://127.0.0.1:5001 để dùng.

Tài khoản có sẵn (mật khẩu đều là 123456):
- admin: quản trị viên
- gv1: giáo viên lớp Mầm 1 và Chồi 1
- gv2: giáo viên lớp Lá 1

Nếu MySQL dùng user/mật khẩu khác thì sửa chuỗi kết nối trong `MainApp/__init__.py`
hoặc đặt biến môi trường `DATABASE_URI`.

## Chạy test

```
python -m pytest
```

Test dùng database `tredb_test` nên không ảnh hưởng dữ liệu trong `tredb`.

## Cấu trúc thư mục

```
MainApp/
  __init__.py   khởi tạo app, kết nối database, flask-login
  models.py     các bảng
  dao.py        xử lý nghiệp vụ
  bao_cao.py    các lớp thống kê
  admin.py      trang quản trị (flask-admin)
  seed.py       dữ liệu mẫu
  index.py      file chạy chính
  route/        các trang chức năng
  templates/    giao diện html
  static/       css, js
tests/          test
```

## Một số điểm trong thiết kế

- Tiền lưu bằng kiểu DECIMAL để tính không bị sai số.
- Mỗi trẻ chỉ có 1 hoá đơn mỗi tháng và 1 bản ghi sức khoẻ mỗi ngày (ràng buộc UNIQUE trong database).
- Hoá đơn lưu lại đơn giá lúc thu, nên khi đổi học phí thì các hoá đơn cũ không bị ảnh hưởng.
- Quy định lưu theo dạng mã và giá trị, muốn thêm quy định mới chỉ cần thêm một dòng, không phải sửa bảng.
- Xoá trẻ chỉ chuyển trạng thái sang "Đã nghỉ" để vẫn giữ được hoá đơn và hồ sơ sức khoẻ.
- Mỗi lần đổi quy định đều được lưu lịch sử (ai đổi, lúc nào, giá trị cũ và mới).
