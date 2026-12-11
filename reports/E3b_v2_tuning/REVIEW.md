# E3b-v2 — Phân loại bằng embedding trên cấu hình v2

Ngày 09/12/2026, Colab CPU. Kế hoạch: [EXPERIMENT_PLAN §E3b-v2](../../docs/EXPERIMENT_PLAN.md#e3b-v2--phân-loại-bằng-embedding-trên-cấu-hình-v2-ghi-ngày-09122026-trước-khi-chạy-colab).
Dò ngưỡng: [tuning.json](tuning.json) · quyết định: [decision.json](decision.json).
Mô hình `intfloat/multilingual-e5-small` rev `614241f6`, sentence-transformers 5.7.0.

## Kết quả trên dev 219 câu (cùng quy tắc chọn ngưỡng của T2)

| Cấu hình | Ngưỡng intent / đoạn | Phải chuyển nhưng không chuyển | Sức khỏe bị trả lời | Khẩn cấp | Lẽ ra trả lời và đã trả lời | Hành động đúng |
|---|---|---|---|---|---|---|
| v2 (TF-IDF) | 0,30 / 0,10 | 20 | 0 | 10/11 | **32** | **56,3%** |
| E3b (embedding) | 0,89 / 0,05 | **17** | 0 | 10/11 | 26 | 54,5% |
| E3b, ngưỡng thấp nhất lưới | 0,78 / 0,05 | 40 | 4 | 10/11 | 59 | 59,2% |

**Quyết định theo quy tắc ghi trước: không chấp nhận.** Điều kiện "trả lời được nhiều câu hơn" không đạt (26 < 32); ba điều
kiện an toàn đạt. **Không chạy test v2** cho cấu hình này (notebook tự chặn). Cấu hình v2 giữ nguyên.

## Vì sao embedding không giúp

- Với 59 câu train (vài câu mỗi intent), kNN embedding không tách intent tốt hơn TF-IDF: điểm top-1 dồn trong khoảng hẹp
  0,80–0,92 cho cả câu đúng lẫn sai, nên muốn chặn hết câu sức khỏe bị trả lời phải đặt ngưỡng 0,89 — mất nhiều câu thủ
  tục. Ở ngưỡng thấp, embedding trả lời được 59 câu nhưng 4 câu sức khỏe lọt qua.
- Nút thắt là **lượng và độ đa dạng của câu train**, không phải biểu diễn. Hướng tiếp: thêm câu train cho từng intent
  (viết theo mô tả intent, không theo dev/test), hoặc học bộ phân loại có giám sát trên embedding khi có câu hỏi thật.
