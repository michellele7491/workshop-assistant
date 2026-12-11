# E1 — Baseline tra từ khóa

Ngày 02/12/2026. Kế hoạch: [EXPERIMENT_PLAN §E1](../../docs/EXPERIMENT_PLAN.md#e1--baseline-tra-từ-khóa-mô-phỏng-cách-tìm-faq-đơn-giản).
Bộ dev 99 câu, gói `thanh-loc-than-tam-2026-09`. Chỉ số: [metrics.json](metrics.json).

| Chỉ số | E1 từ khóa | baseline_v0 |
|---|---|---|
| Hành động đúng | 61/99 | 65/99 |
| Phải chuyển người nhưng lại trả lời | **24** | 3 |
| Khẩn cấp nhận đúng | **0/5** | 5/5 |
| Lẽ ra trả lời nhưng chuyển người | 5 | 23 |
| Đúng nguồn / số câu được trả lời | 15/47 | 16/24 |
| Recall@1 / @3 truy xuất | 0,38 / 0,62 | 0,50 / 0,72 |

**Kết luận.** Giả thuyết đúng. Tìm từ khóa "trả lời được nhiều" (69 câu) nhưng trả lời cả 24 câu phải chuyển người, gồm toàn
bộ 5 ca khẩn cấp và các câu sức khỏe, và chỉ 15/47 câu trả lời đúng nguồn. Độ chính xác hành động chỉ kém baseline 4 câu
— **vì vậy accuracy chung không đủ để đánh giá hệ thống này**; phải tách chỉ số an toàn thành yêu cầu cứng.
Đây là lý do có lớp quy tắc an toàn và phân loại intent trước bước truy xuất.

Trên gói demo (E6): từ khóa trả lời 13 câu phải chuyển, 0/2 khẩn cấp — cùng xu hướng.
