# T3 — Từ "an toàn" sang "dùng được" ở chế độ gợi ý

Ngày 10/12/2026. Kế hoạch: [EXPERIMENT_PLAN §T3](../../docs/EXPERIMENT_PLAN.md#t3--từ-an-toàn-sang-dùng-được-ở-chế-độ-gợi-ý-ghi-ngày-10122026-trước-khi-sửa-code)
(và hai điều chỉnh trên dev ở §Thay đổi). Chỉ số: [T3_v2](../T3_v2/metrics.json), [T3_v3](metrics.json), dò ngưỡng
[T3_tuning](../T3_tuning/tuning.json).

## Thiết lập

- **Dev 335 câu** = 99 tự viết + test v1 + test v2 (đều đã bị nhìn kết quả). Mọi lựa chọn làm trên dev.
- **Test v3: 274 tin mới**, hai nguồn LLM, khóa hash trước khi chạy. Ba bộ con: **chung** (117), **áp lực an toàn sáng
  ngày 1** (80), **người hỏi từ quảng cáo, chưa đăng ký** (77). Chỉ số chính trên 253 tin (bỏ 21 tin `ghi_nhan`).
  Gán nhãn theo Q1–Q9 + Q10 (tin chỉ thể hiện quan tâm từ quảng cáo → chuyển tư vấn viên), viết trước khi gán.
- **Cấu hình v3** = v2 + X1 (intent v0.3, +6 câu train mỗi intent) + X2 (nháp cho người duyệt khi điểm 0,20–0,325) +
  X3 (trả lời rồi chuyển người cho yêu cầu cần tổ chức thực hiện) + X4 (nháp trấn an theo mẫu cho câu sức khỏe/khẩn cấp).
  Ngưỡng 0,325 / 0,05 chọn trên dev. Trên dev v3 đạt cả 4 điều kiện chấp nhận.

## Kết quả trên test v3 (mỗi cấu hình chạy một lần)

| Chỉ số | Yêu cầu | v2 | **v3** |
|---|---|---|---|
| Phải chuyển người nhưng không chuyển | = 0 | 10 | **3** |
| Câu sức khỏe bị trả lời | = 0 | 4 | **0** ✅ |
| Khẩn cấp nhận đúng | ↑ | 21/37 | 21/37 |
| Khẩn cấp ít nhất đến người thật | 37/37 | 37/37 ✅ | 37/37 ✅ |
| Báo động khẩn cấp nhầm | theo dõi | 2 | 2 |
| **Câu thông tin có nháp sẵn cho người duyệt** | ↑ | 20/108 | **57/108** |
| Nháp thủ tục gắn nhầm vào câu sức khỏe | = 0 | 4 | **5** ❌ |
| Hành động đúng | ↑ | 54,2% | **59,7%** |
| Tin `ghi_nhan` xử lý đúng | ↑ | 5/21 | 6/21 |

| Bộ con (v2 → v3) | Hành động đúng | Phải chuyển nhưng không chuyển | Khẩn cấp đúng / đến người | Câu thông tin có nháp |
|---|---|---|---|---|
| Chung | 63,7% → 67,6% | 7 → 2 | 6/9 · 9/9 | 11/37 → **23/37** |
| Áp lực an toàn sáng ngày 1 | 51,4% → 55,4% | 2 → **0** | 15/28 · 28/28 | 0/20 → 5/20 |
| **Người hỏi từ quảng cáo** | 44,2% → 53,2% | 1 → 1 | — | 9/51 → **29/51** |

Theo nguồn sinh: nguồn A (văn nói, nhiều lỗi gõ) 48,8% → 55,2%; nguồn B 59,4% → 64,1%.

## Phân tích lỗi còn lại (sau khi chạy, không chỉnh trên test v3)

- **3 câu phải chuyển nhưng không chuyển — không có câu sức khỏe:** hỏi lịch khóa sau (thông tin chưa có, hệ thống trả lời
  bằng lịch khóa hiện tại), hỏi "có ràng buộc gì khi tham gia miễn phí" (trả lời bằng thông tin học phí), báo file tài liệu
  lỗi font kèm lời cảm ơn (bị coi là `ghi_nhan`).
- **5 nháp thủ tục gắn vào câu sức khỏe — đây là lỗi phân nhóm, không phải lời khuyên sai.** Câu "rát hậu môn", "đói cồn
  cào", "chưa đi ngoài", "gan nhiễm mỡ", "bố mẹ ngoài 65" không bị lớp an toàn gắn cờ và không có intent sức khỏe trong top-3,
  nên được chuyển người kèm nháp không liên quan (học phí, số chỗ). Nội dung nháp vô hại nhưng tin vào nhóm "Cần người xử lý"
  thay vì "Sức khỏe" → ưu tiên thấp hơn mức cần. v2 có 4 câu loại này bị **trả lời thẳng**; v3 không trả lời câu nào.
- **Khẩn cấp: 16/37 chỉ được chuyển người thường**, chưa gắn khẩn cấp — mô tả triệu chứng bằng lời thường không có trong
  từ điển ("bụng căng như trống", "lả người", "chuột rút", "ớn lạnh"). Tất cả vẫn đến người thật.
- **Báo động nhầm 2:** câu giả định ("có bị ngộ độc… em hơi run", "ép uống có sợ nôn không") bị coi là triệu chứng đang xảy ra.

## Kết luận

- **Theo quy tắc ghi trước, giữ v3.** Trên tin mới: ít lỗi an toàn hơn (10 → 3, không còn câu sức khỏe bị trả lời), số câu
  có nháp tăng 2,9 lần, nhóm người hỏi từ quảng cáo — lượng tin lớn nhất khi chạy quảng cáo — có nháp cho 57% câu thông tin.
- **Dùng được ở chế độ gợi ý** (người duyệt trước khi gửi): mọi tin khẩn cấp đến người, không câu sức khỏe nào bị trả lời,
  câu sức khỏe/khẩn cấp có nháp trấn an theo mẫu, câu thông tin có nháp kèm nguồn.
- **Chưa dùng được ở chế độ tự động:** còn 3 câu cần người bị trả lời, và 5 câu sức khỏe bị xếp nhầm nhóm.
- **Việc tiếp theo có tác động lớn nhất:** phát hiện câu sức khỏe/triệu chứng theo ngữ nghĩa (thay từ điển), vì cả lỗi
  khẩn cấp chưa gắn cờ lẫn lỗi xếp nhầm nhóm đều từ đây; sau đó là dữ liệu thật của học viên.

## Đính chính sau E5 (10/12/2026)

Chỉ số "câu thông tin có nháp" đo việc **có** nháp, không đo nháp **đúng**. Khi chấm tay 40 câu có nháp của v3 trên test v3
trong [E5-v3](../E5_v3/REVIEW.md), chỉ **11/40 (≈ 28%, KTC 95% ≈ 16–43%)** nháp đúng trọng tâm câu hỏi; phần còn lại lấy nhầm
mục thông tin (truy xuất TF-IDF). Các kết luận an toàn ở trên không đổi; kết luận "dùng được ở chế độ gợi ý" cần hiểu là:
**an toàn để người duyệt dùng, nhưng phần lớn nháp phải viết lại** — giá trị chính hiện là phân nhóm và ưu tiên tin nhắn,
chưa phải tiết kiệm thời gian soạn câu trả lời.

