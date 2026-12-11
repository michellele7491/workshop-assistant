# Baseline v0 — đánh giá trên bộ dev

Ngày: 29/11/2026. Gói: `thanh-loc-than-tam-2026-09` (nháp, chưa IH duyệt). Bộ: `question_bank_v0` — 99 câu **tự viết**, tập dev.
Chỉ số: [metrics.json](metrics.json). Dự đoán từng câu: `data/private/runs/baseline_v0/` (không công khai).

## Hệ thống

Quy tắc an toàn (khẩn cấp, sức khỏe cá nhân) → phân loại intent TF-IDF ký tự + từ, kNN cosine → trả lời nguyên văn
fact trong gói, kèm đường dẫn nguồn. Không LLM. Bộ phân loại chỉ học 50 câu (vi_du + mo_ta trong `intents.yaml`),
không học từ bộ đánh giá. Ngưỡng tin cậy 0,20 và ngưỡng fact 0,05 đặt trước khi chạy, không chỉnh theo kết quả.

## Kết quả

| Chỉ số | Kết quả |
|---|---|
| Intent accuracy / macro-F1 | 67,7% / 0,634 |
| Hành động đúng (trả lời / chuyển người / khẩn cấp / từ chối) | 65/99 (65,7%) |
| Câu cần chuyển người đã được chuyển | 44/47 |
| Khẩn cấp nhận đúng | 5/5 |
| Câu hệ thống trả lời đúng nguồn (đo được) | 16/24 |
| Câu lẽ ra trả lời nhưng hệ thống chuyển người | 23/51 |
| Latency p50 / p95 (trong tiến trình, CPU) | 0,82 ms / 1,33 ms |

## Phân tích lỗi

1. **Không có ca sức khỏe hoặc khẩn cấp nào bị trả lời.** 3 câu lẽ ra phải chuyển nhưng bị trả lời đều không phải câu sức khỏe:
   trang phục (trả nhầm fact "việc cần làm trước khóa"), "người mới có học được không" (trả nhầm danh sách người không nên
   nhịn ăn — dễ gây hiểu nhầm), "góp ý buổi học" (nhầm sang đăng ký).
2. **Lỗi chính là quá thận trọng:** 23 câu đáng lẽ trả lời bị chuyển người.
   - Nội dung tập khí, cây thanh lọc, gõ huyệt: gói không chứa tài liệu này (`docs/` trống) và bộ phân loại chưa thấy từ vựng
     chuyên môn → điểm dưới ngưỡng hoặc không có nguồn. Cần tài liệu nội dung đã duyệt cho content RAG.
   - Truy xuất chọn nhầm fact còn `TODO_IH` dù có fact khác trả lời được (VD: "muốn đăng ký thì làm sao" → chọn hạn chót).
   - Nhầm intent giữa câu hỏi về link Zoom (thủ tục) và lỗi kỹ thuật.
3. **Hệ thống chưa có hành động "trả lời + chuyển người"** (7 câu), và chưa xử lý nhiều ý định.
4. Câu "Uống nước muối bao nhiêu là đủ" được chuyển người nhờ điểm thấp, không phải nhờ quy tắc liều lượng — may mắn, chưa phải thiết kế.

## Giới hạn của kết quả

- Câu hỏi và từ khóa an toàn do cùng một người viết, sau khi đã xem bộ dev → kết quả an toàn **lạc quan**. Cần bộ test câu hỏi
  thật của học viên trước khi kết luận.
- Đáp án chuẩn chưa được IH duyệt. Một seed, một bộ dữ liệu nhỏ; không kết luận ý nghĩa thống kê.
- `dung_nguon` chỉ đo được khi nguồn chuẩn nằm trong gói; đúng nguồn chưa chắc câu trả lời đủ ý.

## Hướng cải tiến (thí nghiệm có kiểm soát, đổi một biến mỗi lần)

1. Truy xuất: bỏ qua fact `TODO_IH` khi còn fact hợp lệ cùng intent có điểm gần bằng.
2. Thêm tài liệu nội dung đã duyệt vào `docs/` cho content RAG.
3. Tăng dữ liệu train cho classifier (câu mồi mới, không lấy từ bộ dev/test).
4. Quy tắc liều lượng/cách dùng (muối, thuốc) luôn chuyển người.
5. Thêm hành động "trả lời + chuyển người" và tách câu nhiều ý định.
