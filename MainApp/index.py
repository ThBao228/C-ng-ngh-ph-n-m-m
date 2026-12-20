from flask import render_template
from flask_login import current_user, login_required

from MainApp import admin, app, dao, db, utils  # noqa: F401  (admin, utils: đăng ký trang quản trị & filter)
from MainApp.route.auth import auth_bp
from MainApp.route.danh_sach_tre import danh_sach_tre_bp
from MainApp.route.hoc_phi import hoc_phi_bp
from MainApp.route.quy_dinh import quy_dinh_bp
from MainApp.route.suc_khoe import suc_khoe_bp
from MainApp.route.thong_ke import thong_ke_bp
from MainApp.route.tim_kiem_hoc_phi import tim_kiem_hoc_phi_bp


@app.route("/")
@login_required
def index():
    return render_template("index.html", features=dao.load_features(current_user.vai_tro))


for bp in (auth_bp, danh_sach_tre_bp, suc_khoe_bp, hoc_phi_bp, tim_kiem_hoc_phi_bp, thong_ke_bp, quy_dinh_bp):
    app.register_blueprint(bp)


if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    app.run(debug=True, port=5001)
