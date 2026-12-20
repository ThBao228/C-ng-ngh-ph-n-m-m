// Tính tạm tổng tiền trên form thu học phí (server vẫn tính lại khi lưu).
document.addEventListener("DOMContentLoaded", function () {
    const form = document.getElementById("formThu");
    if (!form) return;

    const hocPhi = parseFloat(form.dataset.hocPhi);
    const donGiaAn = parseFloat(form.dataset.donGiaAn);
    const coAn = document.getElementById("coAnBanTru");
    const soNgay = document.getElementById("soNgayAn");
    const dinhDang = (so) => so.toLocaleString("vi-VN") + "đ";

    function capNhat() {
        const anBanTru = coAn.value === "1";
        soNgay.disabled = !anBanTru;
        const ngay = anBanTru ? (parseInt(soNgay.value) || 0) : 0;
        document.getElementById("hienSoNgay").textContent = ngay;
        document.getElementById("tienAn").textContent = dinhDang(ngay * donGiaAn);
        document.getElementById("tongTien").textContent = dinhDang(hocPhi + ngay * donGiaAn);
    }

    coAn.addEventListener("change", capNhat);
    soNgay.addEventListener("input", capNhat);
    capNhat();
});
