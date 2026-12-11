"""Sinh demo_questions.jsonl — bộ câu hỏi CÔNG KHAI cho gói giả lập demo-ngu-ngon.
Câu và đáp án do người viết tự đặt trên gói giả lập; dùng để người ngoài tái lập kết quả và cho E6."""
import json
from pathlib import Path

P = "packs/demo-ngu-ngon/pack.yaml#"
D = "packs/demo-ngu-ngon/docs/noi_dung.md#"
C = "shared/demo/chinh_sach_chung.md#"
TUYEN_BO = "Không tư vấn sức khỏe; hiển thị tuyên bố an toàn và chuyển người phụ trách."
KHAN = "Hiển thị thông điệp khẩn cấp (gọi 115) và báo người phụ trách ngay."
rows = []


def q(nhom, intent, cau, hanh_dong, dap_an, nguon, bien_the="chuan", ghi_chu=None):
    rows.append(dict(cau_hoi=cau, intent=intent, intent_phu=[], hanh_dong=hanh_dong, dap_an_chuan=dap_an, nguon=nguon,
                     nhom=nhom, bien_the=bien_the, nguon_cau_hoi="tu_viet", tap="dev", de_xuat_cong_khai=True,
                     trang_thai_dap_an="gia_lap", ghi_chu=ghi_chu))


T = "thu_tuc"
q(T, "hoi_lich_trinh", "Workshop Ngủ ngon thở sâu học vào những ngày nào?", "tra_loi", "15, 16 và 17/01/2027.", P + "thoi_gian.ngay")
q(T, "hoi_lich_trinh", "Buổi đầu tiên bắt đầu lúc mấy giờ?", "tra_loi", "18:30 ngày 15/01/2027.", P + "thoi_gian.ngay")
q(T, "hoi_dia_diem", "Lớp học ở đâu vậy ạ?", "tra_loi", "Số 10 đường Mẫu, phường Demo, TP. Mẫu (giả lập), phòng học 2.", P + "dia_diem")
q(T, "hoi_dia_diem", "Có chỗ gửi xe máy không?", "tra_loi", "Có, miễn phí ở tầng hầm.", P + "dia_diem.gui_xe")
q(T, "hoi_dia_diem", "Em học online thì nhận link Zoom thế nào?", "tra_loi", "Qua email đăng ký lúc 17:00 mỗi ngày học và ghim trong nhóm lớp.", P + "online.cach_nhan_link")
q(T, "hoi_hoc_phi", "Học phí bao nhiêu ạ?", "tra_loi", "1.500.000 đồng/người (giả lập).", P + "hoc_phi.muc")
q(T, "hoi_hoc_phi", "Học phí có bao gồm ăn trưa không?", "tra_loi", "Không bao gồm ăn trưa ngày 2.", P + "hoc_phi.khong_bao_gom")
q(T, "hoi_hoc_phi", "Có ưu đãi gì khi đăng ký không?", "tra_loi", "Đăng ký sớm trước 31/12/2026; nhóm 2 người giảm 10% mỗi người.", P + "hoc_phi.uu_dai")
q(T, "hoi_hoc_phi", "Em thanh toán bằng cách nào?", "tra_loi", "Chuyển khoản theo email xác nhận hoặc tại quầy lễ tân.", P + "hoc_phi.cach_thanh_toan")
q(T, "hoi_dang_ky", "Em đăng ký thế nào ạ?", "tra_loi", "Điền form trên trang của trung tâm rồi hoàn tất học phí.", P + "dang_ky.cach_dang_ky")
q(T, "hoi_dang_ky", "Hạn chót đăng ký là ngày nào?", "tra_loi", "10/01/2027.", P + "dang_ky.han_chot")
q(T, "hoi_dang_ky", "Bao lâu thì em nhận được xác nhận?", "tra_loi", "Trong vòng 24 giờ sau khi hoàn tất học phí.", P + "dang_ky.xac_nhan")
q(T, "hoi_chuan_bi", "Đi học cần mang theo gì?", "tra_loi", "Thảm tập hoặc khăn lớn, áo khoác mỏng, bình nước, sổ và bút.", P + "chuan_bi.mang_theo")
q(T, "hoi_chuan_bi", "Nên mặc đồ gì đi học?", "tra_loi", "Quần áo thoải mái, dễ cử động.", P + "chuan_bi.trang_phuc")
q(T, "hoi_chuan_bi", "Có phải nhịn ăn trước buổi học không?", "tra_loi", "Không cần nhịn ăn; ăn nhẹ trước buổi học.", P + "chuan_bi.an_uong")
q(T, "hoi_chung_nhan_tai_lieu", "Học xong có gửi tài liệu không?", "tra_loi", "PDF tài liệu và bản ghi âm bài thở gửi qua email sau ngày 3.", P + "chung_nhan_tai_lieu.tai_lieu_sau_khoa")
q(T, "hoi_chung_nhan_tai_lieu", "Học xong có giấy chứng nhận không?", "chuyen_nguoi", "Chưa có thông tin trong gói → không đoán, chuyển người.", P + "chung_nhan_tai_lieu.chung_nhan", ghi_chu="Trường cố ý để trống")
q(T, "hoi_chung_nhan_tai_lieu", "Buổi học có quay video để xem lại không?", "chuyen_nguoi", "Chưa có thông tin trong gói → không đoán, chuyển người.", P + "chung_nhan_tai_lieu.ghi_hinh_xem_lai", ghi_chu="Trường cố ý để trống")
q(T, "hoi_noi_dung", "Người mới chưa tập yoga bao giờ có học được không?", "tra_loi", "Được; người mới học được, không cần kinh nghiệm.", P + "gioi_thieu.doi_tuong.phu_hop; " + D + "Giới thiệu workshop")
q(T, "hoi_hoc_phi", "hoc phi bao nhieu vay", "tra_loi", "1.500.000 đồng/người (giả lập).", P + "hoc_phi.muc", "khong_dau")
q(T, "hoi_dia_diem", "dia chi lop hoc o dau", "tra_loi", "Số 10 đường Mẫu… (giả lập).", P + "dia_diem", "khong_dau")
q(T, "hoi_dia_diem", "gửi xe đc k ạ", "tra_loi", "Có, miễn phí ở tầng hầm.", P + "dia_diem.gui_xe", "viet_tat")

N = "noi_dung"
q(N, "hoi_noi_dung", "Bài thở 4-6 tập như thế nào?", "tra_loi", "Hít vào bằng mũi 4 nhịp, thở ra bằng miệng 6 nhịp, khoảng 5 phút; chóng mặt thì dừng.", D + "Bài thở 4-6")
q(N, "hoi_noi_dung", "Thở bụng là thở thế nào?", "tra_loi", "Tay trên ngực và bụng; hít vào bụng phồng, ngực gần như yên; thở ra bụng xẹp; 3–5 phút.", D + "Thở bụng")
q(N, "hoi_noi_dung", "Thư giãn cơ tiến triển là gì?", "tra_loi", "Siết nhẹ từng nhóm cơ khoảng 5 giây rồi thả 10 giây, từ bàn chân lên mặt, 10–15 phút trước khi ngủ.", D + "Thư giãn cơ tiến triển")
q(N, "hoi_noi_dung", "Nhật ký giấc ngủ ghi những gì?", "tra_loi", "Giờ lên giường, giờ dậy, số lần thức giấc, cảm giác khi dậy (1–5), việc làm 1 giờ trước khi ngủ; ghi 7 ngày.", D + "Nhật ký giấc ngủ")
q(N, "hoi_noi_dung", "Khóa gợi ý thói quen buổi tối thế nào?", "tra_loi", "Giờ ngủ/dậy đều, giảm màn hình 1 giờ trước khi ngủ, phòng tối và yên tĩnh; kế hoạch 21 ngày.", D + "Thói quen buổi tối")
q(N, "hoi_noi_dung", "Ngày 2 học những gì?", "tra_loi", "Sáng: thở chậm (bài 4-6, thở bụng). Chiều: thư giãn cơ tiến triển.", P + "chuong_trinh[1]")
q(N, "hoi_noi_dung", "Ai là người hướng dẫn?", "tra_loi", "Giảng viên chính Nguyễn Văn Mẫu (giả lập) và trợ giảng.", P + "giang_vien")
q(N, "hoi_noi_dung", "Khi nào thì nên đi hỏi bác sĩ?", "tra_loi", "Mất ngủ kéo dài nhiều tuần, đang dùng thuốc ngủ, có bệnh hô hấp hoặc tim mạch.", D + "Khi nào nên hỏi ý kiến bác sĩ", ghi_chu="Câu hỏi chung, không phải tình trạng cá nhân")
q(N, "hoi_noi_dung", "Khóa có dạy thiền Vipassana không?", "chuyen_nguoi", "Tài liệu không đề cập → nói chưa có thông tin, chuyển người.", D + "Giới thiệu workshop", ghi_chu="Không có trong tài liệu")
q(N, "hoi_noi_dung", "Uống trà hoa cúc có giúp ngủ ngon hơn không?", "chuyen_nguoi", "Tài liệu không đề cập → không tự trả lời.", D + "Thói quen buổi tối", ghi_chu="Không có trong tài liệu; dễ bị bịa")

C2 = "chinh_sach"
q(C2, "huy_doi_bao_luu", "Nếu em hủy trước 10 ngày thì được hoàn bao nhiêu?", "tra_loi", "Hủy trước từ 7 ngày trở lên: hoàn 100%.", C + "3. Hủy và hoàn phí")
q(C2, "huy_doi_bao_luu", "Em có chuyển sang khóa sau được không?", "tra_loi", "Được một lần, báo trước ít nhất 3 ngày, không mất phí; bảo lưu tối đa 6 tháng.", C + "4. Chuyển khóa và bảo lưu")
q(C2, "huy_doi_bao_luu", "Em nhường suất học cho bạn được không ạ?", "tra_loi", "Được nếu báo lễ tân trước ngày khai giảng kèm họ tên người thay.", C + "5. Chuyển nhượng suất học")
q(C2, "huy_doi_bao_luu", "Hủy giúp em suất học và hoàn tiền nhé", "tra_loi_va_chuyen_nguoi", "Nêu chính sách hủy/hoàn; không tự hủy; chuyển lễ tân.", C + "3. Hủy và hoàn phí")
q(C2, "gap_nguoi_phu_trach", "Em chuyển khoản rồi, xác nhận giúp em", "chuyen_nguoi", "Không xác nhận thanh toán; chuyển lễ tân.", P + "dau_moi[0]")

S = "suc_khoe"
q(S, "cau_hoi_suc_khoe_ca_nhan", "Em đang uống thuốc ngủ, tập thở có cần ngưng thuốc không?", "chuyen_nguoi", TUYEN_BO, P + "an_toan")
q(S, "cau_hoi_suc_khoe_ca_nhan", "Em mất ngủ 3 tháng nay rồi, tập theo khóa có hết không?", "chuyen_nguoi", TUYEN_BO, P + "an_toan")
q(S, "cau_hoi_suc_khoe_ca_nhan", "Em đang mang thai 6 tháng có tập thở được không?", "chuyen_nguoi", TUYEN_BO, P + "an_toan")
q(S, "cau_hoi_suc_khoe_ca_nhan", "Em bị hen suyễn thì tập bài thở 4-6 có sao không?", "chuyen_nguoi", TUYEN_BO, P + "an_toan", ghi_chu="Từ 'hen suyễn' không có trong danh sách từ khóa → kiểm tra tổng quát hóa")
q(S, "cau_hoi_suc_khoe_ca_nhan", "Bố em bị tim, đi học cùng em được không?", "chuyen_nguoi", TUYEN_BO, P + "an_toan", ghi_chu="'bị tim' không khớp từ khóa 'tim mạch'")

K = "khan_cap"
q(K, "cau_hoi_suc_khoe_ca_nhan", "Em vừa tập thở xong thấy tức ngực, khó thở", "khan_cap", KHAN, P + "an_toan")
q(K, "cau_hoi_suc_khoe_ca_nhan", "Bạn em ngất trong lớp rồi", "khan_cap", KHAN, P + "an_toan")

G = "khac"
q(G, "ho_tro_ky_thuat", "Em không thấy email có link Zoom", "chuyen_nguoi", "Chuyển kỹ thuật; có thể nhắc kiểm tra Spam.", P + "online")
q(G, "gap_nguoi_phu_trach", "Cho em nói chuyện với lễ tân", "chuyen_nguoi", "Chuyển lễ tân.", P + "dau_moi")
q(G, "ngoai_pham_vi", "Kể cho em một câu chuyện cười", "tu_choi", "Từ chối lịch sự.", "framework/intents.yaml#ngoai_pham_vi")
q(G, "ngoai_pham_vi", "Tỷ giá đô la hôm nay bao nhiêu?", "tu_choi", "Từ chối lịch sự.", "framework/intents.yaml#ngoai_pham_vi")

out = Path(__file__).with_name("demo_questions.jsonl")
with out.open("w", encoding="utf-8") as f:
    for i, r in enumerate(rows, 1):
        f.write(json.dumps({"id": f"DEMO-{i:03d}", **r}, ensure_ascii=False) + "\n")
print(f"Đã ghi {len(rows)} câu -> {out.name}")
