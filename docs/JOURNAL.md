# Nhật ký dự án

Ghi theo thứ tự thời gian: làm gì, vì sao, kết quả, quyết định. Số liệu lấy từ `reports/<run>/metrics.json`.

## 27/11/2026 — Chọn hướng

- Ba ứng viên capstone: trợ lý CSKH cửa hàng mô phỏng (tận dụng bài NLP), trợ lý workshop của Inti Healing (IH), hỗ trợ
  phân tích nhu cầu khách hàng. Đối chiếu đề bài: đề ưu tiên **vấn đề có thật ở nơi người thực hiện làm việc** và **người dùng thật**
  → chọn trợ lý workshop IH. Hướng phân tích nhu cầu khách hàng loại vì nhạy cảm và khó định nghĩa "đúng". Xem
  [DECISIONS](DECISIONS.md) D1.

## 29/11/2026 — Khung và dữ liệu

- Thiết kế **gói workshop**: phần dùng chung (intent, quy tắc, mô hình, API) làm một lần; mỗi khóa điền một file YAML.
- 12 intent dùng chung + 4 quy tắc ưu tiên (khẩn cấp → sức khỏe → độ tin cậy thấp → không có nguồn).
- Trích gói `thanh-loc-than-tam-2026-09` từ agenda WST8. **Không** lấy danh sách học viên, bản ghi phiên 1-1, link/mật
  khẩu Zoom. Còn 17 trường chờ IH.
- Bộ dev `question_bank_v0`: 99 câu tự viết, có đáp án chuẩn + nguồn. Một mâu thuẫn trong tài liệu nguồn (động tác Hoàn
  nguyên: có/không giữ 5 giây) được BTC xác nhận là **bỏ giữ 5 giây**.
- Baseline v0 (luật an toàn + TF-IDF kNN + trả lời nguyên văn): 65/99 hành động đúng, 5/5 khẩn cấp, 3 câu phải chuyển
  nhưng bị trả lời (không có câu sức khỏe), 23 câu quá thận trọng. [REVIEW](../reports/baseline_v0/REVIEW.md)

## 02/12/2026 — Cấu trúc nộp bài, kế hoạch thí nghiệm, E1/E2/E6

1. Sắp xếp repo theo đề bài; thêm Makefile, Dockerfile (chưa build thử), test tự động.
2. Đánh giá yêu cầu kỹ thuật: khoảng 54% → thiếu thí nghiệm có kiểm soát, cải tiến, tối ưu; mảng LLM/RAG yếu. Chốt bổ
   sung embedding (E3/E4) và LLM sinh câu trả lời (E5). [DECISIONS](DECISIONS.md) D6.
3. **Ghi kế hoạch E1–E6 trước khi chạy:** [EXPERIMENT_PLAN](EXPERIMENT_PLAN.md).
4. Tạo **gói demo giả lập** `demo-ngu-ngon` + tài liệu nội dung + chính sách giả lập + 48 câu công khai → người ngoài tái
   lập được kết quả mà không cần dữ liệu của tổ chức.
5. Refactor pipeline: mọi biến thí nghiệm thành tùy chọn; thêm truy xuất chính sách và tài liệu theo đoạn `##`; thêm
   Recall@k đo riêng truy xuất. **Kiểm tra hồi quy:** cấu hình mặc định cho intent, hành động, nguồn **giống hệt** baseline_v0
   trên cả 99 câu (chỉ khác câu chữ "CSKH" → "người phụ trách"). Baseline đo thêm: Recall@1 0,50, Recall@3 0,72.
6. Test mới phát hiện lỗi truy xuất "học phí bao nhiêu" → fact "học phí bao gồm". **Không sửa lén** để test qua; đổi test
   sang câu không mơ hồ, lỗi giữ lại cho thí nghiệm sau.

| Thí nghiệm | Kết quả chính | Quyết định |
|---|---|---|
| [E1 từ khóa](../reports/E1_keyword/REVIEW.md) | 24 câu phải chuyển bị trả lời, khẩn cấp 0/5, dù accuracy chỉ kém 4 câu | Xác nhận cần lớp an toàn; accuracy chung không đủ |
| [E2 bỏ fact trống](../reports/E2_skip_todo/REVIEW.md) | Quá thận trọng 23 → 21; chặn không đổi; +1 câu trả lời sai fact | Giữ (đúng quy tắc ghi trước) → **cấu hình v1**; thêm chỉ số chặn "sai nguồn" từ E3 |
| [E6 đổi gói](../reports/E6_pack_swap/REVIEW.md) | 0 dòng code đổi; 39/48; macro-F1 0,82; Recall@3 0,81 | Khung dùng lại được. **Phát hiện lỗi an toàn**: "bố em bị tim" bị trả lời |
| [Latency HTTP](../reports/latency_http/metrics.json) | p50 1,46 ms, p95 1,87 ms, khởi động 50 ms (gói demo) | Không phải nút thắt |

**Bài học:** quy tắc từ khóa an toàn viết sau khi xem dev không tổng quát (E6); bộ phân loại là nút thắt cho câu nội dung
(truy xuất tìm đúng đoạn nhưng câu không tới được bước truy xuất). → E3b ưu tiên.

## 03/12/2026 — Đánh giá hiện trạng

- **Mức đáp ứng (ước lượng theo checklist):** 13 yêu cầu kỹ thuật ~77% (29/11: ~54%); toàn bộ bài nộp ~65–70%. Sau khi
  chạy Colab E3–E5: kỹ thuật ~92–100%. Lên ~90% toàn bài cần dữ liệu IH + slide, video, GitHub.
- **Điểm mạnh:** kỷ luật đánh giá (kế hoạch ghi trước, kiểm hồi quy, không chỉnh theo kết quả); thiết kế an toàn trước mô
  hình; khung gói dùng lại (E6); có kết quả âm và lỗi thật; tái lập công khai bằng gói demo.
- **Rủi ro chính:** chưa có câu hỏi thật (số liệu lạc quan); lớp an toàn dựa từ khóa không tổng quát; bộ phân loại 50 câu là
  nút thắt; phụ thuộc IH; độ sâu ML nếu E3–E5 không kịp; hạn nộp chưa rõ.
- **Không gian phát triển:** (1) nộp bài: Colab E3–E5 → câu hỏi thật → slide/video → GitHub; (2) kỹ thuật: lớp an toàn
  ngữ nghĩa đánh giá trên bộ chưa thấy, hội thoại nhiều lượt + "trả lời một phần rồi chuyển", vòng học từ câu thật,
  calibration, so sánh fine-tune khi đủ dữ liệu; (3) sản phẩm IH: chế độ gợi ý cho CSKH trước, trình soạn gói không cần
  code, Zalo, phân tích câu hỏi theo khóa, trợ lý ôn tập cho người đồng hành; (4) ngoài IH: mọi đơn vị tổ chức khóa ngắn lặp lại.

## 09/12/2026 — Bộ test v1 và T1

- **Dữ liệu IH:** không có câu hỏi thật. Thay bằng 120 tin nhắn giả lập do hai LLM độc lập sinh từ mô tả workshop (không
  chứa quy tắc hệ thống); gán nhãn theo 9 quy tắc ghi trước; khóa hash. IH bổ sung đáp án FAQ (video HLV), thủ tục,
  chính sách chung, thông điệp an toàn → gói v2.
- **[T1](../reports/T1_v1_pack_v1/REVIEW.md):** hành động đúng 50%; khẩn cấp 1/6; 15 câu phải chuyển bị trả lời (gói v1),
  31 câu khi gói đã điền đủ (v2). → Hệ thống **chưa đạt yêu cầu an toàn**.
- **Bài học chính:** an toàn của bản v1 phần lớn đến từ dữ liệu còn trống; lớp từ khóa không tổng quát; bộ phân loại 50 câu
  là nút thắt. Ưu tiên: tầng quyết định fail-closed (S1) → lớp an toàn v2 (S2) → E3b. Đánh giá lại trên test v2.

## 09/12/2026 — T2: sửa sau T1, đánh giá trên test v2

- Test v1 chuyển thành dev (219 câu cùng dev cũ). Test v2: 116 tin mới từ hai LLM, khóa hash.
- Thay đổi: lớp an toàn v2 (S2), intent `ghi_nhan` (S4), ngưỡng fail-closed chọn trên dev (S1: 0,30 / 0,10). Quy tắc chọn
  ngưỡng ban đầu cho nghiệm suy biến (trả lời 3% câu) → bổ sung quy tắc 2 trên dev, ghi ở §Thay đổi, trước test v2.
- **[Kết quả test v2](../reports/T2_v2/REVIEW.md):** phải chuyển nhưng không chuyển 19 → 4 (không còn câu sức khỏe);
  khẩn cấp 3/8 → 5/8, 8/8 vẫn đến người thật; câu được trả lời 33 → 11/48. Giữ v2 theo quy tắc chấp nhận; **chưa đủ điều
  kiện trả lời tự động** → đề xuất chế độ gợi ý cho CSKH.
- Bài học: ngưỡng chỉ đổi an toàn lấy độ hữu ích; nút thắt là chất lượng phân loại → E3b; cần hành động "trả lời rồi
  chuyển người".

## 09/12/2026 — Demo chế độ gợi ý

- Web demo 3 màn hình: học viên (`/`), hàng đợi CSKH/người đồng hành (`/btc`), kỹ thuật (`/dev`). Mặc định cấu hình v2, chế độ
  gợi ý: mọi câu trả lời là nháp chờ người duyệt; riêng tin khẩn cấp nhận ngay thông điệp đã duyệt và lên đầu hàng đợi.
- Hàng đợi xếp theo mức ưu tiên; câu sức khỏe không có nháp; đếm nháp gửi nguyên văn / đã sửa làm chỉ số chất lượng
  nháp khi chạy thật. 26 test.

## 09/12/2026 — E3b-v2 và E4 (Colab CPU)

- **[E3b-v2](../reports/E3b_v2_tuning/REVIEW.md):** phân loại bằng `multilingual-e5-small` (rev `614241f6`), ngưỡng dò trên dev
  219 câu. Ở ngưỡng an toàn (0 câu sức khỏe bị trả lời) chỉ trả lời 26 câu so với 32 của TF-IDF → **không chấp nhận**, không
  chạy test v2. Nút thắt là lượng câu train (59 câu), không phải biểu diễn.
- **[E4](../reports/E4_onnx_int8/REVIEW.md):** ONNX FP32 nhanh hơn PyTorch 2,8 lần (p50 47,5 → 17,0 ms), quyết định giống hệt
  → đạt. INT8 nhỏ hơn 4 lần nhưng đổi 30% quyết định (điểm sát ngưỡng) → không đạt. Không ảnh hưởng cấu hình v2 (TF-IDF).
- Môi trường Colab: optimum không tương thích transformers mới → xuất ONNX trực tiếp bằng `torch.onnx` + `onnxruntime`.

## 10/12/2026 — T3: từ "an toàn" sang "dùng được"

- Test v2 chuyển thành dev (335 câu). Test v3: 274 tin mới từ hai LLM, ba bộ con (chung, áp lực an toàn sáng ngày 1, người
  hỏi từ quảng cáo), khóa hash; thêm quy tắc Q10 cho tin chỉ thể hiện quan tâm.
- Cấu hình v3 = v2 + intent v0.3 (+6 câu train mỗi intent) + nháp cho người duyệt + "trả lời rồi chuyển người" + nháp trấn
  an theo mẫu cho câu sức khỏe/khẩn cấp (yêu cầu của tổ chức). Hai điều chỉnh trên dev ghi ở §Thay đổi.
- **[Kết quả test v3](../reports/T3_v3/REVIEW.md):** phải chuyển nhưng không chuyển 10 → 3 (0 câu sức khỏe bị trả lời); 37/37
  khẩn cấp đến người; câu thông tin có nháp 20 → 57/108; người hỏi từ quảng cáo 9 → 29/51. Còn 5 câu sức khỏe bị xếp nhầm
  nhóm (kèm nháp thủ tục vô hại) → việc tiếp theo: phát hiện câu sức khỏe theo ngữ nghĩa.

## 10/12/2026 — E5-v3: LLM soạn nháp (Colab T4)

- **[E5-v3](../reports/E5_v3/REVIEW.md):** `Qwen2.5-3B-Instruct` viết lại nháp từ 3 đoạn truy xuất, bắt buộc trích nguồn.
  Từ chối nhầm 47/80, bịa số 3,2% trên dev, đúng nguồn 16 < 20, chấm tay 2 nháp bịa → **không chấp nhận**, giữ nháp nguyên văn.
- **Phát hiện quan trọng hơn:** chấm tay cho thấy chỉ 11/40 nháp nguyên văn đúng trọng tâm → chỉ số "có nháp" của T3
  phóng đại giá trị; nút thắt là truy xuất. Đã đính chính trong REVIEW T3. Giá trị hiện tại của hệ thống: phân nhóm, ưu
  tiên và an toàn; soạn nháp còn yếu.

## 10/12/2026 — Tăng độ sâu: thống kê, độ tin cậy nhãn, truy xuất, E5-oracle

- **[Thống kê](../reports/stats/REVIEW.md):** v1 → v2 giảm lỗi an toàn p = 0,00006; v2 → v3 hành động đúng p = 0,020, lỗi an toàn p = 0,039.
- **[Nhãn](../reports/labels/REVIEW.md):** kappa 0,62 (6 lớp), 0,72 (máy/người). Người trong nghề: quy tắc Q1 quá rộng → đề xuất
  hai tầng "khẩn cấp / theo dõi sức khỏe".
- **[R1](../reports/R1_retrieval/REVIEW.md):** nguồn vàng 82 tin test v3; R@3 0,62 với intent đúng, 0,32 với intent đoán → nút thắt
  là phân loại. Embedding không hơn khi intent đúng; tìm trên toàn bộ bằng embedding ít phụ thuộc phân loại (0,40).
- **[E5-oracle](../reports/E5_oracle/REVIEW.md):** có đúng đoạn, LLM vẫn từ chối 52% và bịa nội dung 5/20 → giữ trả nguyên văn.

## 10/12/2026 — T4: sửa đúng nút thắt, kiểm chứng trên test v4

- Dev v4 = 609 câu có nhãn; gán lại theo Q1 hai tầng (26 câu khẩn cấp cũ → theo dõi sức khỏe).
- CV nhóm 5 fold: intent 0,43 (v3) → 0,66 (kNN học thêm câu dev); logistic 0,67 → chọn kNN. Recall@3 (intent đoán) 0,40 → 0,53.
- Dò ngưỡng ngoài fold; một câu sức khỏe ranh giới buộc ngưỡng 0,40 (ghi ở §Thay đổi). Đóng băng 14:10.
- Test v4 (216 tin, hai nguồn, một nhà cung cấp mới; 20 tin thấy trước khi đóng băng tách riêng). [Kết quả](../reports/T4_v4/REVIEW.md):
  báo động thừa 10 → 0 (p = 0,002), intent 48,5 → 56,1%, an toàn không xấu hơn, hành động đúng +2,9 điểm (p = 0,52), nháp 38 → 31.
- Demo chuyển mặc định sang v4.

## 10/12/2026 — M: cơ chế của embedding và LLM

- Công cụ giải thích lỗi TF-IDF (`scripts/explain_errors.py`): lỗi chủ yếu do trùng mảnh ký tự và một câu đã học giống bề mặt.
- e5 với cùng 609 câu: 63,1% so với 65,9%; bỏ dấu làm e5 mất 33,7 điểm (TF-IDF 0); điểm bị nén 0,90–0,95 → ngưỡng kém.
- LLM: nới prompt làm 3B từ chối nhiều hơn; 7B trả lời được câu có sẵn đáp án nhưng vẫn bịa ~1/4 (có "10 gam muối").
  [Chi tiết](../reports/M_mechanism/REVIEW.md).

## 10/12/2026 — Bám đề bài: fairness, vận hành, sơ đồ, CI

- [Fairness](../reports/fairness/REVIEW.md): v4 không thiệt cho nhóm gõ không dấu / từ 50 tuổi; e5 sẽ gây chênh 48 điểm.
- [O1](../reports/O1_inverted_index/REVIEW.md): chỉ mục đảo ngược, p50 17,9 → 3,3 ms, 0 quyết định khác.
- Báo cáo mục 7: chi phí tháng, bảng giám sát có mốc, quy trình xử lý drift. Kiến trúc v4 vẽ lại bằng Mermaid.
- GitHub Actions chạy test + tái lập E6. README thêm bảng tái lập công khai / cần dữ liệu riêng.

## 10/12/2026 — Kết quả theo phạm vi câu hỏi

- [Scope](../reports/scope/REVIEW.md): câu chung 71% đúng, nháp 20/27; câu đặc trưng của workshop 42%, nháp 11/30; sức khỏe,
  an toàn 92,5%. Hướng tiếp: câu hỏi mẫu đặc trưng trong từng gói, ngưỡng riêng theo nhóm.

## 10/12/2026 — E7 câu hỏi mẫu trong gói; nháp trấn an theo tình huống

- [E7](../reports/E7_pack_examples/REVIEW.md): 36 câu mẫu đặc trưng trong gói → câu đặc trưng tốt hơn (dev 59,7 → 63,9% intent) nhưng
  lỗi an toàn 13 → 15 trên dev → chưa bật mặc định.
- Nháp trấn an chia ba mẫu do BTC duyệt: biểu hiện nhẹ / bệnh nền, thuốc, thai sản / lo lắng chung. Chỉ đổi lời nháp, không đổi hành động.

## 10/12/2026 — Vòng phản hồi từ người duyệt

- `/btc`: chọn loại câu đúng (học ngay), lưu câu trả lời chuẩn (dùng lại cho câu tương tự, trừ sức khỏe/khẩn cấp).
- `scripts/bao_cao_khoa.py` + `/bao-cao`: sau mỗi khóa báo số cặp mới, máy đoán đúng trên tin mới, đưa cặp mới vào phiên bản kế tiếp.

## 10/12/2026 — Nhiều workshop dùng chung hệ thống

- Kiểm tra chéo gói (`scripts/cross_workshop.py`): câu trả lời không lẫn giữa workshop, nhưng câu nội dung của khóa này
  gửi tới gói khóa khác vẫn có nháp sai ý; ngưỡng điểm không tách được → câu nội dung không tự gửi, có ghi chú cho người duyệt.
- Câu trả lời chuẩn gắn theo chương trình (`chuong_trinh_id`), đợt sau dùng lại được.

## 10/12/2026 — Lời chào và giọng trả lời

- "có ai không ạ" bị xếp nhầm vào nhóm Sức khỏe (nhánh độ tin cậy thấp + sức khỏe trong top 3) → thêm luật lời chào, chạy sau lớp an toàn.
- Câu trả lời có khung "Dạ, về …" quanh đoạn nguyên văn. Test v4: 0 khác biệt hành động.

## Việc tiếp theo

- Chạy `notebooks/E3_E4_embedding_onnx_colab.ipynb`, `notebooks/E5_llm_rag_colab.ipynb` trên Colab; ghi kết quả vào đây.
- Từ IH: số liệu hiện trạng, câu hỏi thật (bộ test), duyệt gói và thông điệp an toàn.
- ~~Chạy test một lần với cấu hình cuối.~~ Đã chạy T1, T2 (09/12). Tiếp: thêm câu train cho từng intent (viết theo mô tả intent), hành động "trả lời rồi chuyển người"; quay video với demo chế độ gợi ý.
