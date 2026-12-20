from flask import render_template
from MainApp import app, db, dao
from MainApp.route.danh_sach_tre import danh_sach_tre_bp
from MainApp.route.suc_khoe import suc_khoe_bp
from MainApp.route.thong_ke import thong_ke_bp
from MainApp.route.tim_kiem_hoc_phi import tim_kiem_hoc_phi_bp
from MainApp.route.hoc_phi import hoc_phi_bp


@app.route("/")
def index():
    return render_template("index.html", features=dao.load_features())


app.register_blueprint(suc_khoe_bp)
app.register_blueprint(danh_sach_tre_bp)
app.register_blueprint(thong_ke_bp)
app.register_blueprint(tim_kiem_hoc_phi_bp)
app.register_blueprint(hoc_phi_bp)

if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    app.run(debug=False, port=5001)