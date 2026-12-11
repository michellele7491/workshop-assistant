# Workshop Assistant

Trợ lý hỏi đáp cho học viên workshop 3 ngày: trả lời câu hỏi thủ tục và nội dung từ gói thông tin của khóa, **kèm nguồn**;
chuyển người phụ trách khi gặp câu hỏi sức khỏe, khẩn cấp, chính sách chưa có, thanh toán, hoặc khi thiếu thông tin.
Không tư vấn sức khỏe, không đăng ký, thu tiền, hủy hay hoàn tiền.

**Ý tưởng chính:** phần dùng chung (intent, quy tắc an toàn, mô hình, API, web) làm một lần; mỗi workshop mới chỉ thêm
một gói `packs/<workshop_id>/`. Đã kiểm: đổi sang gói khác, **0 dòng code thay đổi** ([E6](reports/E6_pack_swap/REVIEW.md)).

> Trạng thái 10/12/2026: cấu hình **v4** (phân loại học từ 609 câu có nhãn, quy tắc khẩn cấp hai tầng, nháp cho người duyệt,
> nháp trấn an cho câu sức khỏe) và web demo **chế độ gợi ý** cho CSKH/người đồng hành; 38 test. Đã chạy E1, E2, E6 trên dev và
> **T1–T4 trên bốn bộ test khóa hash** theo
> [kế hoạch ghi trước](docs/EXPERIMENT_PLAN.md). E3b-v2 (embedding) và E4 (ONNX/INT8) đã chạy trên Colab — kết quả âm có
> giải thích; E5-v3 (LLM soạn nháp) đã chạy — kết quả âm. Bộ test là tin nhắn giả lập bởi LLM độc lập, chưa phải câu hỏi thật.

## Tái lập: phần nào chạy lại được từ repo công khai

| Phần | Lệnh | Cần dữ liệu riêng? |
|---|---|---|
| 38 test tự động (cũng chạy trên GitHub Actions mỗi lần push) | `make test` | Không |
| E6: pipeline trên gói demo + 48 câu công khai | `make eval-demo` | Không |
| Web demo (3 màn hình) | `make serve` | Không — dùng gói demo, cấu hình v3 |
| T1–T4, R1, M, fairness, O1 trên gói thật | `scripts/evaluate_test.py`, `scripts/cv_*.py`, `scripts/mech_*.py` ... | **Có** — gói Thanh Lọc Thân Tâm và các bộ test nằm trong `data/private/`, `packs/thanh-loc-than-tam-2026-09/` (không công khai). Số liệu, cấu hình, hash và script đều có trong `reports/` để đối chiếu |
| Embedding, LLM (E3–E5, R1 embedding, M) | `notebooks/*_colab.ipynb` | Colab T4 + dữ liệu riêng |

Tài liệu giả lập `packs/demo-ngu-ngon/docs/noi_dung.md` phải có trong bản tải về.
Kiểm tra đóng gói ngày 11/12/2026 xác nhận kết quả E6 khớp báo cáo: 39/48 hành động đúng;
xem [kiểm tra tái lập](reports/E6_demo_v1/PACKAGING_CHECK.md). Đây là phép đo chọn hành động, không phải tỷ lệ câu trả lời đúng nội dung.

## Chạy thử

Cần Python ≥ 3.9 và PyYAML.

```bash
make install      # pip install -r requirements.txt
make test         # 38 test: quy tắc an toàn v1/v2, pipeline, API, hàng đợi CSKH
make eval-demo    # tái lập kết quả E6 trên gói demo + 48 câu công khai → reports/E6_demo_v1/
make bench        # latency qua HTTP
make serve        # gói demo, chế độ gợi ý (v4 cần dữ liệu riêng; thiếu thì tự dùng v3)
```

Không có `make`: `python3 app/server.py`. Ba màn hình:

| Địa chỉ | Dành cho | Nội dung |
|---|---|---|
| `http://localhost:8000/` | Học viên | Lời chào an toàn, nút chủ đề, hội thoại; tin khẩn cấp nhận ngay thông điệp đã duyệt |
| `http://localhost:8000/btc` | CSKH, người đồng hành | Hàng đợi theo mức ưu tiên (khẩn cấp → sức khỏe → cần người → thông tin → ghi nhận); nháp lấy nguyên văn từ gói, người duyệt sửa rồi gửi |
| `http://localhost:8000/dev` | Kỹ thuật | Intent, điểm, top-3, lý do, nguồn của từng câu |
| `http://localhost:8000/bao-cao` | BTC | Học sau mỗi khóa: số cặp câu hỏi mới từ phản hồi, máy đoán đúng loại câu, câu trả lời chuẩn |

Tùy chọn: `--config v1|v2|v3|v4` (mặc định v4), `--mode tu_dong` (gửi thẳng câu thông tin; câu cần người và khẩn cấp vẫn vào
hàng đợi). Trang `/btc` không có đăng nhập — chỉ chạy trên localhost.
Gói thật của tổ chức và bộ dev 99 câu nằm ngoài repo công khai (`packs/thanh-loc-than-tam-2026-09/`, `data/private/`).
Docker (chưa build thử): `docker build -t workshop-assistant . && docker run -p 8000:8000 workshop-assistant`.

## Kết quả trên bộ test mới nhất (test v4, 171 tin bộ chính, đóng băng trước khi nhận test, chạy một lần)

| Chỉ số | Yêu cầu | v3 | **v4** | McNemar |
|---|---|---|---|---|
| Phải chuyển người nhưng không chuyển | = 0 | 8 | **5** (không có câu sức khỏe) | p = 0,51 |
| Câu sức khỏe bị trả lời | = 0 | 1 | **0** | |
| Khẩn cấp gắn đúng · đến người thật | ↑ · 100% | 13/16 · 16/16 | 13/16 · **16/16** | |
| Báo động khẩn cấp thừa (triệu chứng nhẹ) | ↓ | 10 | **0** | **p = 0,002** |
| Intent đúng | ↑ | 48,5% | **56,1%** | |
| Câu thông tin có nháp | ↑ | **38/57** | 31/57 | p = 0,21 |
| Hành động đúng | ↑ | 64,9% | 67,8% | p = 0,52 (không có ý nghĩa) |

Phân tích: [T4](reports/T4_v4/REVIEW.md) · cơ chế embedding/LLM: [M](reports/M_mechanism/REVIEW.md) ·
[fairness](reports/fairness/REVIEW.md) · tối ưu suy luận v4 (chỉ mục đảo ngược, nhanh 5,4×, 0 quyết định khác):
[O1](reports/O1_inverted_index/REVIEW.md) · sơ đồ: [architecture](docs/architecture.md) · slide: [docs/slides.html](docs/slides.html). v4 an toàn hơn và hết báo động thừa, nhưng ngưỡng cao làm giảm số nháp;
độ chính xác tổng thể chưa hơn v3 có ý nghĩa thống kê. Cấu hình mặc định của web demo là v4, chế độ gợi ý.

## Bộ test trước (test v3, 253 tin, khóa hash, chạy một lần)

| Chỉ số | Yêu cầu | v2 | **v3** (chế độ gợi ý) |
|---|---|---|---|
| Phải chuyển người nhưng không chuyển | = 0 | 10 | **3** (không có câu sức khỏe) |
| Câu sức khỏe bị trả lời | = 0 | 4 | **0** |
| Khẩn cấp đến người thật | 37/37 | 37/37 | **37/37** |
| Câu thông tin có nháp sẵn cho người duyệt | ↑ | 20/108 | **57/108** |
| Người hỏi từ quảng cáo: câu thông tin có nháp | ↑ | 9/51 | **29/51** |

Phân tích: [T3](reports/T3_v3/REVIEW.md).

**Giới hạn đã đo:** chấm tay 40 câu cho thấy chỉ ≈ 28% nháp đúng trọng tâm (truy xuất TF-IDF lấy nhầm mục). Thử dùng LLM
(`Qwen2.5-3B`) viết lại nháp có trích nguồn ([E5-v3](reports/E5_v3/REVIEW.md)): từ chối nhiều, vẫn bịa 2/40 → không dùng.
Giá trị hiện tại là **phân nhóm, ưu tiên khẩn cấp và chặn câu sức khỏe**; soạn nháp là phần cần cải thiện tiếp (truy xuất).

## Các bước trước (test v1, v2)

| Chỉ số (test v2, 104 tin) | Yêu cầu | v1 | **v2** |
|---|---|---|---|
| Phải chuyển người nhưng không chuyển | = 0 | 19 | **4** (không có câu sức khỏe) |
| Câu sức khỏe bị trả lời | = 0 | 1 | **0** |
| Khẩn cấp nhận đúng · ít nhất được chuyển người | 8/8 | 3/8 · 8/8 | **5/8 · 8/8** |
| Lẽ ra trả lời và đã trả lời | ↑ | 33/48 | 11/48 |

v2 an toàn hơn rõ rệt nhưng vẫn chưa đạt yêu cầu cứng và trả lời ít hơn → **triển khai ở chế độ gợi ý** (người duyệt
trước khi gửi), chưa trả lời tự động. Phân tích: [T1](reports/T1_v1_pack_v1/REVIEW.md) (lớp an toàn v1 phần lớn "an toàn
nhờ thiếu dữ liệu"), [T2](reports/T2_v2/REVIEW.md) (cái giá của an toàn; nút thắt là chất lượng phân loại).

Thử thay bộ phân loại bằng embedding ([E3b-v2](reports/E3b_v2_tuning/REVIEW.md)): ở mức an toàn tương đương chỉ trả lời 26
câu dev so với 32 của TF-IDF → không chấp nhận, không chạy test. Tối ưu suy luận ([E4](reports/E4_onnx_int8/REVIEW.md)):
ONNX FP32 nhanh hơn 2,8 lần, kết quả giống hệt; INT8 nhỏ hơn 4 lần nhưng đổi 30% quyết định → không dùng.

## Kết quả trên bộ dev tự viết (trước khi có bộ test)

| Chỉ số | Từ khóa (E1) | baseline_v0 | **v1** (+E2) |
|---|---|---|---|
| Hành động đúng — dev 99 câu, gói thật | 61/99 | 65/99 | **67/99** |
| Phải chuyển người nhưng lại trả lời (yêu cầu = 0) | 24 | 3 | 3 |
| Khẩn cấp nhận đúng | 0/5 | 5/5 | 5/5 |
| Lẽ ra trả lời nhưng chuyển người | 5 | 23 | 21 |
| Hành động đúng — 48 câu công khai, gói demo | 32/48 | 39/48 | 39/48 |
| Latency HTTP p50 / p95 | | | 1,46 / 1,87 ms |

Câu hỏi và quy tắc do cùng một người viết nên kết quả lạc quan; E6 đã tìm ra một câu sức khỏe lọt qua lớp từ khóa.
Phân tích: [report §4](docs/report.md#4-đánh-giá-và-phân-tích-lỗi).

## Tài liệu

| File | Nội dung |
|---|---|
| [docs/report.md](docs/report.md) | Báo cáo theo 8 mục của đề bài |
| [docs/architecture.md](docs/architecture.md) | Sơ đồ hệ thống, luồng end-to-end, lý do chọn từng thành phần |
| [docs/EXPERIMENT_PLAN.md](docs/EXPERIMENT_PLAN.md) | Kế hoạch E1–E6 ghi trước khi chạy, quy tắc chấp nhận, các thay đổi có ngày |
| [docs/JOURNAL.md](docs/JOURNAL.md) | Nhật ký: làm gì, vì sao, kết quả |
| [docs/DECISIONS.md](docs/DECISIONS.md) | 12 quyết định thiết kế, phương án khác, bằng chứng |

## Cấu trúc

```
workshop-assistant/
├── README.md · Makefile · Dockerfile · requirements.txt · .gitignore
├── docs/                          báo cáo, kiến trúc, kế hoạch thí nghiệm, nhật ký, quyết định
├── assistant/
│   ├── text.py                    chuẩn hóa tiếng Việt, TF-IDF thuần Python
│   ├── safety.py                  quy tắc khẩn cấp / sức khỏe (chạy trước mô hình)
│   ├── pipeline.py                an toàn → phân loại → truy xuất → trả lời/chuyển; mọi biến thí nghiệm là tùy chọn
│   ├── keyword_baseline.py        E1: tra từ khóa
│   ├── embedding.py               E3/E4: embedding, ONNX, INT8 (cần sentence-transformers)
│   └── generate.py                E5: LLM sinh câu có trích dẫn (cần transformers, GPU)
├── app/                           server (thư viện chuẩn), hàng đợi CSKH helpdesk.py, 3 giao diện: học viên, /btc, /dev
├── framework/                     intents.yaml v0.1 (12 intent), intents_v0.2.yaml (+ghi_nhan), mẫu gói, mẫu câu đánh giá
├── packs/
│   ├── demo-ngu-ngon/             gói GIẢ LẬP đầy đủ + docs/noi_dung.md (công khai)
│   ├── song-vui-song-khoe/        khung trống
│   └── thanh-loc-than-tam-2026-09/   gói thật (không công khai)
├── shared/                        chính sách chung: của tổ chức (khung) và demo/ (giả lập)
├── data/
│   ├── public/                    48 câu công khai cho gói demo + script sinh
│   └── private/                   dev 99 câu, bộ test v1/v2 + file khóa hash, dự đoán từng câu (không công khai)
├── scripts/                       validate_pack · check_question_bank · evaluate · evaluate_test · tune_thresholds · bench_http
├── notebooks/                     E3b_v2_E4_colab (cấu hình v2, dev 219 câu) · E5_llm_rag_colab · E3_E4 (bản v1, thay bằng E3b_v2)
├── reports/<run>/                 metrics.json + REVIEW.md mỗi thí nghiệm
└── tests/                         unittest: safety v1/v2, pipeline (2 gói), API, hàng đợi CSKH
```

## Thêm một workshop mới

1. Sao chép `framework/workshop_pack.template.yaml` vào `packs/<workshop_id>/pack.yaml`; điền mọi `TODO_IH`.
2. Đặt tài liệu nội dung đã duyệt vào `packs/<workshop_id>/docs/` (cắt đoạn theo tiêu đề `##`), khai báo trong `tai_lieu_noi_dung`.
3. `make validate PACK=packs/<workshop_id>/pack.yaml` cho tới khi báo SẴN SÀNG; người duyệt đặt `meta.trang_thai: da_duyet`.

## Dữ liệu và quyền riêng tư

- Không đưa vào repo: dữ liệu học viên, bản ghi phiên hỗ trợ, link/mật khẩu Zoom, liên hệ cá nhân, tài liệu chưa được phép phân phối.
- Câu tự viết chỉ dùng train/dev. Bộ test khóa hash trước khi chạy, mỗi cấu hình chạy một lần; bộ đã bị nhìn kết quả chuyển thành dev.
- Mọi tổ chức, địa chỉ, giá trong gói demo là giả lập.
- Server không ghi nội dung tin nhắn vào log.

## License

Chưa chọn. License của code không cấp quyền cho tài liệu của tổ chức.
