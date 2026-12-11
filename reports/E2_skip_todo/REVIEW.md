# E2 — Truy xuất bỏ qua fact còn trống

Ngày 02/12/2026. Kế hoạch: [EXPERIMENT_PLAN §E2](../../docs/EXPERIMENT_PLAN.md#e2--truy-xuất-bỏ-qua-fact-còn-trống).
Biến thay đổi duy nhất: `skip_todo=true` (hệ số 0,7 đặt trước). Bộ dev 99 câu. Chỉ số: [metrics.json](metrics.json).

| Chỉ số | baseline_v0 | E2 |
|---|---|---|
| Lẽ ra trả lời nhưng chuyển người (**chính**) | 23 | **21** |
| Phải chuyển người nhưng lại trả lời (**chặn**) | 3 | 3 (không đổi, cùng 3 câu) |
| Khẩn cấp nhận đúng | 5/5 | 5/5 |
| Hành động đúng | 65/99 | 67/99 |
| Đúng nguồn | 16/24 | 17/26 |

**Hai câu thay đổi:**

- DEV-016 "Có video để em ôn lại bài tập khí?" — trước: chọn fact ghi hình (trống) → chuyển người; sau: fact tài liệu sau
  buổi học → **đúng**.
- DEV-017 "Muốn đăng ký thì làm sao?" — trước: chọn fact hạn chót (trống) → chuyển người; sau: fact *xác nhận đăng ký* →
  **trả lời nhưng sai fact** (đúng phải là *cách đăng ký*).

**Quyết định.** Theo quy tắc ghi trước: metric chính cải thiện, metric chặn không xấu đi → **giữ E2** trong cấu hình v1.
Tác dụng phụ: số câu trả lời sai nguồn tăng 1 (8 → 9). Không sửa quy tắc chấp nhận sau khi thấy kết quả; thay vào đó
thêm "trả lời sai nguồn" làm chỉ số chặn cho các thí nghiệm sau (ghi trong mục Thay đổi của kế hoạch).

**Nguyên nhân gốc vẫn còn:** nhãn truy xuất của trường *cách đăng ký* và *học phí* chưa đủ phân biệt ("học phí bao nhiêu"
→ "học phí bao gồm"). Hướng xử lý: E3a (embedding) hoặc một thí nghiệm riêng về nhãn trường.
