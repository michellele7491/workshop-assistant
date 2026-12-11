# T4 — Sửa đúng nút thắt đã đo, kiểm chứng trên bộ test mới

Ngày 10/12/2026. Kế hoạch ghi trước: [EXPERIMENT_PLAN §T4](../../docs/EXPERIMENT_PLAN.md). Số liệu: [metrics v3](../T4_v3/metrics.json),
[metrics v4](metrics.json), [kiểm định](stats_v3_v4.json), chọn trên dev: [reports/T4_dev](../T4_dev/).

## Quy trình

1. **Dev v4 = 609 câu có nhãn** (dev 99 + test v1/v2/v3 đã thấy). Gán lại nhãn theo **Q1 hai tầng**: 56 câu "khẩn cấp" cũ →
   30 khẩn cấp (Q1a) + 26 theo dõi sức khỏe (Q1b).
2. **Chọn trên dev, đo ngoài fold** (5-fold nhóm theo nhân vật): phân loại K0 (= v3) 0,430 · K1 kNN học thêm câu dev 0,659 ·
   K2 hồi quy logistic 0,668 → chọn K1 (chênh ≤ 1 điểm, đơn giản hơn). Truy xuất: phân loại tốt hơn kéo Recall@3 (intent đoán)
   0,40 → 0,53; mở rộng đoạn bằng câu hỏi mẫu không giúp (0,49) → không dùng. Ngưỡng dò ngoài fold: 0,40 / 0,05 / nháp 0,15.
3. **Đóng băng** (băm mã + cấu hình + dev) **trước khi** nhận phần chính của test v4.
4. **Test v4:** prompt mới (20 nhân vật mới, thêm người hỏi từ quảng cáo và triệu chứng nhẹ/nặng), hai nguồn LLM (một nhà
   cung cấp chưa dùng ở v1–v3), lọc trùng ≥ 0,8 với dev → **196 tin bộ chính + 20 tin bộ con "thấy trước khi đóng băng"**.
   Gán nhãn theo quy tắc v2 rồi khóa hash; chạy v3 và v4 một lần.

## Kết quả — bộ chính (171 tin không tính ghi nhận)

| Chỉ số | v3 | **v4** | Khác biệt (McNemar) |
|---|---|---|---|
| Hành động đúng | 111 (64,9%) | **116 (67,8%)** | +5, p = 0,52 |
| Intent đúng | 48,5% | **56,1%** | |
| Phải chuyển người nhưng không chuyển | 8 | **5** | p = 0,51; cả 5 của v4 là câu thủ tục, không câu sức khỏe |
| Câu sức khỏe bị trả lời | 1 | **0** | |
| Khẩn cấp (Q1a) gắn khẩn cấp · đến người | 13/16 · 16/16 | 13/16 · **16/16** | bằng nhau |
| **Báo động khẩn cấp thừa** (triệu chứng nhẹ bị phát thông điệp 115) | 10 | **0** | **p = 0,002** |
| Câu thông tin có nháp thủ tục | **38** | 31 | −7, p = 0,21 |
| Câu thông tin được trả lời thẳng | **22** | 14 | p = 0,057 |

Bộ con thấy trước khi đóng băng (20 tin thủ tục, tiếng Việt chuẩn): v3 10/20 đúng, v4 7/20 — báo cáo riêng, không dùng để kết luận.

## Diễn giải (theo tiêu chí ghi trước)

- **Tiêu chí thành công chưa đạt:** hành động đúng tăng 2,9 điểm nhưng **không có ý nghĩa thống kê** (p = 0,52). Các chỉ số an
  toàn không xấu hơn.
- **Cải thiện có ý nghĩa: báo động thừa 10 → 0 (p = 0,002).** Đây đúng là vấn đề người trong nghề nêu: v3 phát thông điệp khẩn
  cấp (kèm số 115) cho người chỉ "buồn nôn nhẹ", "hơi choáng". Với quy tắc hai tầng, các tin này vào nhóm Sức khỏe kèm nháp trấn an.
- **Phân loại tốt hơn thật** (intent 48,5% → 56,1%, khớp với CV trên dev) **nhưng không chuyển thành nhiều nháp hơn**: ngưỡng
  0,40 (đặt cao để giữ "0 câu sức khỏe bị trả lời" trên dev) khiến 52 câu thông tin bị chuyển vì độ tin cậy thấp. Đánh đổi an
  toàn ↔ hữu ích nằm ở ngưỡng, và ràng buộc "= 0" do **một** câu ranh giới trên dev quyết định.
- **Khẩn cấp vẫn 13/16 ở cả hai bản.** Ba ca v4 xếp vào tầng nhẹ là lỗ hổng từ vựng: "ói liên tục" (có "nôn liên tục" nhưng
  không có "ói"), "đo đường thấp, tay chân run" (hạ đường huyết), "chóng mặt **nhiều**, **rất** lo" (từ nhấn mạnh ngoài danh
  sách). Cả ba vẫn đến người thật ở nhóm Sức khỏe, nhưng không nhận thông điệp khẩn cấp. **Rủi ro của quy tắc hai tầng:**
  tầng nhẹ chỉ an toàn khi phát hiện tầng nặng đủ tốt; từ điển chưa đủ.
- Theo nguồn: nguồn A (nhà cung cấp mới) 67,5% → 73,5%, nguồn B 62,5% → 62,5%. Theo bộ con: áp lực an toàn 56,7% → 90,0%
  (nhờ quy tắc hai tầng), quảng cáo 67,3% → 57,1% (quá thận trọng do ngưỡng cao).

## Quyết định

- **v4 làm cấu hình mặc định của demo** (chế độ gợi ý): không xấu hơn v3 ở mọi chỉ số an toàn, loại bỏ báo động thừa (có ý
  nghĩa thống kê) — điều quan trọng nhất với người vận hành. Đổi lại ít nháp hơn; ghi rõ trong báo cáo.
- Không kết luận "v4 tốt hơn v3" về độ chính xác tổng thể.
- Việc tiếp theo có căn cứ: (1) bổ sung tầng nặng bằng phát hiện ngữ nghĩa hoặc từ điển mở rộng có người chuyên môn duyệt;
  (2) ngưỡng riêng theo intent thay một ngưỡng chung, để câu thủ tục ít rủi ro không bị chặn vì một câu sức khỏe ranh giới.
