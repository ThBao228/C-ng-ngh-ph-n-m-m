import os

from flask import Flask
from flask_login import LoginManager
from flask_sqlalchemy import SQLAlchemy

app = Flask(__name__)
app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "dev-secret-key-quan-li-nha-tre")

# Kết nối MySQL qua pymysql (theo slide). Có thể đổi bằng biến môi trường DATABASE_URI,
# ví dụ khi chạy test sẽ trỏ sang CSDL riêng tredb_test.
app.config["SQLALCHEMY_DATABASE_URI"] = os.getenv(
    "DATABASE_URI", "mysql+pymysql://root:1234@localhost/tredb?charset=utf8mb4"
)
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)

login = LoginManager(app)
login.login_view = "auth.dang_nhap"
login.login_message = "Vui lòng đăng nhập để sử dụng chức năng."
login.login_message_category = "warning"
