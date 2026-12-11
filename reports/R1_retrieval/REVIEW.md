# R1 — Truy xuất: điểm nghẽn của nháp

Ngày 10/12/2026. Kế hoạch: [EXPERIMENT_PLAN §R1](../../docs/EXPERIMENT_PLAN.md#r1--truy-xuất-điểm-nghẽn-của-nháp-ghi-ngày-10122026-trước-khi-chạy).
Script `scripts/eval_retrieval.py`. Số liệu: [dev_tfidf.json](dev_tfidf.json), [test_tfidf.json](test_tfidf.json).
Nguồn vàng test v3 gán trước khi chạy: 108 tin nhãn "trả lời", **82 tin có câu trả lời trong tài liệu**, 26 tin không có.

## Chọn trên dev (32 câu có nguồn chuẩn trong gói), intent đúng

| Phạm vi | Recall@1 | Recall@3 |
|---|---|---|
| **Theo intent (hiện tại)** | **0,63** | **0,81** |
| Toàn bộ (như E5) | 0,47 | 0,66 |
| Lai (intent ∪ FAQ ∪ chính sách) | 0,44 | 0,66 |

→ Theo quy tắc ghi trước: **giữ "theo intent"**, không chạy thêm cấu hình trên test. Lưu ý: nguồn chuẩn của dev chỉ nằm trong
gói (dev viết trước khi có FAQ), nên dev thiên về phạm vi "theo intent".

## Trên test v3 (82 tin có nguồn vàng)

| Phạm vi | Intent đúng R@1 / R@3 | Intent hệ thống đoán R@1 / R@3 |
|---|---|---|
| **Theo intent** | **0,48 / 0,62** | 0,26 / **0,32** |
| Toàn bộ | 0,28 / 0,48 | 0,16 / 0,29 |
| Lai | 0,29 / 0,50 | 0,15 / 0,26 |

Recall@3 với intent đúng, tách theo nơi chứa câu trả lời:

| Câu trả lời nằm ở | Theo intent | Lai | Toàn bộ |
|---|---|---|---|
| Gói (53) | **36** | 23 | 22 |
| FAQ (12) | 3 | **6** | **6** |
| Chính sách (5) | 3 | 4 | 4 |
| Gói + chính sách (10) | 8 | 7 | 7 |

## Kết luận

1. **Nút thắt là phân loại intent, không phải truy xuất.** Với intent đúng, truy xuất tìm được đoạn đúng trong top-3 ở 62% số
   câu; khi intent do hệ thống đoán, chỉ còn 32% — mất một nửa. Khớp với chấm tay E5 (≈ 28% nháp đúng trọng tâm).
2. **Mở rộng phạm vi không giúp tổng thể:** giúp câu có đáp án trong FAQ (3 → 6/12) nhưng làm nhiễu câu có đáp án trong gói
   (36 → 23/53) vì TF-IDF trên tập lớn hơn dễ khớp nhầm từ chung ("muối", "học").
3. **Embedding cho truy xuất** (`multilingual-e5-small`, Colab; [dev_embedding.json](dev_embedding.json), [test_embedding.json](test_embedding.json)):

   | Phạm vi | Dev, intent đúng R@3 | Test, intent đúng R@1 / R@3 | Test, intent đoán R@1 / R@3 |
   |---|---|---|---|
   | Theo intent | **0,84** (TF-IDF 0,81) | 0,37 / 0,62 (TF-IDF 0,48 / 0,62) | 0,21 / 0,29 (TF-IDF 0,26 / 0,32) |
   | Toàn bộ | 0,75 | 0,37 / 0,60 (TF-IDF 0,28 / 0,48) | **0,24 / 0,40** (TF-IDF 0,16 / 0,29) |
   | Lai | 0,78 | 0,41 / 0,61 | 0,21 / 0,32 |

   - Theo quy tắc ghi trước, dev chọn **embedding theo intent** (0,84 so với 0,81 — chênh 1 câu). **Lệch kế hoạch:** chưa đưa vào
     sản phẩm và chưa chạy `T3_v4`, vì embedding cần dò lại ngưỡng đoạn cho thang cosine (không có trong kế hoạch) và cần
     GPU/ONNX khi chạy. Trên test, embedding theo intent không hơn TF-IDF (R@3 bằng nhau, R@1 thấp hơn).
   - Phát hiện đáng chú ý (sau khi chạy, không dùng để chọn): **embedding tìm trên toàn bộ ít phụ thuộc phân loại** — với intent
     do hệ thống đoán, R@3 0,40 so với 0,32 của cấu hình hiện tại. Hướng thử tiếp: truy xuất không qua intent cho nháp, đo trên
     bộ test mới.
4. **Hướng đúng:** cải thiện phân loại bằng dữ liệu thật; định tuyến riêng câu FAQ (thêm intent hoặc nhãn "hỏi thực hành").
