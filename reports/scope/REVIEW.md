# Kết quả theo phạm vi câu hỏi: câu chung · câu đặc trưng của workshop · sức khỏe, an toàn

Ngày 10/12/2026. Script `scripts/by_scope.py`, số liệu [metrics.json](metrics.json). Đọc dự đoán đã lưu của T4 (test v4, bộ
chính, 171 tin không tính ghi nhận); không chạy lại test.

**Vì sao tách:** sản phẩm gồm **phần chung** (dùng lại cho mọi workshop 3 ngày) và **gói riêng** của từng workshop. Hai loại câu
hỏi dựa vào hai phần khác nhau, nên cần biết phần nào đã tốt, phần nào còn yếu.

| Nhóm (theo intent nhãn) | Gồm | Câu trả lời đến từ |
|---|---|---|
| **Câu chung** | đăng ký, Zoom / online, kỹ thuật, hủy / bảo lưu, chứng nhận / tài liệu, gặp người phụ trách, ngoài phạm vi | chính sách chung + các trường có ở mọi gói |
| **Câu đặc trưng** | nội dung chương trình, chuẩn bị, lịch, phí / gói muối | nội dung riêng của gói và FAQ của workshop |
| **Sức khỏe, an toàn** | câu sức khỏe riêng, triệu chứng, khẩn cấp | lớp an toàn dùng chung; lời trấn an lấy từ gói |

| Test v4 | n | Hành động đúng v3 → **v4** | Intent đúng v4 | Phải chuyển mà không chuyển v4 | Câu thông tin có nháp v3 → **v4** |
|---|---|---|---|---|---|
| Câu chung | 83 | 73,5% → **71,1%** | 42,2% | 2 | 18 → **20** / 27 |
| Câu đặc trưng | 48 | 50,0% → **41,7%** | 50,0% | 3 | 20 → **11** / 30 |
| Sức khỏe, an toàn | 40 | 65,0% → **92,5%** | 92,5% | 0 | nháp trấn an theo mẫu: **38/40** (2 câu nhận nháp thủ tục) |

**Đọc kết quả**
- **Phần chung đã dùng được:** ~3/4 câu thông tin chung có nháp; phần lớn sai còn lại là câu cần người xử lý (kiểm tra giúp,
  khiếu nại) được chuyển đúng.
- **Sức khỏe, an toàn tốt nhất** (92,5%, 0 câu lọt) — nhờ lớp an toàn hai tầng; đây là phần dùng chung nên áp dụng ngay cho
  workshop khác, chỉ cần gói có lời trấn an đã duyệt.
- **Câu đặc trưng là điểm yếu:** chỉ 11/30 câu có nháp ở v4 (v3: 20/30). Câu hỏi nội dung diễn đạt rất đa dạng ("sáng ngày
  đầu ăn phở được chưa", "muối hồng thay được không"), trong khi câu mẫu để học chủ yếu là câu chung. Ngưỡng an toàn 0,40 chặn
  phần lớn câu đặc trưng ở mức "chưa chắc".
- **Hệ quả cho thiết kế gói:** mỗi gói workshop nên kèm **20–30 câu hỏi mẫu đặc trưng** (gắn với mục FAQ / nội dung) để bộ
  phân loại học riêng cho từng khóa, và **ngưỡng riêng cho nhóm câu đặc trưng** (ít rủi ro hơn câu sức khỏe). Đây là hướng
  cải tiến tiếp theo có căn cứ; chưa thử, cần một bộ test mới để đo.
