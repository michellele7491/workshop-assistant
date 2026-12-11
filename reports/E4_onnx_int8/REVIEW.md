# E4 — ONNX và INT8 cho mô hình embedding (CPU)

Ngày 09/12/2026, Colab CPU x86_64, onnxruntime 1.32.0. Chỉ số: [metrics.json](metrics.json).
Xuất ONNX trực tiếp bằng `torch.onnx` + lượng tử hóa động INT8 bằng `onnxruntime` (bộ xuất của optimum không tương thích
với transformers trên Colab lúc chạy). Mã hóa ONNX dùng cùng tokenizer, mean pooling và chuẩn hóa L2 như bản PyTorch.

| Biến thể | Kích thước | Latency p50 / p95 (1 câu) | Cosine so với PyTorch | Quyết định trùng PyTorch (dev 219 câu) |
|---|---|---|---|---|
| PyTorch FP32 | — | 47,5 / 150,3 ms | 1,000 | 100% |
| **ONNX FP32** | 470 MB | **17,0 / 21,8 ms** | 1,000 | **100%** |
| ONNX INT8 | **118 MB** | 24,1 / 32,3 ms | 0,988 | **70,3%** |

**Quyết định** (quy tắc: p50 giảm và quyết định trùng ≥ 98%):
- **ONNX FP32: đạt** — nhanh hơn 2,8 lần ở p50, đuôi p95 giảm 7 lần, kết quả giống hệt.
- **ONNX INT8: không đạt** — nhỏ hơn 4 lần nhưng chậm hơn ONNX FP32 trên CPU này và đổi 30% quyết định.

**Vì sao INT8 đổi nhiều quyết định dù cosine 0,988:** điểm intent của embedding nằm trong khoảng hẹp và ngưỡng ở 0,89, nên
sai lệch nhỏ của lượng tử hóa đủ đẩy nhiều câu qua lại ngưỡng. Với hệ thống có ràng buộc an toàn, "gần giống" embedding
không đủ — phải đo trên **quyết định cuối**, đúng như cách đo ở đây.

**Ảnh hưởng tới cấu hình hiện tại:** không có — E3b không được chấp nhận nên v2 vẫn dùng TF-IDF (p50 ~1 ms). Nếu sau này
dùng embedding, chọn ONNX FP32.
