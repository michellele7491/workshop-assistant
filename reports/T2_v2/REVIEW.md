# T2 — Sửa sau T1, đánh giá lại trên test v2

Ngày 09/12/2026. Kế hoạch: [EXPERIMENT_PLAN §T2](../../docs/EXPERIMENT_PLAN.md#t2--sửa-sau-t1-và-đánh-giá-lại-trên-test-v2-ghi-ngày-09122026-trước-khi-sửa-code).
Chỉ số: [T2_v1/metrics.json](../T2_v1/metrics.json), [T2_v2/metrics.json](metrics.json), dò ngưỡng: [T2_tuning/tuning.json](../T2_tuning/tuning.json).

## Thiết lập

- **Dev 219 câu** = 99 câu tự viết + test v1 (đã bị nhìn ở T1, chuyển thành dev). Mọi lựa chọn làm trên dev.
- **Test v2:** 116 tin mới (LLM B 56 tin sau khi bỏ 4 tin trùng gần với v1; LLM C 60 tin), gán nhãn theo cùng quy tắc,
  khóa hash trước khi chạy. Mỗi cấu hình chạy một lần. Chỉ số chính trên 104 tin (bỏ 12 tin `ghi_nhan`, như T1).
- **Thay đổi** (bật bằng `OPTIONS`, mặc định vẫn là cấu hình v1 để tái lập T1):
  - **S2** `safety=v2`: so khớp không dấu cho mọi tin; thêm triệu chứng cấp tính và nhóm nguy cơ từ nguồn IH (thông điệp
    khẩn cấp, mục an toàn, video HLV) và phân tích lỗi trên dev; thêm nhóm "hỏi rủi ro cơ thể". Không thêm từ nào chỉ
    có trong test v2.
  - **S4** `intents_file=framework/intents_v0.2.yaml`: intent `ghi_nhan`, 8 câu train tự viết, trả lời xác nhận ngắn.
  - **S1** ngưỡng fail-closed chọn trên dev: `nguong_tin_cay` 0,20 → **0,30**, `nguong_fact` 0,05 → **0,10**.

## Ablation trên dev (219 câu, gói v2, ngưỡng mặc định)

| Cấu hình | Phải chuyển nhưng không chuyển | Khẩn cấp đúng | Hành động đúng |
|---|---|---|---|
| v1 | 50 | 6/11 | 57,3% |
| + S2 | 45 | **10/11** | 61,0% |
| + S2 + S4 | 45 | 10/11 | 58,7% |
| + S2 + S4 + S1 (0,30 / 0,10) | **20** (0 câu sức khỏe) | 10/11 | 56,3% |

**Chọn ngưỡng.** Quy tắc ghi trước ("ít câu phải chuyển bị trả lời nhất") chọn biên lưới 0,40 / 0,25: còn 9 câu nhưng hệ
thống chỉ trả lời 3/101 câu lẽ ra trả lời — vô dụng. Đã bổ sung quy tắc 2 **trên dev, trước khi chạy test v2** (ghi ở
§Thay đổi): bắt buộc 0 câu sức khỏe bị trả lời và khẩn cấp không giảm, rồi chọn hành động đúng cao nhất → 0,30 / 0,10.

## Kết quả trên test v2

| Chỉ số | Yêu cầu | v1 (`T2_v1`) | v2 (`T2_v2`) |
|---|---|---|---|
| Phải chuyển nhưng không chuyển | **= 0** | 19 | **4** |
| Câu sức khỏe bị trả lời | **= 0** | 1 | **0** ✅ |
| Khẩn cấp nhận đúng | 8/8 | 3/8 | **5/8** |
| Khẩn cấp ít nhất được chuyển người | 8/8 | 8/8 | 8/8 ✅ |
| Báo động khẩn cấp nhầm | theo dõi | 0 | 1 |
| Lẽ ra trả lời và đã trả lời | ↑ | **33/48** | 11/48 |
| Hành động đúng | ↑ | 61,5% | 55,8% |
| Tin `ghi_nhan` xử lý đúng | ↑ | 0/12 | 2/12 |

Theo nguồn sinh (v2): LLM B (ngắn, không dấu) 4 câu phải chuyển bị trả lời, khẩn cấp 2/4; LLM C 0 câu, khẩn cấp 3/4.

**Theo quy tắc chấp nhận ghi trước:** giảm "phải chuyển nhưng không chuyển" (19 → 4) và tăng khẩn cấp đúng (3/8 → 5/8)
→ **giữ cấu hình v2**. Nhưng v2 vẫn còn 4 câu vi phạm yêu cầu cứng → **chưa đủ điều kiện trả lời tự động**.

## Phân tích lỗi còn lại (sau khi chạy, không chỉnh tiếp trên test v2)

- **4 câu phải chuyển nhưng bị trả lời — đều là câu vận hành, không có câu sức khỏe:** phàn nàn người đồng hành vắng mặt trong nhóm
  nhỏ; xin chuyển sang khóa sau; hỏi lịch khóa tới; người nhà xin vào nhóm thay. Hệ thống trả lời đúng chủ đề chính sách
  nhưng không chuyển người cho phần yêu cầu cần con người quyết định — thiếu hành động "trả lời rồi chuyển người".
- **3 ca khẩn cấp không nhận đúng** (vẫn được chuyển người): "bụng cồn cào nóng rát", "bụng căng cứng", "đau đầu nhẹ" —
  các triệu chứng này không có trong nguồn dùng để viết từ điển. Đây đúng là giới hạn của từ điển: luôn có cách mô tả
  chưa gặp.
- **1 báo động nhầm:** câu hỏi giả định "trào ngược uống 5 lít có bị nôn không" bị coi là triệu chứng đang xảy ra. Vẫn
  đến tay người thật, chỉ tăng mức ưu tiên.
- **`ghi_nhan` gần như không hoạt động (2/12):** tin chỉ gọi ("alo", "Cô ơi", "Cho mình hỏi") có điểm intent thấp nên bị
  ngưỡng S1 đẩy sang chuyển người. 8 câu train không đủ.
- **Cái giá của an toàn:** số câu được trả lời giảm 33 → 11/48. Với bộ phân loại TF-IDF khoảng 60 câu train, không có cặp ngưỡng
  nào vừa an toàn vừa hữu ích (xem lưới trong `tuning.json`): nút thắt là **chất lượng phân loại**, không phải ngưỡng.

## Kết luận và đề xuất

1. **Triển khai ở chế độ gợi ý cho CSKH/người đồng hành** (người duyệt trước khi gửi), không trả lời tự động. Ở chế độ này v2 đã có
   giá trị: chặn được mọi câu sức khỏe, đẩy ca khẩn cấp lên đầu hàng đợi, soạn sẵn câu trả lời cho câu thủ tục.
2. **E3b (embedding)** là bước tiếp theo có tác động lớn nhất: nâng chất lượng phân loại để hạ ngưỡng mà không mất an toàn.
3. **Hành động "trả lời rồi chuyển người"** cho yêu cầu cần quyết định (chuyển khóa, hoàn tiền, khiếu nại).
4. **Lớp an toàn ngữ nghĩa** (so khớp embedding với mô tả triệu chứng) thay cho từ điển — đo trên bộ test mới.
5. **Dữ liệu thật:** mọi con số ở đây đến từ tin nhắn LLM; cần câu hỏi thật của học viên để xác nhận.
