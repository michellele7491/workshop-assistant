# Kiến trúc hệ thống (cấu hình v4)

## Toàn hệ thống

```mermaid
flowchart LR
    subgraph Kenh["Kênh nhắn tin"]
        HV["Học viên / người hỏi từ quảng cáo<br/>(hiện: trang web demo; sau: Zalo OA, Fanpage)"]
    end
    subgraph Core["Trợ lý (assistant/)"]
        P["Pipeline v4<br/>an toàn → phân loại → truy xuất → hành động + nháp"]
    end
    subgraph Data["Dữ liệu cấu hình"]
        PK["Gói workshop<br/>packs/&lt;id&gt;/pack.yaml + FAQ"]
        CS["Chính sách chung<br/>shared/chinh_sach_chung.md"]
        IN["Intent + câu mẫu<br/>framework/intents_v0.3.yaml"]
        LB["Câu có nhãn (609)<br/>data/private/dev_v4_labeled.jsonl"]
    end
    subgraph Ops["Vận hành (app/)"]
        Q["Hàng đợi ưu tiên /btc<br/>khẩn cấp → sức khỏe → cần người → thông tin → ghi nhận"]
        BTC["CSKH / người đồng hành<br/>duyệt, sửa, gửi"]
        MON["Thống kê: nháp gửi nguyên văn / đã sửa,<br/>lý do chuyển người"]
    end
    HV -->|tin nhắn| P
    PK & CS --> P
    IN & LB -->|học kNN khi khởi động| P
    P -->|khẩn cấp: thông điệp đã duyệt gửi ngay| HV
    P --> Q --> BTC -->|trả lời| HV
    BTC --> MON
    MON -.->|tin độ tin cậy thấp, nháp bị sửa → gán nhãn → thêm vào câu có nhãn| LB
```

## Luồng xử lý một tin

```mermaid
flowchart TD
    M[Tin nhắn] --> S{"1. Lớp an toàn v3<br/>assistant/safety.py — luật"}
    S -- "Q1a dấu hiệu nguy hiểm<br/>hoặc ≥ 2 triệu chứng + nhấn mạnh" --> K["KHẨN CẤP<br/>gửi ngay thông điệp đã duyệt (kèm 115)<br/>+ đầu hàng đợi, nháp trấn an"]
    S -- "Q1b triệu chứng nhẹ / bệnh nền,<br/>thuốc, thai sản, tuổi ≥ 60" --> H["CHUYỂN NGƯỜI — nhóm Sức khỏe<br/>nháp trấn an theo mẫu, không tư vấn"]
    S -- không --> C["2. Phân loại intent<br/>TF-IDF (từ, cặp từ, chuỗi ký tự; bỏ dấu, mở rộng viết tắt)<br/>kNN trên 119 câu mẫu + 609 câu có nhãn"]
    C -- "sức khỏe đứng thứ 2 sát nút (≥ 0,75 × top-1)" --> H
    C -- "điểm < 0,40" --> L["CHUYỂN NGƯỜI — độ tin cậy thấp<br/>kèm nháp thủ tục nếu điểm ≥ 0,15"]
    C -- "điểm ≥ 0,40" --> R{"3. Định tuyến theo nguồn của intent"}
    R -- "gói / FAQ / chính sách" --> T["Truy xuất TF-IDF trong mục của intent<br/>(chỉ mục đảo ngược, O1)"]
    R -- "handoff" --> HO[CHUYỂN NGƯỜI]
    R -- "ghi nhận" --> G[GHI NHẬN ngắn]
    R -- "ngoài phạm vi" --> D[TỪ CHỐI LỊCH SỰ]
    T -- "không đoạn nào ≥ 0,05 / mục còn trống" --> NA["CHUYỂN NGƯỜI — 'chưa có thông tin', không đoán"]
    T -- "có đoạn" --> A["TRẢ LỜI nguyên văn + nguồn"]
    A -- "tin là yêu cầu cần người thực hiện<br/>(hoàn tiền, kiểm tra giúp...)" --> AC["TRẢ LỜI RỒI CHUYỂN NGƯỜI"]
```

## Thành phần: tự làm, huấn luyện hay dùng sẵn — và vì sao

| Thành phần | Cách làm | Huấn luyện? | Vì sao (bằng chứng) | Đã thử thay thế |
|---|---|---|---|---|
| Lớp an toàn | Luật từ khóa hai tầng, so khớp có dấu và không dấu | Không — viết tay từ tài liệu BTC, quy tắc nhãn | Bỏ sót ca nguy hiểm đắt hơn mọi lỗi khác; luật kiểm được từng câu, giải thích được | — (đo: 13/16 khẩn cấp gắn đúng, 16/16 đến người, T4) |
| Phân loại intent | TF-IDF tự cài + kNN | **Tự học** từ 609 câu có nhãn (không gradient; thêm câu = học) | CV nhóm: 0,66 so với 0,43 khi chỉ có câu mẫu; logistic 0,67 (không đáng phức tạp hơn); học lại tức thì khi có dữ liệu mới | Embedding e5 (63%, sụp với tin không dấu — M); logistic regression (T4) |
| Truy xuất | TF-IDF trong mục của intent | Không | Recall@3 0,53 với intent đoán (dev); mở rộng đoạn bằng câu hỏi mẫu không giúp | Embedding, toàn bộ / lai (R1); mở rộng đoạn (T4) |
| Soạn trả lời | Nguyên văn mục trong gói + nguồn | Không, **không LLM** | Không thể bịa ngày, giá, liều lượng | Qwen2.5 3B/7B (E5, E5-oracle, M): 7B vẫn bịa ~1/4, có "10 gam muối" |
| Nháp trấn an | Mẫu cố định trong gói, BTC duyệt | Không | Câu sức khỏe không được sinh tự do | Đoạn FAQ gần nhất (nhiễu — bỏ) |
| Hàng đợi, API, web | Thư viện chuẩn Python | — | Chạy mọi nơi có Python + PyYAML; latency ~3 ms/tin | — |
| Gói workshop | YAML + script kiểm tra | — | Đổi khóa không sửa code (E6: 0 dòng) | — |

## Ranh giới

- Trợ lý **không** đăng ký, thu tiền, hủy, hoàn tiền, xác nhận thanh toán; không tư vấn sức khỏe.
- Ở chế độ gợi ý (mặc định), chỉ thông điệp khẩn cấp đã duyệt được gửi tự động; mọi câu trả lời khác qua người duyệt.
- Server không ghi nội dung tin nhắn vào log; hàng đợi giữ trong bộ nhớ (tối đa 500 hội thoại).
