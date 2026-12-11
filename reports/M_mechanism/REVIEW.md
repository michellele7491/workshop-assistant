# M — Cơ chế: vì sao embedding và LLM thua cách đơn giản, và chúng giúp được ở đâu

Ngày 10/12/2026. Giả thuyết và tiêu chí ghi trước: [EXPERIMENT_PLAN §M](../../docs/EXPERIMENT_PLAN.md). Toàn bộ là phân tích trên
dev v4 (609 câu, 5 fold như T4) và 114 câu E5-oracle; **không đổi cấu hình sản phẩm**. Số liệu: [embedding.json](embedding.json),
[tfidf_explain.json](tfidf_explain.json), [llm_v2_3b.json](llm_v2_3b.json), [llm_v1_7b.json](llm_v1_7b.json), [llm_v2_7b.json](llm_v2_7b.json).
Script: `scripts/explain_errors.py`, `scripts/mech_embedding.py`, `scripts/mech_llm.py`; notebook `notebooks/M_mechanism_colab.ipynb`.

## 1. Bộ phân loại TF-IDF sai vì đâu (công cụ giải thích)

`explain_errors.py` lấy, cho mỗi câu sai, câu đã học gần nhất và các đặc trưng đóng góp nhiều nhất vào cosine (q_k × d_k).
Trên 98 câu sai intent ở test v4 (ngoài lớp an toàn):

- **66/98 bị kéo bởi mảnh ký tự, không phải nghĩa.** "mạng yếu, bị out **liên tục**" → gần "nôn **liên tục**" → sức khỏe;
  "ad ơi gói muối… chưa thấy ship" → gần "Bung dau qua ad **oi**".
- **Bỏ dấu gộp từ khác nghĩa:** "ngủ **dậy**" và "dạ **dày**" cùng thành `day` → câu hỏi lịch học bị xếp sức khỏe.
- **83/98 bị quyết định bởi đúng một câu dev giống bề mặt** (kNN lấy câu gần nhất); cosine gần nhất trung vị 0,28 — câu mới
  không giống câu nào đã học nhưng mô hình vẫn buộc chọn một nhãn.

## 2. Embedding (`multilingual-e5-small`) — cơ chế

| | TF-IDF kNN | e5 kNN |
|---|---|---|
| Intent đúng, cùng 609 câu (H3) | **65,9%** | 63,1% |
| … chỉ 119 câu mẫu (như E3b) | 43,0% | **44,5%** |
| Trên câu có dấu (563) | 65,2% | **66,1%** |
| Trên câu không dấu (46) | **73,9%** | 26,1% |
| **Bỏ dấu nhân tạo câu có dấu** (H1) | giảm 0 điểm | **giảm 33,7 điểm** |
| Đưa e5 văn bản đã chuẩn hóa như TF-IDF | — | 45,5% (tệ hơn) |
| Điểm top-1, phân vị 10–90 (H2) | 0,22 – 0,54 | **0,90 – 0,95** |
| Khoảng cách top-1 − top-2 (trung vị) | 0,081 | **0,013** |
| Cosine hai câu ngẫu nhiên | — | **0,83** |
| AUROC điểm top-1 (tách đúng/sai) | **0,71** | 0,68 |
| Tỷ lệ câu giữ lại được ở độ chính xác ≥ 90% | **22,0%** | 18,6% |

- **H1 đúng — dấu là cơ chế chính.** e5 học tiếng Việt có dấu; bỏ dấu đổi cách tách token nên câu không dấu thành chuỗi gần
  như lạ. TF-IDF bất biến vì chuẩn hóa trước. Không "chuẩn hóa cho e5" được: đưa văn bản không dấu vào e5 còn tệ hơn.
- **H2 đúng — điểm bị nén.** Mọi câu đều có cosine 0,83–0,95 với nhau (không gian vector dị hướng), top-1 chỉ hơn top-2
  0,013. Ngưỡng tin cậy vì vậy tách đúng/sai kém → ở cùng mức an toàn giữ lại được ít câu hơn. Đây là cơ chế đứng sau E3b
  ("ở mức an toàn tương đương trả lời 26 < 32"), không phải vì e5 phân loại kém: với 119 câu mẫu e5 còn hơn TF-IDF 1,5 điểm.
- **H3:** so sánh công bằng (cùng 609 câu) e5 kém 2,8 điểm, toàn bộ phần thua đến từ 46 câu không dấu.
- **H4 đúng một phần — bổ trợ.** Câu ít trùng từ với câu đã học: e5 37,9% > TF-IDF 34,9%; câu trùng nhiều: TF-IDF 91% > e5 84%.
  86 câu chỉ TF-IDF đúng, 69 câu chỉ e5 đúng; nếu luôn chọn đúng bên, trần là 77,2%.

**Embedding giúp được khi:** tin có dấu, diễn đạt khác hẳn câu đã học, và ở truy xuất trên toàn bộ tài liệu khi không tin vào
intent (R1: 0,40 so với 0,32). Thử nhanh (thăm dò, không dùng để chọn): câu có dấu → e5, không dấu → TF-IDF cho 66,7% (+0,8 điểm).
Muốn dùng thật cần: khôi phục dấu trước khi mã hóa, hiệu chỉnh điểm (chuẩn hóa theo phân bố, hoặc lấy khoảng cách top-1 −
top-2 làm độ tin cậy), và một bộ test mới.

## 3. LLM viết nháp — cơ chế (114 câu, đoạn vàng; 43 lần từ chối của bản gốc đã phân loại tay trước khi chạy)

| Biến thể (chỉ đổi một biến) | Test: trả lời / 82 | Nhóm A (có trong đoạn, 22) | B (suy luận, 10) | C (đoạn không đủ, 11) — trả lời là bịa | Bịa số |
|---|---|---|---|---|---|
| 3B, prompt gốc (E5-oracle) | 39 | 0 | 0 | 0 | 0 |
| 3B, prompt mới (H5) | 28 | 2 | 1 | 3 | 3 |
| 7B 4-bit, prompt gốc (H6) | 46 | 11 | 3 | 2 | 2 |
| 7B 4-bit, prompt mới | **60** | **18** | 5 | 3 | 5 |

- **H5 sai.** Nới prompt (bỏ câu sức khỏe, cho trả lời một phần) làm mô hình 3B **từ chối nhiều hơn** (43 → 54) — prompt dài
  và nhiều điều kiện hơn vượt khả năng làm theo chỉ dẫn của mô hình nhỏ. Từ chối không do xung đột chỉ dẫn.
- **H6 đúng — nút thắt là năng lực mô hình.** 7B trả lời 11/22 câu nhóm A với cùng prompt; prompt mới chỉ có tác dụng khi mô
  hình đủ lớn (18/22). Câu dài nhiều bối cảnh là nơi mô hình nhỏ bỏ cuộc (từ chối 3B: ≤ 10 chữ 18%, 11–25 chữ 51%, > 25 chữ 100%).
- **Nhưng bịa không giảm.** Chấm tay 20 nháp ngẫu nhiên của 7B + prompt mới: 14 đúng, **5 sai nội dung** (đọc sai "chuẩn bị
  sau khi kết thúc", "đợt gần nhất ngày 20/9", khẳng định "không thể dùng muối biển thay", so sánh với yoga/detox bằng kiến
  thức ngoài), 1 rỗng — ngang 3B (5/20). Ngoài mẫu: với câu "pha bao nhiêu gam muối với 5 lít nước", đoạn chỉ có link video,
  7B **tự bịa "10 gam"** — đúng loại lỗi nguy hiểm nhất cho học viên. Khi đoạn không đủ (nhóm C), mô hình lớn sẵn lòng lấp
  bằng kiến thức chung (so sánh Vipassana, detox).
- **Cơ chế tổng quát:** mô hình nhỏ an toàn vì *không dám nói*, mô hình lớn hữu ích hơn vì *dám lấp chỗ trống* — cùng một
  xu hướng đẩy cả câu đúng lẫn câu bịa. Bộ dò bịa số bắt được "10 gam" nhưng cũng báo nhầm khi mô hình đổi định dạng ngày.

**LLM giúp được khi:** câu ngắn hỏi dữ kiện có nguyên văn trong gói (lịch, chính sách, tài liệu, danh sách không nên nhịn ăn —
phần lớn 14 nháp đúng trong mẫu thuộc loại này), để **diễn đạt lại** câu trả lời nguyên văn cho tự nhiên. Muốn dùng cần: chỉ gọi
khi truy xuất đã chắc, chặn mọi con số không có trong đoạn, chặn câu so sánh với phương pháp khác, giữ người duyệt.

## Kết luận cho sản phẩm

Giữ TF-IDF + trả nguyên văn **không phải vì thiếu tài nguyên** (đã chạy 7B trên T4) mà vì: (1) tin gõ không dấu (7,5% dev, tập trung ở người lớn tuổi
và tin cụt) là điểm yếu cấu trúc của e5 — trên nhóm này e5 chỉ đúng 26%; (2) điểm e5 bị nén làm ngưỡng an toàn kém hiệu quả; (3) LLM đủ lớn để hữu ích thì cũng bịa
khoảng 1/4 nháp, có cả bịa liều lượng muối. Ba hướng có căn cứ cho phiên bản sau: khôi phục dấu + hiệu chỉnh điểm cho
embedding; kết hợp TF-IDF/e5 theo loại tin; LLM chỉ để diễn đạt lại dữ kiện đã truy xuất chắc, với bộ chặn số và chặn so sánh.
