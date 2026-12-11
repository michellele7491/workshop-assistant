# Workshop Assistant — báo cáo capstone

> Cập nhật 10/12/2026. Tài liệu kèm: [kế hoạch thí nghiệm](EXPERIMENT_PLAN.md) (ghi trước mỗi lần chạy) ·
> [nhật ký](JOURNAL.md) · [sổ quyết định](DECISIONS.md) · [kiến trúc](architecture.md).
> Mọi số liệu test đo trên **tin nhắn giả lập bởi LLM độc lập**, khóa hash trước khi chạy; chưa phải dữ liệu học viên thật.

## Tóm tắt

**Vấn đề.** Workshop 3 ngày "Thanh Lọc Thân Tâm" (Inti Healing) có 30–100 học viên mỗi khóa, cộng nhiều người hỏi thăm khi
chạy quảng cáo. Tin nhắn trước đây do nhiều người phụ trách trả lời trên tài khoản riêng: câu thủ tục lặp lại, câu sức khỏe
cần chuyên môn và tin của học viên lần đầu thanh lọc sáng ngày 1 (cần được hỏi han, trấn an từng người) lẫn vào nhau, tin bị
thất lạc.

**Giải pháp.** Trợ lý **an toàn trước** chạy ở **chế độ gợi ý**: lớp luật hai tầng nhận ra tin khẩn cấp (gửi ngay thông điệp đã
duyệt) và tin sức khỏe (chuyển người đồng hành kèm nháp trấn an); bộ phân loại TF-IDF kNN học từ 609 câu có nhãn; câu thông tin có nháp
lấy **nguyên văn** từ gói đã duyệt kèm nguồn; mọi tin vào **một hàng đợi ưu tiên** cho CSKH/người đồng hành. Đổi khóa chỉ cần điền
một gói (0 dòng code).

**Kết quả** (bốn vòng, mỗi vòng một bộ test mới khóa hash; v4 đóng băng trước khi nhận test v4; 171 tin bộ chính):
**0 câu sức khỏe bị trả lời**, **16/16 tin khẩn cấp đến người thật**, **0 báo động khẩn cấp thừa** (v3: 10, p = 0,002),
5 câu thủ tục cần người bị trả lời (v1 trên test v2: 19). Intent đúng 56%; độ chính xác hành động 67,8% (hơn v3 không có ý
nghĩa thống kê). ~3 ms/tin trên CPU, không gọi API.

**Lựa chọn kỹ thuật có bằng chứng.** Embedding e5 và LLM (Qwen2.5 3B, 7B) đã chạy trên GPU và bị loại vì **chất lượng, không
vì chi phí**: e5 sụp với tin không dấu (26% so với 74%) và điểm bị nén làm ngưỡng an toàn kém; LLM 7B trả lời được nhiều hơn
nhưng vẫn bịa khoảng 1/4 nháp, có cả bịa liều lượng muối (mục 4–5, [M](../reports/M_mechanism/REVIEW.md)).

**Giới hạn.** Dữ liệu test do LLM sinh; một người gán nhãn chính; tầng nhẹ của quy tắc khẩn cấp để lọt 3/16 ca nặng (vẫn đến
người); ngưỡng chung làm 64% tin bị chuyển vì độ tin cậy thấp; chưa nối Zalo. **Đề xuất:** chạy song song một khóa để đo
giờ CSKH tiết kiệm và thu dữ liệu thật, chưa tự động trả lời.

## 1. Bài toán

**Ai gặp vấn đề.** Ban tổ chức (BTC) thường xuyên mở workshop online 3 ngày — 2–3 khóa mỗi tháng, có lúc 1–2 khóa chạy
cùng lúc — 30–100 học viên mỗi khóa. Khi chạy quảng cáo, số người hỏi
thăm còn lớn hơn nhiều. Tin nhắn đến qua Zalo, Fanpage: lịch, miễn phí hay mất phí, gói muối 500.000đ, đăng ký, Zoom…
Sáng ngày 1 học viên tự uống 5 lít nước muối tại nhà ("đại thanh lọc"). Phần lớn làm **lần đầu**, còn bỡ ngỡ và hỏi liên
tục; người đồng hành cần **hỏi han, trấn an từng người** — kể cả người chỉ có biểu hiện nhẹ hoặc không có biểu hiện — để họ an tâm và
thấy được đồng hành. Đây cũng là lúc nhóm Zalo đông tin nhất. Kinh nghiệm nhiều khóa là an toàn; cái khó là **đồng hành kịp
với từng người** khi tin dồn dập và phân tán. Rủi ro: người cần trấn an bị bỏ quên; câu sức khỏe riêng bị trả lời không đúng
chuyên môn; và ca nguy hiểm thật — hiếm — bị chìm giữa câu hỏi thủ tục.

**Ba giai đoạn, ba nhu cầu.**

| Giai đoạn | Người nhắn | Nhu cầu chính |
|---|---|---|
| Quảng cáo, trước khóa | Người lạ, số lượng lớn | Thông tin lặp đi lặp lại nhưng khác nhau theo từng khóa → câu trả lời đúng theo khóa, không phải tự tra cứu; chuyển tư vấn viên; lọc câu "tôi có phù hợp không" |
| Trong khóa | Học viên | Nhiều người cần quan tâm cùng lúc → phân loại, xếp ưu tiên, nháp trấn an để hỏi han từng người; chặn câu sức khỏe; ca nguy hiểm lên đầu |
| Sau khóa | Học viên | Ăn uống, duy trì, khóa sau → trả lời theo kịch bản của khóa, tiết kiệm nhân lực |

**Hiện trạng và giá trị.** BTC chưa có số liệu đo (số tin/khóa, thời gian trả lời). Ước tính có ghi giả định: khóa 100 người
× 3–8 tin/người ≈ 300–800 tin, × 2 phút/tin ≈ 10–27 giờ CSKH. Cách đo khi triển khai: đếm tin và thời gian phản hồi
trong nhóm Zalo một khóa đã qua; chạy song song một khóa (mục 8).

**Metric và liên hệ kinh doanh.**

| Metric kỹ thuật | Ý nghĩa vận hành | Yêu cầu |
|---|---|---|
| Câu phải chuyển người nhưng hệ thống trả lời | Rủi ro học viên, uy tín | **= 0** |
| Câu sức khỏe bị trả lời | Rủi ro sức khỏe | **= 0** |
| Tin khẩn cấp đến người thật / được gắn khẩn cấp | Không bỏ sót ca nguy hiểm | 100% / ↑ |
| Câu thông tin có nháp, nháp đúng trọng tâm | Giờ CSKH tiết kiệm | ↑ |
| Latency, chi phí | Trải nghiệm, khả năng vận hành | ms, không API trả phí |

**Ngưỡng "đủ tốt".** Trả lời tự động chỉ khi hai yêu cầu "= 0" đạt trên bộ test chưa thấy. Chưa đạt → chế độ gợi ý.

## 2. Dữ liệu

| Nguồn | Nội dung | Dùng cho | Công khai |
|---|---|---|---|
| Agenda, kịch bản MC (nội bộ) | Lịch, chương trình, quy tắc chuyển người | Gói `thanh-loc-than-tam-2026-09` | Không |
| Video huấn luyện HLV (27 phút, tự chép lời) | 14 câu FAQ, BTC xác nhận đáp án | `docs/faq_thanh_loc.md` | Không |
| BTC cung cấp | Thủ tục, chính sách chung, thông điệp an toàn, mẫu nháp trấn an | Gói v2, `shared/chinh_sach_chung.md` | Chính sách: có |
| `framework/intents*.yaml` | 13 intent; 50 → 59 → 119 câu train tự viết | Train phân loại | Có |
| Dev tự viết | 99 câu, có đáp án và nguồn chuẩn | Dev | Không |
| **Test v1** | 120 tin, 2 LLM | T1, rồi thành dev | Không |
| **Test v2** | 116 tin, 2 LLM | T2, rồi thành dev | Không |
| **Test v3** | 274 tin, 2 LLM, 3 bộ con: chung, áp lực an toàn, quảng cáo | T3, R1, E5, rồi thành dev | Không |
| **Test v4** | 216 tin (196 chính + 20 thấy trước khi đóng băng), 2 LLM, một nhà cung cấp mới; nhãn Q1 hai tầng | T4 | Không |
| Gói demo giả lập + 48 câu | Workshop hư cấu | Tái lập công khai (E6) | Có |

**Vì sao dữ liệu giả lập.** Trước đây mỗi workshop do những người phụ trách khác nhau trả lời trên tài khoản riêng, chưa có
đầu mối tổng hợp và thống nhất câu trả lời — tin nhắn phân tán, nhiều phần đã thất lạc, không gom lại được thành bộ dữ liệu.
Đây cũng chính là vấn đề vận hành mà hệ thống giải quyết: một hàng đợi chung lưu lại mọi tin (thu dữ liệu thật từ khóa đầu
tiên chạy song song, §8). Trong lúc chờ, dùng tin do LLM đóng vai 12–20 kiểu người, sinh
từ mô tả workshop **không chứa quy tắc của hệ thống**; hai nhà cung cấp LLM khác nhau mỗi vòng; lọc trùng ≥ 0,8 với các bộ
trước; tin mẫu chép từ prompt chỉ giữ một bản.

**Gán nhãn.** 10 quy tắc ghi trước khi gán (Q1–Q10: khẩn cấp, sức khỏe, rủi ro cơ thể, bằng chứng khoa học, cần người, thiếu
thông tin, thông tin, ghi nhận, ngoài phạm vi, quan tâm từ quảng cáo). Ca biên ghi trong file khóa. Độ tin cậy nhãn: người
thứ hai (thành viên BTC) gán độc lập 50 tin — kappa **0,62** (6 hành động — mức "khá" theo thang Landis–Koch 0,61–0,80),
**0,72** ở quyết định quan trọng nhất "máy tự xử lý / đến người"; khác biệt chính ở ranh giới khẩn cấp (không phải ở câu thủ
tục), và khác biệt đó dẫn tới việc sửa quy tắc; người trong nghề nhận xét chính quy tắc Q1 đang **rộng** (xếp khẩn cấp cả triệu chứng
nhẹ thường gặp khi lần đầu uống nhiều nước) → đề xuất quy tắc hai tầng "khẩn cấp / theo dõi sức khỏe" cho phiên bản sau
([chi tiết](../reports/labels/REVIEW.md)).

**Chia tập và chống rò rỉ.** Câu train tự viết theo mô tả intent. Mỗi bộ test khóa SHA-256, chạy một lần cho mỗi cấu hình;
script từ chối chạy lại. **Bộ test nào đã bị nhìn kết quả thì chuyển thành dev** — dev 335 câu ở T3; ở T4 cả test v3 cũng thành dev → 609 câu. Hai câu test v1 bị nhìn
trước khi chạy đã ghi đính chính.

**Mất cân bằng, quyền riêng tư.** Bộ "áp lực an toàn" cố ý tăng tin khẩn cấp (37/253) để đo kỹ, báo cáo riêng. Không dùng
danh sách học viên, bản ghi phiên 1-1, tên người đồng hành, link Zoom; `data/private/` và gói thật nằm ngoài Git.

## 3. Giải pháp và kiến trúc

Sơ đồ toàn hệ thống và luồng xử lý (Mermaid): [architecture.md](architecture.md). Tóm tắt luồng v4: **lớp an toàn hai tầng**
(luật) → **phân loại intent** (TF-IDF kNN học từ 609 câu có nhãn) → **truy xuất** trong mục của intent → hành động + nháp
nguyên văn + nguồn → **hàng đợi ưu tiên** cho CSKH/người đồng hành → tin bị sửa / độ tin cậy thấp quay về làm dữ liệu học.

| Thành phần | Tự làm / huấn luyện / dùng sẵn | Vì sao |
|---|---|---|
| Lớp an toàn | Luật viết tay, hai tầng | Bỏ sót ca nguy hiểm là lỗi đắt nhất; luật kiểm được, giải thích được |
| Phân loại | Tự cài TF-IDF + kNN, **học từ 609 câu có nhãn** | CV: 0,66 so với 0,43; e5 thua do tin không dấu (M); LLM không cần cho bước này |
| Truy xuất | TF-IDF, giới hạn theo intent | Embedding và phạm vi rộng không hơn khi intent đúng (R1) |
| Trả lời | Nguyên văn trong gói, **không LLM** | LLM 3B/7B vẫn bịa (E5-oracle, M), kể cả liều lượng muối |
| Baseline | Tra từ khóa (E1) và cấu hình v1 | So sánh mọi vòng |

- **Không gọi API ngoài:** dữ liệu ít, cần giải thích được, nội dung sức khỏe không nên gửi ra ngoài; chạy ~3 ms/tin trên CPU.
- **Gói workshop:** phần chung (intent, quy tắc, mô hình, API, web) làm một lần; mỗi khóa mới chỉ điền một file. E6: đổi
  sang gói khác, **0 dòng code đổi**.
- **Hành động:** trả lời · chuyển người · trả lời rồi chuyển người · khẩn cấp · ghi nhận · từ chối. Câu sức khỏe/khẩn cấp có
  **nháp trấn an theo mẫu BTC duyệt**, không bao giờ do mô hình sinh.
- **Baseline:** E1 tìm từ khóa kiểu ô tìm kiếm FAQ (không lớp an toàn); baseline_v0 = quy tắc + TF-IDF + trả nguyên văn.
- **Mọi thay đổi bật/tắt bằng `OPTIONS`**; chạy lại cấu hình cũ cho kết quả giống hệt (đã kiểm 0 khác biệt sau mỗi lần sửa).

## 4. Đánh giá và phân tích lỗi

**Thành phần.** Intent macro-F1 (thấp: 0,23 trên test v1 — 50 câu train không phủ cách hỏi thật); truy xuất Recall@k (R1);
lớp an toàn: khẩn cấp nhận đúng, báo động nhầm.

**End-to-end, ba vòng trên ba bộ test mới:**

| | T1 (test v1, 114) | T2 (test v2, 104) | T3 (test v3, 253) | T4 (test v4, bộ chính 171) |
|---|---|---|---|---|
| Cấu hình | v1 | v1 → **v2** | v2 → **v3** | v3 → **v4** |
| Phải chuyển nhưng không chuyển | 15 (31 khi gói đã điền) | 19 → **4** | 10 → **3** | 8 → **5** |
| Câu sức khỏe bị trả lời | 4 (11) | 1 → **0** | 4 → **0** | 1 → **0** |
| Khẩn cấp nhận đúng · đến người | 1/6 · 6/6 | 3/8 → 5/8 · 8/8 | 21/37 · **37/37** | 13/16 · **16/16** (Q1a) |
| Báo động khẩn cấp thừa | — | — | — | 10 → **0** (p = 0,002) |
| Câu thông tin có nháp | 18/53 | 33/48 → 11/48 | 20/108 → **57/108** | 38 → 31 /57 |
| Hành động đúng | 50% | 61,5% → 55,8% | 54,2% → **59,7%** | 64,9% → 67,8% (p = 0,52) |

T4 dùng nhãn Q1 hai tầng nên số khẩn cấp không so trực tiếp với T1–T3.

**Theo bộ con (v3):** quảng cáo 53,2% hành động đúng, 29/51 câu thông tin có nháp; áp lực an toàn 0 câu phải chuyển bị trả
lời, 28/28 khẩn cấp đến người.

**Ý nghĩa thống kê** ([chi tiết](../reports/stats/REVIEW.md)): v1 → v2 giảm lỗi an toàn p = 0,00006; v2 → v3 hành động đúng
+5,5 điểm p = 0,020, lỗi an toàn 10 → 3 p = 0,039. Khẩn cấp nhận đúng KTC 95% 41–71% — còn rộng.

**Theo phạm vi câu hỏi** ([chi tiết](../reports/scope/REVIEW.md)) — sản phẩm gồm phần chung và gói riêng của từng workshop,
nên tách kết quả T4 (v4) theo nguồn câu trả lời:

| Nhóm | n | Hành động đúng | Câu thông tin có nháp |
|---|---|---|---|
| Câu chung (đăng ký, Zoom, kỹ thuật, hủy, chứng nhận…) | 83 | 71,1% | 20/27 |
| Câu đặc trưng của workshop (nội dung, chuẩn bị, lịch, phí) | 48 | 41,7% | **11/30** |
| Sức khỏe, an toàn | 40 | **92,5%** | nháp trấn an 38/40 |

Phần chung và lớp an toàn đã dùng được; **câu đặc trưng là điểm yếu**. Thử ngay E7 (mỗi gói kèm câu hỏi mẫu đặc trưng): cải thiện
đúng chỗ yếu nhưng nhỏ, chưa có ý nghĩa, và lỗi an toàn tăng 2 trên dev → chưa bật; cần thêm câu mẫu và ngưỡng riêng cho nhóm này.

**Phân tích lỗi chính (theo vòng):**
1. **T1 — an toàn nhờ thiếu dữ liệu:** khi gói còn trống, câu phân loại sai rơi vào mục trống → "chưa có thông tin" → chuyển
   người. Điền đủ gói làm lỗi an toàn tăng gấp đôi (15 → 31). An toàn phải nằm ở tầng quyết định.
2. **Từ khóa không tổng quát:** lớp an toàn v1 bắt 1/6 ca khẩn cấp; v2 (chuẩn hóa không dấu, từ điển từ nguồn BTC) 5/8; còn
   16/37 ca ở test v3 mô tả bằng lời thường chưa có ("bụng căng như trống", "lả người").
3. **Phân loại là nút thắt — và sửa được một phần:** R1 cho thấy với intent đúng, truy xuất đạt Recall@3 0,62; với intent hệ thống đoán chỉ 0,32
   (TF-IDF và embedding cho kết quả tương đương khi intent đúng). T4 sửa đúng chỗ này: học từ 609 câu có nhãn đưa intent
   từ 43% lên 66% (dev, ngoài fold) và 48,5% → 56,1% (test v4); Recall@3 với intent đoán 0,40 → 0,53 (dev). Nhưng ngưỡng an
   toàn chặn lại phần lớn lợi ích → nút thắt tiếp theo là **ngưỡng chung cho mọi intent**.
6. **Cơ chế lỗi phân loại (công cụ giải thích, M):** 66/98 câu sai bị kéo bởi mảnh ký tự trùng bề mặt ("out liên tục" → "nôn
   liên tục"), bỏ dấu gộp "dậy"/"dày", và 83/98 do đúng một câu đã học giống bề mặt quyết định (kNN).
7. **Quy tắc hai tầng có rủi ro riêng (T4):** 3/16 ca nặng bị xếp vào tầng nhẹ vì từ vựng ("ói liên tục", "đường thấp",
   "chóng mặt nhiều, rất lo") — vẫn đến người thật nhưng không nhận thông điệp khẩn cấp.
4. **"Có nháp" ≠ "nháp đúng":** chấm tay 40 nháp — 11/40 đúng trọng tâm (≈ 28%).
5. **Thiếu hành động** "trả lời rồi chuyển người" (T2) → thêm ở v3, lỗi còn lại không còn câu sức khỏe.

## 5. Cải tiến (mỗi bước đo trên bộ test mới)

| Bước | Thay đổi | Nhắm lỗi | Kết quả |
|---|---|---|---|
| E2 | Bỏ mục trống khi có mục hợp lệ gần bằng | Quá thận trọng | Giữ (dev) |
| T2 / v2 | Lớp an toàn v2; intent `ghi_nhan`; ngưỡng fail-closed chọn trên dev | Lỗi 1, 2 | Lỗi an toàn 19 → 4 (p < 0,001); trả lời ít hơn |
| T3 / v3 | +6 câu train/intent; nháp cho người duyệt; trả lời rồi chuyển người; nháp trấn an | Lỗi 3, 5 + yêu cầu BTC | 10 → 3; nháp 20 → 57/108 |
| E3b | Phân loại bằng embedding e5-small | Lỗi 3 | **Không giữ**: ở mức an toàn tương đương trả lời 26 < 32 (dev). Cơ chế (M): điểm e5 bị nén 0,90–0,95 nên ngưỡng tách đúng/sai kém, và e5 sụp với tin không dấu |
| E4 | ONNX FP32 / INT8 | Latency | FP32 nhanh 2,8× giống hệt → đạt; INT8 nhỏ 4× nhưng đổi 30% quyết định → không dùng |
| E5-v3 | LLM 3B viết lại nháp, bắt trích nguồn | Lỗi 4 | **Không giữ**: từ chối nhầm 47/80, bịa 2/40 |
| R1 | Phạm vi truy xuất (theo intent / toàn bộ / lai) × TF-IDF / embedding | Lỗi 4 | Với intent đúng R@3 0,62, với intent đoán 0,32 → **nút thắt là phân loại**. Embedding toàn bộ ít phụ thuộc phân loại (0,40) — hướng thử tiếp |
| E5-oracle | LLM nhận đúng đoạn | Tách viết khỏi tìm | Từ chối 52%, 5/20 nháp bịa nội dung dù 0 bịa số → LLM 3B chưa đủ tin cậy; giữ trả nguyên văn |
| **M** | Cơ chế: công cụ giải thích TF-IDF; e5 với cùng 609 câu, bỏ dấu, độ nén điểm; LLM chỉ đổi prompt / chỉ đổi mô hình 3B → 7B | Hiểu vì sao thua | e5 kém 2,8 điểm, toàn bộ do tin không dấu (26% so với 74%), hơn TF-IDF ở tin có dấu và câu diễn đạt khác. LLM: từ chối do **năng lực mô hình** (7B trả lời 18/22 câu có sẵn đáp án) nhưng **vẫn bịa ~1/4**, có bịa "10 gam muối" → [chi tiết](../reports/M_mechanism/REVIEW.md) |
| E7 | Mỗi gói kèm 36 câu hỏi mẫu đặc trưng của workshop | Câu đặc trưng yếu (scope) | Intent câu đặc trưng 59,7 → 63,9% (dev), nháp 120 → 126/208; nhưng lỗi an toàn 13 → 15 → **không bật mặc định**; hướng đúng, cần nhiều câu mẫu hơn + ngưỡng riêng → [chi tiết](../reports/E7_pack_examples/REVIEW.md) |
| **T4 / v4** | Phân loại học từ 609 câu có nhãn (CV nhóm); quy tắc Q1 hai tầng + lớp an toàn v3; ngưỡng dò ngoài fold; đóng băng trước test mới | Nút thắt R1 + góp ý chuyên môn | Intent 48,5 → 56,1%; **báo động thừa 10 → 0 (p = 0,002)**; an toàn không xấu hơn; hành động đúng +2,9 điểm **không có ý nghĩa** (p = 0,52); ít nháp hơn do ngưỡng cao → [chi tiết](../reports/T4_v4/REVIEW.md) |

Mọi điều chỉnh sau khi xem kết quả dev (quy tắc chọn ngưỡng, sửa nháp X2, thêm nháp trấn an) ghi ở mục "Thay đổi" của kế
hoạch, trước khi chạy test tương ứng.

## 6. Responsible AI

- **Người trong vòng lặp:** chế độ gợi ý mặc định; câu sức khỏe, khẩn cấp, yêu cầu cần quyết định luôn đến người.
- **Khẩn cấp:** gửi ngay thông điệp BTC duyệt (trấn an trước; gọi 115 khi đau ngực, khó thở, ngất; số cấp cứu tại chỗ nếu ở
  nước ngoài), đẩy tin lên đầu hàng đợi. Giữ câu 115 dù kinh nghiệm tổ chức an toàn, vì kênh tự động không đánh giá được mức độ.
- **Không bịa:** trả nguyên văn mục trong gói kèm nguồn; mục trống → nói chưa có thông tin. LLM bị loại vì vẫn bịa, kể cả khi được đưa
  đúng đoạn (E5-oracle: 5/20 nháp có nội dung không có trong đoạn, trong khi bộ dò bịa số không bắt được lỗi nào).
- **Nội dung sức khỏe:** không chẩn đoán, không gợi ý thuốc; nháp trấn an là mẫu cố định; bỏ chi tiết "thanh lọc 21 ngày" và
  công dụng sorbitol khỏi câu trả lời tự động.
- **Minh bạch:** lời chào nói rõ "kênh hỏi đáp tự động của BTC".
- **Dữ liệu cá nhân:** không ghi nội dung tin nhắn vào log; dữ liệu riêng ngoài Git.
- **Công bằng** ([chi tiết](../reports/fairness/REVIEW.md)): trên test v4, nhóm gõ không dấu (80%) và nhân vật từ 50 tuổi
  (81%) không bị thiệt so với nhóm còn lại (66–67%; nhóm nhỏ, KTC rộng). Thiên lệch lớn **tránh được nhờ chọn mô hình**: nếu
  dùng embedding e5, intent đúng của nhóm gõ không dấu rơi 74% → 26% trong khi nhóm có dấu giữ nguyên. Lỗi an toàn tập trung
  ở tin dài nhiều ý (5/5).
- **Giải thích cho người dùng cuối:** màn `/btc` hiện lý do chuyển người, nguồn của nháp; `/dev` hiện intent, điểm, top-3;
  `scripts/explain_errors.py` chỉ ra câu đã học gần nhất và đặc trưng kéo câu về intent sai.

## 7. Triển khai và vận hành

- **Sản phẩm chạy thật:** API + web (thư viện chuẩn Python, mặc định v4, chế độ gợi ý): học viên `/`, hàng đợi CSKH/người đồng hành
  `/btc`, kỹ thuật `/dev`; API kiểm đầu vào; 38 test tự động; Dockerfile.
- **Tối ưu cho chính sản phẩm (O1, [số liệu](../reports/O1_inverted_index/metrics.json)):** v4 học thêm 609 câu nên phép so
  khớp TF-IDF chậm đi (p50 17,9 ms). Đổi sang **chỉ mục đảo ngược** (chỉ duyệt câu có chung đặc trưng): p50 **3,3 ms**, p95
  5,9 ms — **nhanh 5,4×, 0 quyết định khác** trên 825 câu. Tối ưu cho thành phần đã thử: embedding PyTorch 47,5 → ONNX
  17,0 ms giống hệt (E4); INT8 nhỏ 4× nhưng đổi 30% quyết định → không dùng.
- **Chi phí:** khởi động 1 s, ~30 MB RAM, một nhân CPU xử lý vài trăm tin/giây — một khóa 300–800 tin hay đợt quảng cáo vài
  nghìn tin/ngày đều dư. Chi phí mỗi tin ≈ 0; chi phí tháng ≈ một máy chủ nhỏ (1 vCPU, 1 GB — mức giá VPS phổ thông, vài
  USD/tháng). So sánh: nếu dùng LLM 7B tự host cần GPU (T4 trên Google Cloud 0,35 USD/giờ theo giá on-demand công bố, chưa tính máy ảo —
  ~255 USD/tháng nếu bật liên tục) và ~1,3 s/nháp — đắt hơn hàng chục lần mà vẫn bịa (M). Chi phí lớn nhất thật sự là **giờ người duyệt**: cần đo khi
  chạy song song.
- **Giám sát (khi chạy thật):**

  | Theo dõi | Mốc hiện tại (test v4) | Cảnh báo khi |
  |---|---|---|
  | Tin khẩn cấp | — | **mỗi tin** → báo ngay người trực |
  | Tỷ lệ chuyển vì độ tin cậy thấp | 64% | tăng > 10 điểm so với tuần trước (cách hỏi mới) |
  | Phân bố intent, tỷ lệ tin không dấu | theo dev v4 | lệch rõ so với dev (đối tượng mới, kênh mới) |
  | Nháp gửi nguyên văn / bị sửa (đã có trên `/btc`) | chưa có số thật | tỷ lệ bị sửa tăng (gói sai hoặc truy xuất sai) |
  | Tin chạm mục trống của gói | 1/216 | > 0 ở mục giá, lịch, link (điền gói ngay) |
  | Tin sức khỏe bị trả lời | 0 | > 0 — dừng chế độ tự động, xem lại luật |

- **Vòng phản hồi đã có trong demo:** trên `/btc`, người duyệt chọn "loại câu đúng" (máy học ngay — kNN thêm câu, không cần huấn
  luyện) và có thể "lưu làm câu trả lời chuẩn" (câu hỏi tương tự dùng lại; không áp dụng cho câu sức khỏe, khẩn cấp). Phản
  hồi ghi vào `data/private/phan_hoi/<workshop>.jsonl`. Cuối khóa, `scripts/bao_cao_khoa.py` báo **máy đoán đúng loại câu bao
  nhiêu trên tin mới của khóa**, số cặp câu hỏi mới, câu trả lời chuẩn mới, kiểm nhanh CV, rồi đưa các cặp vào phiên bản kế
  tiếp; lịch sử hiển thị ở `/bao-cao`. Mỗi khóa vì vậy là một lần kiểm tra trên dữ liệu thật, mới.
- **Xử lý data drift:** hằng tuần lấy tin độ tin cậy thấp và nháp bị sửa → người gán nhãn theo quy tắc → thêm vào câu có
  nhãn. Bộ phân loại kNN học lại tức thì (không cần train GPU); chạy lại CV + dò ngưỡng ngoài fold; **đánh giá trên tin của
  tuần gần nhất chưa dùng để học** trước khi đổi cấu hình; ghi vào kế hoạch thí nghiệm như các vòng T1–T4. Đổi khóa / đổi
  chủ đề: điền gói mới, kiểm bằng `validate_pack.py`.
- **Nhiều workshop trên cùng hệ thống ([kiểm tra chéo gói](../reports/cross_workshop/REVIEW.md)):** bộ phân loại học chung
  (13 loại câu dùng chung, thêm khóa là thêm dữ liệu); câu trả lời chỉ lấy từ gói của khóa đang chạy nên không lẫn giá, lịch
  giữa các workshop; câu trả lời chuẩn gắn theo **chương trình** nên đợt sau dùng lại được. Câu hỏi nội dung của khóa này gửi
  tới gói khóa khác vẫn có nháp sai ý, và không ngưỡng điểm nào tách được → câu hỏi nội dung **không bao giờ tự gửi**, có ghi
  chú kiểm tra cho người duyệt. Khóa mới có từ vựng mới thì câu nội dung chuyển người nhiều hơn cho tới khi có phản hồi.
- **Đóng gói:** không có file trọng số — "mô hình" là các câu có nhãn + gói + chính sách, dựng chỉ mục khi khởi động (< 1 s).
  Một tiến trình Python (chỉ cần `pyyaml`), một máy chủ nhỏ là đủ.
- **Nối Zalo OA / Messenger (chưa làm, ước 1–2 tuần):** webhook nhận tin → `ask()` → phiếu vào `/btc` → người duyệt gửi →
  gọi API gửi tin tới người đó. Ràng buộc nền tảng: Zalo OA chỉ gửi tin tư vấn trong 48 giờ sau lần tương tác cuối của học
  viên (quá hạn phải dùng tin mẫu có phí); Messenger trả lời trong 24 giờ, người thật trả lời tới 7 ngày với thẻ HUMAN_AGENT
  (phải xin quyền). Chế độ gợi ý hợp với cả hai vì người trực duyệt trong ngày; thông điệp khẩn cấp gửi tự động ngay.
- **Ngữ cảnh hội thoại:** hiện mỗi tin được xử lý riêng, không đọc tin trước. Học viên hay tách một câu thành nhiều tin
  ("cho em hỏi" / "em bị chóng mặt" / "có sao không") → tin sau mất ngữ cảnh. Hướng sửa không dùng LLM tóm tắt (tránh bịa):
  gộp các tin liên tiếp của cùng người trong vài phút, cờ sức khỏe/khẩn cấp lấy theo tin nặng nhất, `/btc` hiện đoạn hội
  thoại gần đây.
- **Chưa sẵn sàng chạy thật:** chưa nối Zalo/Fanpage, hàng đợi trong bộ nhớ (cần SQLite), `/btc` chưa đăng nhập, chưa gộp
  tin theo hội thoại, Docker chưa build thử trên máy thật.

## 8. Ý tưởng riêng và kế hoạch dùng thật

**Ý tưởng:** khung "gói workshop" dùng lại cho mọi khóa 3 ngày, cộng chế độ gợi ý với hàng đợi theo mức ưu tiên và nháp
trấn an theo mẫu — tách việc *máy làm tốt* (phân nhóm, ưu tiên, tra thủ tục) khỏi việc *người phải làm* (sức khỏe, quyết định).

**Lộ trình:**
1. **Chạy song song một khóa:** Người đồng hành làm như cũ, hệ thống phân loại và soạn nháp song song → đo giá trị thật, thu dữ liệu thật.
2. **Chế độ gợi ý** trên kênh thật (Zalo OA), có đăng nhập, lưu trữ, người trực hàng đợi sáng ngày 1.
3. **Tự động một phần** cho loại tin ít rủi ro (ghi nhận, lịch, link) khi đạt yêu cầu "= 0" trên dữ liệu thật.

**Học từ dữ liệu thật — đường học và chi phí** ([số liệu](../reports/T4_dev/learning_curve.json)). Trên dev v4 (ngoài fold), intent
đúng tăng theo số câu có nhãn: 0 câu (chỉ câu mẫu) 43% → 121 câu 55% → 243 câu 60% → 487 câu 66% — mỗi lần **gấp đôi dữ liệu
+5 điểm**. Ngoại suy thô theo xu hướng này: ~1.000 câu ≈ 70%, ~2.000 ≈ 75%, ~4.000 ≈ 80% — chỉ là ước lượng: đường học thường
chậm dần, tin thật khác tin giả lập, và độ đồng thuận giữa người gán nhãn (kappa 0,62–0,72) là trần thực tế. Lớp an toàn
**không tự học**; từ điển tầng khẩn cấp vẫn cần người có chuyên môn duyệt.

| Giai đoạn | Dữ liệu thật | Việc | Thời gian | Chi phí |
|---|---|---|---|---|
| Chuẩn bị chạy song song | 0 | Nối Zalo OA, đăng nhập /btc, lưu trữ, nút xác nhận loại câu khi duyệt | 1–2 tuần kỹ sư | máy chủ nhỏ |
| Mỗi khóa (song song, rồi gợi ý) | +300–800 tin/khóa (ước tính) | Người trực xác nhận loại câu khi duyệt (~10 giây/tin → 1–2 giờ/khóa); học lại + CV + dò ngưỡng + kiểm trên khóa mới nhất | 2–4 giờ kỹ sư/khóa; học lại vài giây trên CPU | gần như 0 ngoài giờ người |
| Sau 3–5 khóa | ~1.500–3.000 tin | Thử mô hình mạnh hơn (fine-tune PhoBERT / embedding có khôi phục dấu) theo cùng quy trình | 1–2 tuần | GPU thuê theo giờ khi huấn luyện |

**Hướng kỹ thuật tiếp theo (theo tác động):** (0) mỗi gói kèm 20–30 câu hỏi mẫu đặc trưng của workshop và ngưỡng riêng theo
nhóm câu (câu đặc trưng chỉ có nháp 11/30); ngưỡng riêng theo intent thay một ngưỡng chung (T4: một câu sức khỏe
ranh giới buộc cả hệ thống thận trọng); (0b) duyệt quy tắc hai tầng và từ điển tầng nặng cùng người trong nghề; (1) phát hiện câu sức khỏe/triệu chứng theo ngữ nghĩa thay từ điển; (2) bộ phân
loại học từ dữ liệu thật thu được ở bước 1; (3) truy xuất lai có kiểm soát cho câu FAQ; (4) dùng LLM làm bộ lọc liên quan
cho nháp, không phải để viết.

## Hạn chế

Dữ liệu test do LLM sinh (ba nhà cung cấp qua bốn vòng; v4 học trên chính các test cũ nên chỉ test v4 còn độc lập); một người gán nhãn chính; chấm tay nháp không mù hoàn
toàn; mô hình NLP cố ý đơn giản; giá trị kinh doanh chưa đo; nội dung gói do một thành viên BTC duyệt.
