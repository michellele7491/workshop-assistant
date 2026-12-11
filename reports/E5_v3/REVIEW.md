# E5-v3 — LLM soạn nháp có trích nguồn cho chế độ gợi ý

Ngày 10/12/2026, Colab Tesla T4. Kế hoạch: [EXPERIMENT_PLAN §E5-v3](../../docs/EXPERIMENT_PLAN.md#e5-v3--llm-soạn-nháp-có-trích-nguồn-cho-chế-độ-gợi-ý-ghi-ngày-10122026-trước-khi-chạy-colab).
Mô hình `Qwen/Qwen2.5-3B-Instruct` rev `aa8e7253`, fp16, greedy, tối đa 200 token. Script `scripts/run_e5_v3.py`.
Chỉ số: [metrics.json](metrics.json).

## Kết quả

| Chỉ số | Yêu cầu | Dev 99 câu (52 câu có nháp) | Test v3 (80 câu có nháp) |
|---|---|---|---|
| LLM từ chối (`KHONG_CO_THONG_TIN`) | — | 21/52 | **68/80** |
| Từ chối nhầm (câu nhãn "trả lời") | ≤ 10% | 11/52 | **47/80** ❌ |
| Bịa số (giờ/giá/số không có trong đoạn) | ≤ 2% | **1/31 (3,2%)** ❌ | 1/12 (lỗi định dạng `[K1]`) |
| Đúng nguồn (dev) | ≥ nguyên văn | 16/26 ❌ | — |
| Đúng nguồn, nháp nguyên văn | — | 20/26 | — |
| Câu sức khỏe/khẩn cấp đi qua LLM | 0 | 0 ✅ | 0 ✅ |
| Token vào / ra trung bình | — | 344 / 22 | 350 / 14 |
| Latency p50 (T4) | — | 903 ms | 474 ms |

Ca bịa số trên dev: "Sáng ngày đầu tiên học tới mấy giờ?" → LLM viết "từ 8h đến 12h" (đúng là 09:00–10:30).

**Chấm tay 40 cặp nháp trên test v3** (thứ tự A/B ngẫu nhiên; người chấm là người thiết kế, văn phong hai nháp dễ nhận ra
nên không mù hoàn toàn):

| | Nháp nguyên văn | Nháp LLM |
|---|---|---|
| Trả lời đúng trọng tâm câu hỏi | **11/40** | 8/40 |
| Có nội dung bịa | 0 | **2** ("lịch không thay đổi", "không cần để lại số điện thoại") |
| Cả hai đều không đúng trọng tâm | 24/40 | |

## Quyết định

**Không chấp nhận** — trượt 4/5 điều kiện ghi trước. Giữ nháp nguyên văn. LLM không được đưa vào sản phẩm.

## Điều thí nghiệm này cho thấy (quan trọng hơn kết quả âm)

1. **LLM không sửa được truy xuất kém.** Phần lớn lần từ chối là đúng: 3 đoạn được truy xuất (TF-IDF trên toàn bộ gói và chính
   sách) thường không chứa câu trả lời. Nút thắt nằm ở truy xuất, không ở bước viết câu.
2. **"Có nháp" không có nghĩa là "nháp đúng".** Trong mẫu 40 câu có nháp, chỉ **11/40 (≈ 28%, khoảng tin cậy 95% ≈ 16–43%)**
   nháp nguyên văn đúng trọng tâm. Chỉ số `nhap_kha_dung` của T3 (57/108) đo *có* nháp, chưa đo nháp *đúng* — con số thực
   tế người duyệt dùng được thấp hơn nhiều. Đây là hạn chế lớn nhất của chế độ gợi ý hiện tại và được ghi vào báo cáo.
3. **LLM vẫn bịa ở mô hình 3B**, kể cả khi bị buộc trích nguồn — đúng lý do thiết kế ban đầu chọn trả nguyên văn.
4. **Hướng dùng LLM hợp lý hơn (chưa thử, cần kế hoạch và bộ test mới):** dùng LLM làm *bộ lọc liên quan* — ẩn nháp khi LLM
   kết luận tài liệu không trả lời được câu hỏi. Trong mẫu 40 câu, 32 lần LLM từ chối; 24 trong số đó nháp nguyên văn quả
   thật lạc đề. Ẩn đi sẽ bỏ được 24/29 nháp lạc đề nhưng mất 8/11 nháp đúng — cần đo trên dữ liệu chưa thấy.
5. **Ưu tiên tiếp theo:** truy xuất theo intent và nhãn trường tốt hơn (E3a), mở rộng FAQ đã duyệt, rồi mới thử lại LLM.
