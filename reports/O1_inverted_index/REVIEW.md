# O1 — Chỉ mục đảo ngược cho TF-IDF (tối ưu suy luận của chính cấu hình sản phẩm)

Ngày 10/12/2026. Script `scripts/bench_o1.py`, số liệu [metrics.json](metrics.json).

**Vấn đề:** v4 học thêm 609 câu có nhãn (741 câu so khớp). Cách tính cũ nhân câu hỏi với **mọi** câu đã học → latency tăng
từ ~3 ms (v3) lên p50 12–18 ms, p95 27–31 ms.
**Cách làm:** dựng chỉ mục đảo ngược đặc trưng → (câu, trọng số) khi khởi động; khi hỏi chỉ cộng điểm cho câu có chung đặc
trưng với câu hỏi. Cùng phép tính, khác thứ tự duyệt.

| | Duyệt mọi câu | Chỉ mục đảo ngược |
|---|---|---|
| Latency p50 (825 câu: dev v4 + test v4) | 17,9 ms | **3,3 ms** |
| Latency p95 | 31,3 ms | **5,9 ms** |
| Quyết định khác nhau | — | **0** (khớp cả lần chạy T4_v4 đã lưu) |

Nhanh 5,4× với kết quả giống hệt → dùng mặc định. Cách cũ giữ ở `TfidfIndex.query_brute` để kiểm lại.
So với tối ưu E4 (ONNX cho embedding, 47,5 → 17,0 ms): O1 tối ưu đúng thành phần sản phẩm đang chạy.
