# Nhiều workshop, một bộ phân loại — kiểm tra chéo gói

Chạy bằng `python scripts/cross_workshop.py` (chỉ dùng dev, không chạm bộ test).

## Câu hỏi

Bộ phân loại học chung cho mọi workshop (13 loại câu dùng chung), còn câu trả lời lấy từ gói của khóa đang chạy.
Khi thêm workshop mới thì có gì hỏng? Đặc biệt: câu hỏi nội dung của workshop A gửi tới gói workshop B.

## Cách đo

144 câu `hoi_noi_dung` trong dev (viết cho Thanh Lọc Thân Tâm), chạy với v4 trên hai gói:
gói Thanh Lọc (gói đúng) và gói demo Ngủ ngon (gói khác — mọi đoạn được chọn đều sai ý).

## Kết quả

| | Gói Thanh Lọc | Gói Ngủ ngon (đều sai ý) |
|---|---|---|
| Có nháp | 143/144 | 143/144 |
| Còn nháp nếu chặn điểm đoạn < 0,15 | 126 | 93 |
| Còn nháp nếu chặn điểm đoạn < 0,20 | 64 | 38 |
| Còn nháp nếu đòi ≥1 cặp từ riêng có trong gói | 87 | 49 |

- **Câu trả lời không lẫn giữa các workshop**: số liệu chỉ lấy từ gói của khóa đang chạy, nên không bao giờ trả giá, lịch
  của Thanh Lọc cho khóa Ngủ ngon.
- **Nhưng nháp có thể sai ý**: câu "gói muối bao nhiêu tiền" gửi tới khóa Ngủ ngon vẫn được soạn nháp bằng một đoạn
  không liên quan, vì TF-IDF luôn tìm được đoạn "gần nhất".
- **Không có ngưỡng đơn giản nào tách được** "gói có câu trả lời" với "gói không có": điểm đoạn của hai gói chồng lấn.
  Chặn ở 0,20 thì mất 56% nháp đúng gói mà vẫn để lọt 26% nháp sai gói; tín hiệu cặp từ tốt hơn một chút nhưng vẫn mất
  40% nháp đúng gói.

## Quyết định

- **Không thêm ngưỡng** cho câu hỏi nội dung (đã thử, không tách được, sẽ chỉ làm mất nháp).
- **Câu hỏi nội dung không bao giờ tự gửi**, kể cả ở chế độ tự động: phiếu chờ người duyệt, học viên nhận lời "BTC sẽ trả
  lời sớm". Trên `/btc` nháp loại này có ghi chú "đoạn được chọn theo độ giống chữ, kiểm tra có đúng ý không".
  Thay đổi nằm ở lớp hàng đợi, không đổi quyết định của mô hình: chạy lại 216 câu test v4, 0 khác biệt so với kết quả T4.
- **Câu trả lời chuẩn gắn theo chương trình**, không theo đợt (`thanh-loc-than-tam-2026-09` → `thanh-loc-than-tam`):
  đợt sau của cùng chương trình dùng lại câu trả lời chuẩn; chương trình khác thì tách riêng.
- **Bộ phân loại vẫn học chung**: các loại câu dùng chung cho mọi workshop, thêm khóa là thêm dữ liệu. Mỗi câu học thêm gắn
  mã workshop để báo cáo cuối khóa tách độ chính xác theo từng workshop.

## Giới hạn

- Câu Thanh Lọc trên gói Thanh Lọc là câu đã dùng để học phân loại (điểm đoạn không phụ thuộc phân loại, nhưng tỉ lệ có
  nháp thì có). Gói Ngủ ngon là gói demo nhỏ, không phải workshop thật.
- Hướng có thể tách được tốt hơn: kiểm tra đoạn có trả lời câu hỏi hay không bằng mô hình hiểu nghĩa (cross-encoder),
  cần dữ liệu thật để đánh giá.
