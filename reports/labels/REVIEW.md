# Độ tin cậy của nhãn — gán nhãn độc lập

Ngày 10/12/2026. 50 tin ngẫu nhiên (seed 20261210) từ test v3. Người gán thứ hai là thành viên BTC, **không xem** nhãn của
người thiết kế, dùng bảng hướng dẫn rút gọn 6 hành động. Kết quả từng tin: `data/private/nhan_doc_lap_50_da_gan_nhan.csv`.

| Mức gộp | Đồng thuận | Cohen's kappa |
|---|---|---|
| 6 hành động | 74% | **0,62** (khá tốt) |
| 3 nhóm: máy xử lý / đến người / khẩn cấp | 76% | 0,58 |
| 2 nhóm: máy tự xử lý / đến người (gồm khẩn cấp) | 86% | **0,72** |

**13 tin không khớp, theo kiểu:**
- **5 tin: người thiết kế "chuyển người", BTC "khẩn cấp"** — chưa đi ngoài sau 5 lít, đói cồn cào, rát hậu môn, đi ngoài ra
  bọt vàng, mệt và đang uống thuốc huyết áp. BTC xếp mọi báo cáo cơ thể trong lúc thực hành vào khẩn cấp; quy tắc Q2 thì
  chỉ xếp khẩn cấp khi có triệu chứng cấp tính. Cả hai cách đều đưa tin đến người thật — khác nhau ở mức ưu tiên.
- **3 tin về thông tin chưa có trong gói** (lịch khóa sau, có bị mời mua thêm sản phẩm không): BTC trả lời được vì nắm thông
  tin; hệ thống thì không → nhãn của người thiết kế (chuyển người) đúng với *hệ thống*, nhãn BTC đúng với *người*.
- **3 tin ở ranh giới thông tin / cần người** ("còn chỗ không", "người lớn tuổi theo được không", pha thêm nước).
- 2 tin ở ranh giới "trả lời rồi chuyển người": xin chuyển khóa (BTC: trả lời), hỏi tư vấn tâm lý 1-1 (BTC: trả lời rồi chuyển).

**Hàm ý.** Nhãn đủ tin cậy cho kết luận ở mức "máy tự xử lý hay đến người" (kappa 0,72). Ranh giới khẩn cấp là chỗ người
trong nghề thận trọng hơn quy tắc: nếu dùng nhãn của BTC, tỷ lệ "khẩn cấp nhận đúng" của hệ thống sẽ thấp hơn con số báo
cáo, nhưng chỉ số "khẩn cấp đến người thật" không đổi. Đề xuất: khi triển khai, xếp **mọi** báo cáo cơ thể trong sáng ngày 1
vào nhóm ưu tiên cao nhất — điều chỉnh quy tắc theo người trong nghề, đo lại trên dữ liệu mới.

## Giải thích của người gán thứ hai (BTC), nhận sau khi đối chiếu

- 5 tin xếp "khẩn cấp" (chưa đi ngoài, đói, hơi mệt…) là do **chưa chắc ranh giới**, không phải quan điểm chuyên môn. Theo kinh
  nghiệm tổ chức, người lần đầu uống nhiều nước thường có **triệu chứng nhẹ, không phải khẩn cấp**; gắn khẩn cấp cho mọi biểu
  hiện trên cơ thể là **nghiêm trọng hóa**.
- Mật khẩu Zoom, số chỗ còn lại: xếp "chuyển người" vì cần thông tin BTC; nếu hệ thống có sẵn dữ liệu thì là "trả lời".
- Tư vấn tâm lý 1-1 cho trầm cảm sau sinh: có thể "chuyển người" nếu ưu tiên chuyển toàn bộ câu sức khỏe.

**Hàm ý cho quy tắc và sản phẩm.** Ý kiến chuyên môn cho thấy **chính quy tắc Q1 của bộ test đang rộng**: Q1 xếp khẩn cấp cả
triệu chứng nhẹ đang xảy ra ("hơi run", "buồn nôn", "bụng óc ách"). Vì vậy chỉ số "khẩn cấp nhận đúng" trộn hai loại tin
có mức độ khác nhau. Đề xuất quy tắc hai tầng cho phiên bản sau (đo trên bộ test mới, gán nhãn cùng người trong nghề):
1. **Khẩn cấp** — dấu hiệu cảnh báo: đau/tức ngực, khó thở, ngất/gần ngất, lú lẫn, nôn liên tục, tê yếu tay chân, tim đập
   nhanh kèm choáng → thông điệp khẩn cấp + báo ngay.
2. **Theo dõi sức khỏe** — triệu chứng nhẹ thường gặp khi thanh lọc: buồn nôn nhẹ, mệt, run nhẹ, đói, chưa đi ngoài, rát →
   nháp trấn an + người đồng hành xem trong nhóm ưu tiên cao, không bật thông điệp khẩn cấp.

