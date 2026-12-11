# E5-oracle — LLM nhận đúng đoạn: tách khâu viết khỏi khâu tìm

Ngày 10/12/2026, Colab T4. Kế hoạch: [EXPERIMENT_PLAN §E5-oracle](../../docs/EXPERIMENT_PLAN.md#e5-oracle--tách-khâu-viết-khỏi-khâu-tìm-ghi-ngày-10122026-trước-khi-chạy-colab).
Cùng mô hình, prompt, tham số như E5-v3 (`Qwen2.5-3B-Instruct`). LLM nhận tối đa 3 **đoạn vàng** (chắc chắn chứa câu trả lời).
Script `scripts/run_e5_oracle.py`. Số liệu: [metrics.json](metrics.json).

| Chỉ số | Dev (32) | Test v3 (82) | E5-v3 (đoạn tự tìm), test |
|---|---|---|---|
| Từ chối dù có đúng đoạn | 6 (19%) | **43 (52%)** | 68/80 |
| Bịa số (giờ/giá/số) | 0 | 0 | 1/12 |
| Có trích dẫn hợp lệ | 26/26 | 39/39 | 11/12 |
| Latency p50 (T4) | 1,26 s | 0,78 s | 0,47 s |

**Chấm tay 20 nháp ngẫu nhiên** (người thiết kế, không mù): **15/20 đúng và bám đoạn**; **5/20 có nội dung không có trong
đoạn** — suy diễn ("không gửi muối sang", "ngày 1 chỉ nghe giảng, không thực hành"), đọc sai ("sau thanh lọc ăn uống bình
thường như trước"), khẳng định quá mức ("không thể thay bằng muối biển"), thêm kiến thức ngoài ("detox nước ép chỉ tập trung
tiêu hóa").

## Diễn giải (theo tiêu chí ghi trước)

- Từ chối > 10% và có nháp bịa nội dung → **LLM 3B chưa đủ tin cậy kể cả khi có đúng tài liệu.** Truy xuất tốt hơn sẽ giúp
  (từ chối giảm từ 85% xuống 52% trên test) nhưng không tự làm LLM an toàn để viết nháp.
- **Bộ dò "bịa số" không đủ:** 0 lỗi số nhưng 1/4 nháp vẫn bịa về nội dung. Đánh giá LLM cho nội dung nhạy cảm cần chấm
  ngữ nghĩa (người hoặc mô hình kiểm tra), không chỉ quy tắc bề mặt.
- Với cùng đoạn vàng, **trả nguyên văn** đúng 100% về nội dung (theo cách xây dựng) — xác nhận lựa chọn thiết kế: dùng tiền
  để cải thiện phân loại và truy xuất, không để LLM viết lại.
- Không thay đổi sản phẩm (đúng như kế hoạch).
