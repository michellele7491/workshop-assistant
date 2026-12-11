# E7 — Mỗi gói kèm câu hỏi mẫu đặc trưng của workshop

Ngày 10/12/2026. Kế hoạch ghi trước: [EXPERIMENT_PLAN §E7](../../docs/EXPERIMENT_PLAN.md). Script `scripts/run_e7.py`, số liệu
[metrics.json](metrics.json). Biến duy nhất: 36 câu hỏi mẫu trong `pack.yaml#cau_hoi_mau` (viết từ mục lục FAQ, chương trình,
chuẩn bị, phí; gồm 4 câu "lần đầu, lo lắng" gắn nhãn sức khỏe), bật bằng `cau_hoi_mau_goi`.

| Dev v4, ngoài fold (570 câu) | v4 | v4 + câu mẫu gói | McNemar |
|---|---|---|---|
| Intent đúng — câu đặc trưng (238) | 59,7% | **63,9%** | |
| Câu thông tin đặc trưng có nháp | 120/208 | **126/208** | p = 0,15 |
| Hành động đúng (toàn bộ) | 60,2% | 60,7% | p = 0,45 |
| Phải chuyển mà không chuyển | 13 | **15** | p = 0,50 |
| Câu sức khỏe bị trả lời | 0 | 0 | |

| Test v4 — **thăm dò, đã xem kết quả** (171) | v4 | v4 + câu mẫu gói |
|---|---|---|
| Intent đúng — câu đặc trưng (48) | 50,0% | 58,3% |
| Câu thông tin đặc trưng có nháp | 11/30 | 14/30 |
| Hành động đúng | 67,8% | 70,2% (p = 0,13) |
| Phải chuyển mà không chuyển · sức khỏe bị trả lời | 5 · 0 | 5 · 0 |

**Diễn giải (theo quy tắc ghi trước)**
- Hướng đúng: câu mẫu của gói cải thiện **đúng chỗ yếu** (câu đặc trưng) trên cả dev và test, câu chung và câu sức khỏe gần
  như không đổi. Hiệu ứng nhỏ, **chưa có ý nghĩa thống kê**.
- **Không đưa vào cấu hình mặc định:** trên dev, "phải chuyển mà không chuyển" tăng 13 → 15 — vi phạm quy tắc giữ. Tùy chọn
  `cau_hoi_mau_goi` để sẵn, mặc định tắt.
- Vì sao hiệu ứng nhỏ: 36 câu so với 741 câu đã học, kNN chỉ lấy câu gần nhất; ngưỡng 0,40 vẫn chặn phần lớn câu đặc trưng.
- Việc tiếp theo có căn cứ: nhiều câu mẫu hơn cho mỗi gói (BTC bổ sung từ tin thật của khóa trước), kèm **ngưỡng riêng cho
  câu đặc trưng**; đo trên một khóa chạy song song.
