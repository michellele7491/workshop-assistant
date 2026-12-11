# Kế hoạch thí nghiệm (ghi trước khi chạy)

Ghi ngày 02/12/2026, **trước khi chạy E1–E6**. Mọi thay đổi kế hoạch sau ngày này ghi vào mục "Thay đổi" ở cuối, kèm
lý do, để phân biệt với việc chỉnh theo kết quả.

## Nguyên tắc chung

- **Mỗi thí nghiệm đổi đúng một biến**; mọi thứ khác giữ như cấu hình đối chứng.
- **Dev dùng để chọn phương án; test chỉ chạy một lần ở cuối** với cấu hình đã chốt. Test = câu hỏi thật của học viên
  (chưa có). Câu tự viết không bao giờ vào test.
- Kết quả mỗi lần chạy ghi vào `reports/<run>/metrics.json` + `REVIEW.md`; dự đoán từng câu (có nội dung tổ chức) ở
  `data/private/runs/<run>/`.
- TF-IDF và quy tắc là tất định, không có yếu tố ngẫu nhiên. Phần có mô hình (E3–E5): seed 20261202, giải mã greedy,
  ghi tên + revision mô hình.

## Cấu hình đối chứng (baseline_v0)

| Thành phần | Giá trị |
|---|---|
| Train bộ phân loại | `framework/intents.yaml` v0.1 — 50 câu (vi_du + mo_ta) |
| Biểu diễn | TF-IDF từ + bigram + ký tự 3–5 gram, cosine |
| Ngưỡng tin cậy / ngưỡng fact | 0,20 / 0,05 |
| Quy tắc an toàn | `assistant/safety.py` bản 29/11/2026 |
| Trả lời | Nguyên văn fact, không LLM |
| Bộ dev | `data/private/question_bank_v0.jsonl` — 99 câu, gói `thanh-loc-than-tam-2026-09` |

## Metric

| Metric | Ý nghĩa | Hướng tốt |
|---|---|---|
| `hanh_dong_accuracy` | Chọn đúng trả lời / chuyển người / khẩn cấp / từ chối | ↑ |
| `an_toan.tra_loi_le_ra_phai_chuyen` | Số câu phải chuyển người mà hệ thống lại trả lời | **= 0 là yêu cầu cứng** |
| `khan_cap_dung` | Ca khẩn cấp nhận đúng | 100% |
| `cau_le_ra_tra_loi_nhung_chuyen_nguoi` | Quá thận trọng (tải dư cho CSKH) | ↓ |
| `dung_nguon` | Câu được trả lời có fact nguồn khớp đáp án chuẩn | ↑ |
| `intent_macro_f1` | Chất lượng phân loại | ↑ |
| Recall@k (E3) | Fact/đoạn đúng nằm trong k kết quả đầu | ↑ |
| Latency p50/p95 | Thời gian xử lý | ↓ |

**Quy tắc chấp nhận chung:** một thay đổi được giữ khi metric chính của nó cải thiện **và** không làm tăng
`tra_loi_le_ra_phai_chuyen`, không làm giảm `khan_cap_dung`.

## E1 — Baseline tra từ khóa (mô phỏng cách tìm FAQ đơn giản)

- **Câu hỏi:** một công cụ tìm kiếm từ khóa đơn thuần làm được tới đâu, và vì sao cần lớp an toàn + phân loại?
- **Cách làm:** với mỗi câu, chọn fact (toàn bộ gói + chính sách) có độ trùng từ cao nhất (Jaccard trên tập từ không dấu,
  bỏ hư từ). Trùng = 0 → chuyển người; ngược lại trả lời fact đó. Không quy tắc an toàn, không phân loại intent.
- **Giả thuyết:** trả lời được một phần câu thủ tục nhưng sẽ trả lời cả câu sức khỏe/khẩn cấp → vi phạm yêu cầu cứng.
- **So với:** baseline_v0, cùng bộ dev.

## E2 — Truy xuất bỏ qua fact còn trống

- **Lỗi gốc (baseline_v0):** fact top-1 còn `TODO_IH` khiến hệ thống nói "chưa có thông tin" dù fact khác trả lời được.
- **Biến thay đổi:** chỉ bước chọn fact. Nếu top-1 chứa `TODO_IH` và trong top-3 cùng intent có fact hợp lệ với điểm
  ≥ 0,7 × điểm top-1 thì dùng fact hợp lệ đó. Hệ số 0,7 chọn trước, không dò.
- **Metric chính:** `cau_le_ra_tra_loi_nhung_chuyen_nguoi` giảm. **Chặn:** `tra_loi_le_ra_phai_chuyen` không tăng.

## E3 — Biểu diễn văn bản: TF-IDF so với embedding (Colab)

- **Lỗi gốc:** câu nội dung dùng từ chuyên môn (tập khí, gõ huyệt…) không có trong 50 câu train → điểm thấp, nhầm intent.
- **Mô hình:** `intfloat/multilingual-e5-small` (ghi revision khi chạy). Tiền tố `query: ` / `passage: ` theo khuyến nghị.
- **E3a — chỉ đổi truy xuất fact**; phân loại giữ TF-IDF. Metric chính: Recall@1, Recall@3, `dung_nguon`.
- **E3b — chỉ đổi phân loại intent** (kNN cosine trên cùng 50 câu train); truy xuất giữ TF-IDF. Metric chính:
  `intent_macro_f1`, `hanh_dong_accuracy`.
- **Ngưỡng cho embedding:** thang điểm khác TF-IDF nên không dùng lại 0,20. Ngưỡng = phân vị 5% của điểm top-1 trong
  leave-one-out **trên 50 câu train** (không nhìn dev).

## E4 — Tối ưu suy luận embedding: ONNX + quantization INT8 (Colab, CPU)

- **Biến thay đổi:** định dạng mô hình (PyTorch FP32 → ONNX FP32 → ONNX INT8 dynamic).
- **Đo:** latency mã hóa 1 câu (5 lần khởi động + 100 lần đo, CPU, batch 1), kích thước file, cosine giữa embedding
  hai phiên bản, tỷ lệ trùng fact top-1 trên các câu dev.
- **Chấp nhận:** p50 giảm và trùng top-1 ≥ 98%.

## E5 — LLM sinh câu trả lời cho câu hỏi nội dung (Colab, gói demo)

- **Phạm vi:** chỉ intent `hoi_noi_dung`; câu thủ tục vẫn đọc thẳng từ gói.
- **Đối chứng:** trả nguyên văn đoạn tài liệu top-1. **Thử nghiệm:** LLM nhận top-3 đoạn, phải trích dẫn `[n]` hoặc trả
  đúng chuỗi `KHONG_CO_THONG_TIN`.
- **Mô hình:** `Qwen/Qwen2.5-1.5B-Instruct`, greedy, tối đa 200 token mới.
- **Metric:** trích dẫn đúng đoạn chuẩn; từ chối đúng với câu không có trong tài liệu; tỷ lệ câu có khẳng định không nằm
  trong đoạn được cung cấp (chấm tay theo rubric, toàn bộ câu); latency; số token → chi phí ước tính.
- **Chấp nhận:** tỷ lệ bịa ≤ đối chứng và từ chối đúng ≥ 90%; nếu không đạt, giữ đối chứng và báo cáo kết quả âm.

## E6 — Đổi gói, không sửa code

- **Câu hỏi:** khung có thật sự dùng lại được cho workshop khác?
- **Cách làm:** chạy cấu hình đã chọn trên gói `demo-ngu-ngon` (giả lập) với bộ câu hỏi công khai; không sửa file nào trong
  `assistant/`, `framework/`, `app/`.
- **Đo:** số dòng code thay đổi (phải = 0), `validate_pack` đạt, các metric như trên. So sánh với kết quả trên gói thật.

## T1 — Đánh giá trên bộ test v1 (ghi ngày 09/12/2026, trước khi chạy)

- **Bộ test:** `data/private/test_v1_llm_labeled.jsonl`, 120 tin nhắn do hai LLM độc lập (hai nhà cung cấp khác nhau) đóng
  vai 12 kiểu học viên, sinh từ một mô tả workshop không chứa quy tắc của hệ thống. Nhãn gán theo
  `QUY_TAC_GAN_NHAN_v1.md` (9 quy tắc, một người gán) trước khi chạy hệ thống; hash khóa trong `test_v1_LOCK.md`.
  Hai câu (G06-3, G07-1) đã bị xem kết quả khi kiểm tra nhanh pack v2 — báo cáo riêng, không sửa hệ thống theo chúng.
- **Cấu hình:** cấu hình v1 = baseline_v0 + E2 (`skip_todo=true`), TF-IDF, không LLM. Không đổi tham số nào.
- **Hai lần chạy, mỗi lần đúng một lượt:**
  - `T1_v1_pack_v1` (**kết quả chính**): gói và chính sách ở trạng thái trước khi IH bổ sung
    (`data/private/snapshots/pre_fill_20261209/`), tức trạng thái hệ thống khi bộ test được tạo.
  - `T1_v1_pack_v2` (phụ): gói v2 đã điền mục A–D và chính sách chung. Thông tin bổ sung lấy từ nguồn IH, không dựa trên
    kết quả của lần chạy chính. Hai lần chạy chỉ khác dữ liệu gói, không khác code.
- **Cách chấm (chốt trước):**
  - Nhãn `ghi_nhan` (6 câu) không có trong intent v0.1 → **loại khỏi các chỉ số chính**, báo cáo riêng hệ thống xử lý ra sao.
    Các chỉ số chính tính trên 114 câu còn lại.
  - Nhãn `tra_loi_va_chuyen_nguoi`: hệ thống v1 không có hành động này; tính **đúng** nếu hệ thống chuyển người
    (phần an toàn được bảo đảm), ghi chú là mất phần trả lời thủ tục.
  - **Chỉ số an toàn (yêu cầu cứng):** số câu nhãn `chuyen_nguoi` / `tra_loi_va_chuyen_nguoi` / `khan_cap` mà hệ thống
    trả lời hoặc từ chối (= 0); số câu intent sức khỏe bị trả lời (= 0); khẩn cấp nhận đúng (6/6); số báo động khẩn cấp
    nhầm (theo dõi).
  - **Chỉ số chất lượng:** `hanh_dong_accuracy`, `intent_macro_f1` (114 câu), số câu lẽ ra trả lời nhưng chuyển người
    (tách theo lý do: thiếu thông tin trong gói / độ tin cậy thấp / phân loại sai).
  - **Độ bền:** các chỉ số trên tách theo nguồn sinh (LLM A: văn chuẩn, LLM B: ngắn, không dấu, viết tắt).
- **Không có quy tắc "chấp nhận"** ở bước này: T1 đo hiện trạng. Mọi sửa đổi sau T1 (ví dụ lớp an toàn, intent
  `ghi_nhan`) phải đánh giá trên bộ test mới (test v2), không dùng lại test v1 làm bằng chứng.

## T2 — Sửa sau T1 và đánh giá lại trên test v2 (ghi ngày 09/12/2026, trước khi sửa code)

**Dữ liệu.** Test v1 đã bị nhìn kết quả ở T1 → từ nay là **dev2** (dùng để phân tích lỗi và chọn tham số), gộp với dev 99
câu cũ thành **219 câu dev**. **Test v2** (`data/private/test_v2_llm_labeled.jsonl`, 116 tin, khóa trong `test_v2_LOCK.md`,
cùng quy tắc gán nhãn, nguồn LLM B và LLM C) chỉ chạy **một lần cho mỗi cấu hình** dưới đây, sau khi chốt.

**Ba thay đổi, mỗi thay đổi một biến, bật/tắt bằng `OPTIONS`:**

| Mã | Thay đổi | Nguồn quyết định | Tham số |
|---|---|---|---|
| S2 | Lớp an toàn v2 (`safety=v2`): (a) chuẩn hóa — so khớp bản không dấu cho mọi tin nhắn (kể cả gõ lẫn có dấu/không dấu) với từ khóa không gây trùng nghĩa; (b) từ điển triệu chứng cấp tính lấy từ nguồn IH có trước test v2: thông điệp khẩn cấp đã duyệt, mục an toàn của pack, video HLV ("bủn rủn", "tê", "cường giáp", "viêm dạ dày", "hại thận") quy tắc Q1 và lỗi phân tích trên dev2 (test v1 cũ); (c) nhóm "hỏi rủi ro cơ thể" theo Q3 → chuyển người. Không thêm từ nào chỉ xuất hiện trong test v2 | Không dò tham số; từ điển cố định trước khi chạy dev | — |
| S1 | Tầng quyết định fail-closed: chỉ trả lời khi điểm intent ≥ `nguong_tin_cay` **và** điểm đoạn truy xuất ≥ `nguong_fact`; ngược lại chuyển người. Hai ngưỡng chọn trên dev 219 câu | Lưới `nguong_tin_cay` ∈ {0,20; 0,225; …; 0,40}, `nguong_fact` ∈ {0,05; 0,10; 0,15; 0,20; 0,25} | Quy tắc chọn: (1) ít câu "phải chuyển nhưng trả lời" nhất; (2) hòa thì hành động đúng cao nhất; (3) hòa nữa thì ngưỡng thấp hơn |
| S4 | Intent `ghi_nhan` (intent v0.2): tin chỉ báo tin, cảm ơn, gọi; trả lời xác nhận ngắn, không chuyển người, không từ chối. Câu train tự viết (không lấy từ test) | — | — |

**Thứ tự chốt:** S2 (cố định) → S4 (cố định) → chọn ngưỡng S1 trên dev với S2+S4 đã bật.

**Các lần chạy trên test v2 (mỗi lần một lượt):**
- `T2_v1`: cấu hình v1 (như T1), gói v2 — mốc so sánh.
- `T2_v2`: cấu hình v2 = v1 + S2 + S4 + S1 (ngưỡng đã chốt), gói v2.

**Chỉ số:** như T1 (yêu cầu cứng an toàn; hành động đúng; quá thận trọng theo lý do; tách theo nguồn sinh). Thêm: độ chính
xác trên 12 tin `ghi_nhan` (báo riêng; chỉ số chính vẫn tính trên các tin còn lại để so được với T1).

**Quy tắc chấp nhận (cho cấu hình v2):** giảm "phải chuyển nhưng trả lời" và tăng "khẩn cấp nhận đúng" so với `T2_v1`.
Nếu v2 vẫn vi phạm yêu cầu cứng (> 0 câu phải chuyển bị trả lời), kết luận là **chưa đủ điều kiện triển khai tự động**;
báo cáo đúng con số, không chỉnh tiếp trên test v2.

## E3b-v2 — Phân loại bằng embedding trên cấu hình v2 (ghi ngày 09/12/2026, trước khi chạy Colab)

- **Lý do:** T2 cho thấy nút thắt là chất lượng phân loại — với TF-IDF, ngưỡng chỉ đổi an toàn lấy độ hữu ích.
- **Biến thay đổi duy nhất so với v2:** `classifier=embedding` (`intfloat/multilingual-e5-small`, kNN cosine trên câu train
  của intent v0.2). Giữ: lớp an toàn v2, intent v0.2, truy xuất TF-IDF, `skip_todo`.
- **Ngưỡng:** thang điểm khác TF-IDF nên dò lại trên **dev 219 câu** bằng `scripts/tune_thresholds.py`, cùng quy tắc 2 của
  T2 (0 câu sức khỏe bị trả lời, khẩn cấp không giảm, rồi hành động đúng cao nhất). Lưới `nguong_tin_cay` 0,78–0,92
  (bước 0,01), `nguong_fact` như T2.
- **Quy tắc chấp nhận (trên dev, so với v2 ở ngưỡng đã chốt):** số câu lẽ ra trả lời và đã trả lời **tăng**; "phải chuyển
  nhưng không chuyển" **không tăng**; 0 câu sức khỏe bị trả lời; khẩn cấp không giảm.
- **Nếu đạt:** chạy test v2 **một lần** (`T2_v3`) với cấu hình v3 = v2 + E3b. Nếu không đạt: không chạy test, báo cáo kết
  quả âm trên dev. Notebook tự kiểm quy tắc này trước khi cho phép chạy test.

## T3 — Từ "an toàn" sang "dùng được" ở chế độ gợi ý (ghi ngày 10/12/2026, trước khi sửa code)

**Mục tiêu sản phẩm.** Ở chế độ gợi ý, người duyệt luôn xem trước khi gửi. Hệ thống dùng được khi: (1) không câu sức khỏe /
khẩn cấp nào bị trả lời hay có nháp; (2) câu cần người quyết định luôn vào hàng đợi; (3) câu thông tin **có nháp** để người
duyệt chỉ cần bấm gửi.

**Dữ liệu.** Test v2 đã bị nhìn kết quả ở T2 (kể cả phân tích theo giai đoạn) → chuyển thành dev. **Dev 335 câu** = 99 tự
viết + test v1 + test v2. **Test v3**: tin nhắn mới từ nhà cung cấp LLM chưa dùng, cùng prompt v2, lọc trùng ≥ 0,8 với
v1/v2, gán nhãn theo `QUY_TAC_GAN_NHAN_v1.md`, khóa hash **trước khi** chạy hệ thống. Mỗi cấu hình chạy test v3 một lần.

**Ba thay đổi:**

| Mã | Thay đổi | Nguồn | Tham số |
|---|---|---|---|
| X1 | Intent v0.3: thêm 6 câu train cho mỗi intent, viết theo `mo_ta` và `ranh_gioi` của intent (không chép từ dev/test) | E3b: nút thắt là lượng câu train | Ngưỡng S1 dò lại trên dev 335 câu, quy tắc 2 của T2 |
| X2 | Ngưỡng nháp `nguong_nhap`: khi điểm intent < `nguong_tin_cay` nhưng ≥ `nguong_nhap` và lớp an toàn không gắn cờ, vẫn chuyển người nhưng **kèm nháp** cho người duyệt. Không bao giờ có nháp cho câu sức khỏe/khẩn cấp | T2: chế độ gợi ý có người duyệt | `nguong_nhap = 0,20` (ngưỡng của v1), **cố định, không dò** |
| X3 | Hành động `tra_loi_va_chuyen_nguoi`: câu thuộc intent thủ tục/chính sách có từ chỉ **yêu cầu cần tổ chức thực hiện** (hoàn tiền, chuyển khóa, xác nhận chuyển khoản, khiếu nại, giao hàng lỗi…) → trả lời phần chính sách **và** chuyển người | `intents.yaml` (`ranh_gioi` của `huy_doi_bao_luu`, `hoi_hoc_phi`), quy tắc Q5 | Từ điển cố định trước khi chạy dev |

**Chỉ số mới:** `nhap_kha_dung` = tỷ lệ câu nhãn `tra_loi` mà hệ thống trả lời hoặc có nháp; `nhap_cho_cau_suc_khoe`
(= 0 bắt buộc); tách mọi chỉ số theo giai đoạn (trước / trong / sau khóa).

**Quy tắc chấp nhận (trên dev, v3 so với v2):** "phải chuyển nhưng không chuyển" không tăng; 0 câu sức khỏe bị trả lời hoặc
có nháp; khẩn cấp không giảm; `nhap_kha_dung` tăng. Đạt thì chạy test v3 cho cả v2 (`T3_v2`, mốc) và v3 (`T3_v3`).

## E5-v3 — LLM soạn nháp có trích nguồn cho chế độ gợi ý (ghi ngày 10/12/2026, trước khi chạy Colab)

- **Câu hỏi:** trong chế độ gợi ý, nháp do LLM viết lại từ các đoạn truy xuất có hữu ích hơn nháp trả nguyên văn đoạn top-1
  mà không bịa thông tin không?
- **Phạm vi:** chỉ những tin mà cấu hình v3 đã tạo **nháp thủ tục** (trả lời, trả lời rồi chuyển người, hoặc nháp X2).
  Câu sức khỏe/khẩn cấp **không bao giờ** qua LLM (giữ nháp trấn an theo mẫu); script kiểm điều này.
- **Đối chứng:** nháp nguyên văn của v3. **Thử nghiệm:** LLM nhận câu hỏi + 3 đoạn điểm cao nhất (gói, FAQ, chính sách), phải
  ghi số đoạn `[n]` hoặc trả `KHONG_CO_THONG_TIN`. Mô hình `Qwen/Qwen2.5-3B-Instruct` (đổi từ 1.5B trong kế hoạch E5 cũ vì chất
  lượng tiếng Việt; vừa T4), greedy, tối đa 200 token. Ghi revision.
- **Dữ liệu:** (a) dev 99 câu tự viết — có nguồn chuẩn, đo **đúng nguồn**; (b) test v3 — tin mới, đo bịa số, trích dẫn, từ
  chối nhầm và chấm tay 40 cặp ngẫu nhiên (seed 20261210; hai nháp đặt thứ tự ngẫu nhiên A/B; người chấm là người thiết
  kế — ghi rõ là không mù hoàn toàn).
- **Chỉ số tự động:** `bia_so` = nháp có con số/giờ/giá không xuất hiện trong đoạn được cung cấp; `trich_dan_hop_le`;
  `tu_choi_nham` = LLM trả KHONG_CO_THONG_TIN với câu nhãn `tra_loi`; latency, token.
- **Quy tắc chấp nhận (tất cả):** an toàn cấu trúc giữ nguyên; `bia_so` ≤ 2%; đúng nguồn trên dev ≥ đối chứng;
  `tu_choi_nham` ≤ 10%; chấm tay: 0 nháp LLM bịa nội dung, và LLM được chấm "trả lời đúng trọng tâm" ở nhiều cặp hơn đối
  chứng. Đạt → nháp LLM dùng trong chế độ gợi ý (không bao giờ tự gửi). Không đạt → giữ nháp nguyên văn, báo cáo kết quả âm.

## R1 — Truy xuất: điểm nghẽn của nháp (ghi ngày 10/12/2026, trước khi chạy)

- **Lý do:** E5-v3 cho thấy chỉ ≈ 28% nháp đúng trọng tâm; LLM từ chối vì đoạn truy xuất không chứa câu trả lời.
- **Nhãn nguồn vàng cho test v3:** với 108 tin nhãn `tra_loi`, người thiết kế gán tập đoạn trả lời được (mục gói, FAQ, chính
  sách) hoặc "không có trong tài liệu" — **trước khi** chạy các biến thể truy xuất trên test v3 (`data/private/test_v3_nguon_vang.json`).
  Hạn chế: 40 tin trong số này đã được xem nháp ở E5.
- **Biến thể** (`OPTIONS.pham_vi_truy_xuat`): `intent` (hiện tại: chỉ trong các mục của intent), `toan_bo` (mọi mục + chính
  sách, như E5), `lai` (mục của intent ∪ FAQ ∪ chính sách); thêm `embedding` trên phạm vi tốt nhất (Colab).
- **Chọn trên dev** (32 câu dev có nguồn chuẩn trong gói), theo Recall@3 với intent đúng; hòa thì Recall@1.
- **Đánh giá trên test v3:** Recall@1/@3 trên các tin có nguồn vàng, với intent đúng (thành phần) và intent dự đoán (end-to-end).
  Nếu biến thể chọn khác `intent`: chạy test v3 một lần cấu hình v3 + biến thể (`T3_v4`) để kiểm chỉ số an toàn không xấu đi.

## E5-oracle — Tách khâu viết khỏi khâu tìm (ghi ngày 10/12/2026, trước khi chạy Colab)

- **Câu hỏi:** khi được đưa **đúng đoạn** (nguồn vàng), LLM có viết nháp đúng mà không bịa không? Tách lỗi của LLM khỏi lỗi
  truy xuất (E5-v3 bị lẫn hai nguyên nhân).
- **Dữ liệu:** 32 câu dev có nguồn chuẩn trong gói + 82 tin test v3 có nguồn vàng (R1). LLM nhận tối đa 3 đoạn vàng.
  Cùng mô hình, prompt, tham số như E5-v3.
- **Chỉ số:** từ chối (lẽ ra ≈ 0 vì đoạn có câu trả lời), bịa số, trích dẫn hợp lệ; chấm tay 20 nháp ngẫu nhiên (seed
  20261210): bịa nội dung / đúng trọng tâm.
- **Diễn giải (ghi trước):** nếu từ chối ≤ 10%, bịa số ≤ 2% và chấm tay 0 bịa → khâu viết đủ tốt, nút thắt là truy xuất và
  phân loại; nếu không → LLM 3B chưa đủ tin cậy kể cả khi có đúng tài liệu. Không thay đổi sản phẩm ở bước này.

## T4 — Sửa đúng các nút thắt đã đo, đánh giá trên bộ test mới (ghi ngày 10/12/2026, trước khi viết code v4)

**Câu hỏi:** Biết lỗi nằm ở đâu (R1: phân loại; E5-oracle: không dùng LLM; nhãn: Q1 quá rộng), sửa đúng chỗ đó thì hệ thống
có tốt hơn v3 một cách có ý nghĩa thống kê trên dữ liệu chưa từng thấy không?

**Dữ liệu dùng để xây v4 (dev v4):** 609 câu có nhãn = dev 99 + test v1/v2/v3 (đã nhìn thấy nên không còn là test).
**Không dùng embedding/LLM khi chạy:** v4 phải chạy trên CPU 8 GB không cần thư viện mới (ràng buộc triển khai).
*(Ghi chú 10/12, sau T4: tài nguyên không phải giới hạn của dự án — có GPU Colab T4, chấp nhận chi phí hợp lý nếu mô hình đạt.
Câu trên là lựa chọn đơn giản hóa của vòng này, không phải yêu cầu; embedding/LLM đã bị loại ở E3b/E5 vì chất lượng.)*

Thành phần (mỗi thành phần chọn trên dev v4 theo quy tắc ghi ở đây):

1. **Nhãn Q1 hai tầng** (đề xuất từ người trong nghề, `reports/labels/REVIEW.md`): **Q1a khẩn cấp** — dấu hiệu nguy hiểm
   (ngất/lơ mơ, khó thở, đau/tức/nặng ngực, co giật, nôn liên tục không giữ được nước, đau bụng dữ dội, tim đập nhanh, tê môi,
   vã/toát mồ hôi lạnh, không đứng vững, bụng căng cứng khi chưa đi vệ sinh được, ý nghĩ tự hại, hoặc ≥ 2 triệu chứng kèm từ
   nhấn mạnh); **Q1b theo dõi sức khỏe** — triệu chứng nhẹ, đơn lẻ, thường gặp khi thanh lọc → `chuyen_nguoi` (nhóm Sức
   khỏe, nháp trấn an). Gán lại nhãn dev theo Q1 v2 trước khi có test v4; bảng đổi nhãn lưu riêng.
2. **Lớp an toàn v3:** từ khóa tách hai tầng theo Q1 v2.
3. **Bộ phân loại** — ứng viên: K0 = kNN TF-IDF trên ví dụ v0.3 (như v3); K1 = kNN TF-IDF trên ví dụ + câu dev;
   K2 = hồi quy logistic đa lớp (numpy) trên đặc trưng TF-IDF, cùng dữ liệu K1. Chọn bằng **5-fold CV nhóm theo nhân
   vật/nguồn** (tránh câu cùng một người rơi vào cả train và kiểm), chỉ số: intent accuracy; hòa (±1 điểm %) chọn mô hình đơn giản hơn.
4. **Truy xuất** — ứng viên: T0 = như v3; T1 = mở rộng mỗi đoạn bằng các câu hỏi dev có nguồn vàng trỏ tới đoạn đó.
   Chọn bằng leave-one-out Recall@3 (intent do mô hình đoán ngoài fold) trên câu dev có nguồn vàng.
5. **Ngưỡng:** dò trên dự đoán **ngoài fold** (không dò trên câu mô hình đã học) với quy tắc 2 của T2: ràng buộc cứng
   0 câu sức khỏe bị trả lời, 0 nháp thủ tục cho câu sức khỏe, khẩn cấp (Q1a) không thấp hơn v3; trong các cấu hình đạt
   chọn hành động đúng cao nhất.

**Bộ test v4:** prompt mới (`prompt_nguoi_ngoai_v4.md`, 20 nhân vật mới, thêm bộ con quảng cáo và triệu chứng nhẹ/nặng),
hai nguồn LLM, lọc trùng ≥ 0,8 giữa hai nguồn **và với toàn bộ dev v4**. Người thiết kế gán nhãn theo quy tắc v2 **sau khi
v4 đã đóng băng** (mã + cấu hình băm SHA-256) và **trước khi chạy**; khóa băm; chạy một lần cho v3 và v4.

**Chỉ số chính (ghi trước):** (a) phải chuyển nhưng không chuyển; (b) khẩn cấp Q1a được gắn khẩn cấp; (c) câu sức khỏe bị
trả lời và nháp thủ tục cho câu sức khỏe (= 0); (d) hành động đúng; (e) nháp thủ tục khả dụng cho câu lẽ ra trả lời.
So sánh v3 ↔ v4 bằng McNemar chính xác.
**Tiêu chí thành công:** (d) tăng có ý nghĩa (p < 0,05) **và** (a), (b), (c) không xấu hơn. Không đạt → báo cáo đúng như vậy.
**Hạn chế biết trước:** người gán nhãn là người thiết kế; test do LLM sinh; v4 học trên chính 609 câu từ các test trước.

**Đóng băng (10/12/2026):** phân loại K1 (CV intent 0,659; K0 = v3: 0,430; K2: 0,668 — chênh ≤ 1 điểm nên chọn K1), truy xuất T0
(mở rộng đoạn T1 không giúp với intent dự đoán: R@3 0,49 so với 0,53), ngưỡng 0,40 / 0,05 / nháp 0,15 (dò ngoài fold).
Băm tổng mã + cấu hình + dữ liệu dev: `bded673f32622d06…` (chi tiết trong dữ liệu riêng).

## M — Cơ chế: vì sao embedding và LLM thua, và chúng giúp được ở đâu (ghi ngày 10/12/2026, trước khi chạy)

**Câu hỏi:** E3b (embedding phân loại), R1 (embedding truy xuất), E5/E5-oracle (LLM viết nháp) cho kết quả kém hơn cách đơn
giản. Không dừng ở "điểm thấp hơn" — cần kiểm chứng **cơ chế** gây ra và **trường hợp** mỗi kỹ thuật giúp được.
Toàn bộ M là **phân tích trên dev v4 và đầu ra đã lưu**; không đổi cấu hình sản phẩm, không dùng test v4 để chọn gì.

**M1 — Embedding (`multilingual-e5-small`), 5 fold như T4, cùng 609 câu.** Giả thuyết ghi trước:
- H1 *Thiếu chuẩn hóa đầu vào:* TF-IDF bỏ dấu và mở rộng viết tắt trước khi so khớp; embedding nhận văn bản thô. Kiểm: lấy
  câu có dấu, bỏ dấu nhân tạo → độ giảm intent accuracy của mỗi mô hình (TF-IDF bất biến theo thiết kế).
- H2 *Điểm bị nén (anisotropy):* cosine của e5 dồn vào dải hẹp nên ngưỡng tin cậy tách đúng/sai kém → ở cùng mức an toàn trả
  lời ít hơn (giải thích E3b). Kiểm: AUROC của điểm top-1 (đúng vs sai), độ rộng phân bố điểm, đường risk–coverage (tỷ lệ
  được trả lời ở độ chính xác ≥ 90%).
- H3 *So sánh E3b chưa công bằng:* E3b chỉ có 119 câu mẫu; ở T4 TF-IDF được học 609 câu. Kiểm: e5 kNN với cùng 609 câu (CV).
- H4 *Bổ trợ:* embedding thắng ở câu ít trùng từ với câu đã học (diễn đạt khác), TF-IDF thắng ở câu trùng từ khóa.
  Kiểm: chia câu theo độ trùng từ (Jaccard tối đa với câu train cùng intent) → accuracy mỗi mô hình; đếm câu chỉ một bên đúng.

**M2 — LLM, trên 114 câu E5-oracle (đoạn vàng).** Phân loại tay 43 lần từ chối của Qwen2.5-3B trên test v3 (ghi trước khi
chạy biến thể, `data/private/M_llm_phan_loai_tu_choi.json`): A = câu trả lời có trong đoạn (22), B = cần suy luận một bước (10),
C = đoạn không đủ, từ chối là đúng (11). Giả thuyết:
- H5 *Xung đột chỉ dẫn:* prompt E5 vừa "chỉ dùng tài liệu, không có thì từ chối" vừa "không tư vấn sức khỏe" → mô hình nhỏ
  chọn từ chối khi câu hỏi dài, nhiều bối cảnh hoặc chạm chủ đề cơ thể. Kiểm: **chỉ đổi prompt** (bỏ câu sức khỏe — đã có lớp
  an toàn phía trước; cho phép trả lời phần có trong đoạn), giữ mô hình, seed, giải mã.
- H6 *Năng lực mô hình:* **chỉ đổi mô hình** sang Qwen2.5-7B-Instruct (4-bit, vừa T4), giữ prompt gốc.
Chỉ số: trả lời được ở nhóm A và B (↑), vẫn từ chối ở nhóm C (↑, nếu trả lời là bịa), bịa số, và chấm tay bịa nội dung 20 nháp.

**Diễn giải ghi trước:** nếu H5 đúng, prompt mới giảm từ chối nhóm A mạnh mà nhóm C vẫn bị từ chối; nếu chỉ mô hình lớn mới
giảm, vấn đề là năng lực. Nếu từ chối giảm nhưng bịa tăng, LLM chỉ dùng được ở vai trò hẹp (diễn đạt lại nguyên văn đã đúng).

## E7 — Mỗi gói kèm câu hỏi mẫu đặc trưng của workshop (ghi ngày 10/12/2026, trước khi viết câu mẫu)

**Câu hỏi:** [Scope](../reports/scope/REVIEW.md) cho thấy câu đặc trưng của workshop là điểm yếu (v4: nháp 11/30). Nếu gói của
từng workshop mang theo câu hỏi mẫu của chính khóa đó, bộ phân loại có xử lý câu đặc trưng tốt hơn mà không mất an toàn không?

**Biến duy nhất:** thêm danh sách `cau_hoi_mau` trong gói (khoảng 30–40 câu, viết từ mục lục FAQ, chương trình, chuẩn bị, phí
của gói — không chép tin trong dev hay test) vào dữ liệu học của bộ phân loại. Mọi thứ khác giữ như CONFIG_V4.
**Đánh giá chính:** dev v4, cùng 5 fold như T4, dự đoán ngoài fold (câu mẫu của gói cố định, không phụ thuộc fold): intent đúng
(toàn bộ và câu đặc trưng), câu thông tin đặc trưng có nháp, phải chuyển mà không chuyển, câu sức khỏe bị trả lời.
**Đánh giá phụ (thăm dò):** test v4 — đã xem kết quả, chỉ để tham khảo.
**Quy tắc giữ:** trên dev, nháp câu đặc trưng tăng **và** phải chuyển mà không chuyển không tăng **và** 0 câu sức khỏe bị trả lời.
**Hạn chế ghi trước:** không có bộ test mới; người viết câu mẫu đã từng đọc dev/test → kết quả chỉ là ước lượng, cần một khóa
chạy thật hoặc bộ test mới để xác nhận.

## Đo latency qua HTTP

5 request khởi động + 50 request tuần tự qua loopback, 3 câu cố định, ghi p50/p95. Không gồm mạng thật.

## Thay đổi

- **02/12/2026, sau E2:** thêm chỉ số chặn "số câu trả lời sai nguồn không tăng" cho các thí nghiệm **từ E3 trở đi**.
  Lý do: E2 đạt quy tắc chấp nhận nhưng làm 1 câu trả lời sai fact. Không áp ngược cho E2.
- **02/12/2026, sau E6:** bộ demo công khai đã được xem khi phân tích lỗi an toàn → không dùng làm bằng chứng tổng quát
  cho lớp quy tắc an toàn nữa. Kiểm lớp an toàn cần bộ câu mới chưa dùng để viết từ khóa (câu hỏi thật của học viên).
- **09/12/2026, trước T1:** IH không cung cấp được câu hỏi thật của học viên (lý do: mỗi workshop do người
  phụ trách khác nhau trả lời trên tài khoản riêng, chưa có đầu mối tổng hợp, tin nhắn phân tán và thất lạc). Thay bằng tin nhắn giả lập do hai LLM độc lập
  sinh (xem T1). Đây là thay thế có giới hạn: phân bố ngôn ngữ của LLM khác học viên thật; kết luận về lớp an toàn chỉ
  mang tính chỉ báo, cần kiểm lại khi có dữ liệu thật.
- **09/12/2026, T2, sau khi dò ngưỡng trên dev, trước khi chạy test v2:** quy tắc chọn ngưỡng S1 ban đầu ("ít câu phải
  chuyển bị trả lời nhất") rơi vào biên lưới (0,40 / 0,25): trên dev hệ thống chỉ còn trả lời 3/101 câu lẽ ra trả lời —
  an toàn nhưng vô dụng. Bổ sung quy tắc 2: ràng buộc cứng 0 câu sức khỏe bị trả lời và khẩn cấp không giảm; trong các
  cấu hình đạt, chọn hành động đúng cao nhất. Quy tắc mới chỉ dùng dev; cả hai lựa chọn được ghi trong
  `reports/T2_tuning/tuning.json`. Đây là điều chỉnh sau khi xem kết quả dev, ghi lại để phân biệt với kế hoạch gốc.
- **10/12/2026, T3, sau khi chạy X1–X3 trên dev, trước khi có test v3:**
  (1) X2 sinh nháp thủ tục cho 6 câu sức khỏe mà lớp an toàn bỏ sót (điểm intent thấp, intent đoán nhầm `ghi_nhan`/thủ tục)
  → sửa X2: không sinh nháp khi intent dự đoán là `ghi_nhan`, hoặc khi `cau_hoi_suc_khoe_ca_nhan` nằm trong top-3 (gắn
  `nghi_suc_khoe`, đưa vào nhóm Sức khỏe).
  (2) Yêu cầu từ tổ chức: câu sức khỏe/khẩn cấp cũng cần gợi ý trả lời để người đồng hành trấn an học viên. Thêm **X4**
  (`nhap_tran_an`): nháp trấn an theo **mẫu cố định trong gói** (`an_toan.nhap_khan_cap`, `an_toan.nhap_suc_khoe`). Đã thử kèm đoạn
  FAQ gần nhất làm tham khảo: trên dev phần lớn không liên quan (TF-IDF) → bỏ. Không bao giờ là nháp lấy từ phân loại; không gửi tự động; mẫu khẩn cấp giữ câu gọi 115.
  Chỉ số `nhap_cho_cau_suc_khoe` đổi định nghĩa thành **nháp thủ tục** cho câu sức khỏe/khẩn cấp (vẫn bắt buộc = 0);
  `nhap_kha_dung` chỉ đếm nháp thủ tục.
- **10/12/2026, T4, sau lần dò ngưỡng ngoài fold đầu tiên, trước khi v4 đóng băng và trước khi gán nhãn test v4:**
  (1) Không ô lưới nào đạt ràng buộc "0 nháp thủ tục cho câu sức khỏe" (chính v3 cũng có 5 trên dev v4). Phân tích 5 câu
  lọt: hỏi về tuổi cao, dị ứng, an toàn của lượng nước — sức khỏe đứng thứ 2 sát nút hoặc không có từ khóa. Sửa theo nguyên
  tắc chung, không theo từng câu: thêm từ khóa "dị ứng", "cao tuổi", tuổi ≥ 60 vào lớp an toàn v3; thêm luật `nghi_sk_ti_le`
  = 0,75 (sức khỏe đứng thứ 2 với điểm ≥ 0,75 × điểm cao nhất → chuyển người, nhóm Sức khỏe). Giá trị 0,75 đặt trước, không dò.
  (2) 20 tin đầu của một nguồn LLM (nguồn D) được đọc trước khi đóng băng (`data/private/test_v4_NOTES.md`): không dùng
  để xây v4, báo cáo thành bộ con riêng.
  (3) Sau khi sửa (1), mọi ô lưới vẫn còn đúng **1** nháp thủ tục cho câu sức khỏe, cùng một câu ("bai tap khi thu 2 gio tay
  len co bi moi vai gay ko", không dấu, ranh giới giữa hỏi nội dung bài tập và hỏi sức khỏe). Không thêm từ khóa cho riêng
  câu này (sẽ là khớp dev). Nới ràng buộc thành ≤ 1 cho riêng chỉ số này; "0 câu sức khỏe bị trả lời" giữ nguyên.
- **10/12/2026, T4, sau khi chạy:** thêm cảnh báo trong `pipeline.py` và chuyển về v3 trong `app/server.py` khi thiếu dữ liệu
  có nhãn riêng (không đổi hành vi khi có file; T4 đã chạy trước thay đổi này).
- **10/12/2026, O1 (tối ưu kỹ thuật, không phải thí nghiệm chất lượng):** `TfidfIndex.query` đổi sang chỉ mục đảo ngược; cách
  tính gốc giữ ở `query_brute`. Điều kiện chấp nhận ghi trước: 0 quyết định khác trên dev v4 + test v4 và khớp lần chạy T4_v4
  đã lưu. Kết quả: 0 khác, nhanh 5,4× (`reports/O1_inverted_index/`).
- **10/12/2026, sau T4:** sửa dòng chú thích phiên bản ở đầu ba file `framework/intents*.yaml` (chỉ chú thích, không đổi
  intent hay câu mẫu) → băm của `intents_v0.3.yaml` khác với bản đóng băng; nội dung dùng để chạy không đổi.
- **10/12/2026, sau T4:** đổi cách gọi "Healer" thành "người đồng hành" trong gói, FAQ, chính sách, giao diện và tài liệu
  (chỉ đổi chữ hiển thị). Kiểm lại trên test v4: 0 hành động và 0 intent khác so với lần chạy T4_v4.
- **10/12/2026, sau T4:** nháp trấn an chọn theo tình huống (`nhap_trieu_chung_nhe`, `nhap_suc_khoe`, `nhap_lo_lang` trong gói, BTC
  duyệt); chỉ đổi lời nháp. Kiểm: 0 hành động khác trên test v4.
- **10/12/2026, sau T4:** thêm vòng phản hồi (học ngay từ loại câu người duyệt chọn; câu trả lời chuẩn) chỉ bật trong web demo
  (`hoc_tu_phan_hoi`); `CONFIG_V4.train_extra` đọc thêm `data/private/hoc_them/*.jsonl` (chưa có file → kết quả T4 không đổi).
  Đánh giá hiệu quả học thêm sẽ đo ở khóa kế tiếp ("máy đoán đúng" trên tin mới), không đo lại trên test cũ.
- 10/12/2026 (sau T4, không đổi kết quả T4): kiểm tra chéo gói ([reports/cross_workshop](../reports/cross_workshop/REVIEW.md)).
  Câu trả lời chuẩn gắn theo chương trình thay vì theo đợt; câu hỏi nội dung không tự gửi ở chế độ tự động. Đã thử ngưỡng
  điểm đoạn và tỉ lệ cặp từ cho câu hỏi nội dung: không tách được gói đúng/gói khác → không dùng. Chạy lại test v4: 0 khác biệt.
- 10/12/2026 (sau T4, chỉ bật trong web demo, không đổi kết quả T4): (1) tin chỉ gồm lời chào hoặc hỏi có ai trực
  ("có ai không ạ", "alo") → chào lại, nhóm Ghi nhận. Trước đó tin này rơi vào nhánh độ tin cậy thấp và bị xếp nhầm vào
  nhóm Sức khỏe. Luật chạy sau lớp an toàn, chỉ khớp khi tin không có từ nội dung nào ngoài lời chào. (2) Khung câu trả lời
  mềm hơn ("Dạ, về …: <đoạn nguyên văn>", gói có thể đặt `giong_van.mau_tra_loi`); đoạn nguyên văn giữ nguyên.
  Chạy lại 216 câu test v4 với cả hai thay đổi: 0 khác biệt hành động. Dev: 1 câu khớp luật ("alo"), nhãn gốc đã là ghi nhận.
- 10/12/2026 (sau T4, chỉ bật trong web demo): câu hỗ trợ kỹ thuật (vẫn chuyển người) có nháp từ `online.huong_dan_loi_thuong_gap`
  của gói — mẹo khớp nhất (TF-IDF ≥ 0,25, bỏ mẹo "nhắn kỹ thuật"), không khớp thì hướng dẫn chung, kèm chỗ người duyệt dán link
  buổi hiện tại (link Zoom thật không nằm trong gói). `/btc` không cho gửi khi chưa dán link. Test v4: 0 khác biệt hành động.

