# Kiểm định thống kê các so sánh cặp

Ngày 10/12/2026. Script `scripts/stats_compare.py` (đọc dự đoán đã lưu, không chạy lại hệ thống). Số liệu: [stats.json](stats.json).
McNemar chính xác hai phía cho so sánh cặp trên cùng tin; KTC 95% Wilson cho tỷ lệ; bootstrap theo tin (2000 lần) cho hiệu số.

| So sánh | Chỉ số | Trước | Sau | p (McNemar) | KTC 95% của hiệu số | Kết luận |
|---|---|---|---|---|---|---|
| v1 → v2, test v2 (104) | Phải chuyển nhưng không chuyển | 19 | 4 | **0,00006** | −21,2 đến −7,7 điểm % | Giảm **có ý nghĩa** |
| | Hành động đúng | 64 | 58 | 0,43 | −17,3 đến +5,8 | Không khác biệt có ý nghĩa |
| | Câu thông tin được trả lời | 33/48 | 11/48 | < 0,001 | | Giảm có ý nghĩa — cái giá của an toàn |
| v2 → v3, test v3 (253) | Phải chuyển nhưng không chuyển | 10 | 3 | **0,039** | −5,1 đến −0,8 | Giảm có ý nghĩa (sát ngưỡng 0,05) |
| | Hành động đúng | 137 | 151 | **0,020** | +1,2 đến +9,5 | Tăng có ý nghĩa |
| | Câu thông tin có nháp | 20/108 | 57/108 | < 0,001 | | Tăng có ý nghĩa (*có* nháp, không phải nháp *đúng* — xem E5) |
| | Khẩn cấp nhận đúng | 21/37 | 21/37 | — | KTC của v3: 41–71% | Không đổi; độ bất định còn rộng |

**Đọc kết quả:** mỗi bước cải tiến chính có ý nghĩa thống kê ở đúng chỉ số nó nhắm tới (v2: an toàn; v3: an toàn + hữu ích).
Tỷ lệ nhận đúng khẩn cấp vẫn có khoảng tin cậy rộng dù đã có 37 ca — cần dữ liệu thật để thu hẹp.
Giới hạn: các tin trong cùng bộ không hoàn toàn độc lập (cùng một LLM, cùng nhân vật), nên p thực tế có thể lớn hơn.
