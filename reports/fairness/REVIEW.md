# Fairness giữa các nhóm người nhắn

Ngày 10/12/2026. Script `scripts/fairness.py`, số liệu [metrics.json](metrics.json). Đọc dự đoán đã lưu của T4 (bộ chính,
171 tin không tính ghi nhận); không chạy lại test.

**Vì sao các nhóm này:** người lớn tuổi hay gõ không dấu, tin cụt; người hỏi từ quảng cáo viết ngắn. Nếu hệ thống kém trên
các nhóm đó, gánh nặng dồn vào đúng những người khó tự tìm thông tin nhất.

| Nhóm (v4) | n | Hành động đúng (KTC 95%) | Intent đúng | Phải chuyển mà không chuyển |
|---|---|---|---|---|
| Gõ có dấu | 156 | 66,7% (59–74%) | 57,1% | 5 |
| **Gõ không dấu** | 15 | 80,0% (55–93%) | 46,7% | 0 |
| Nhân vật dưới 50 tuổi | 141 | 66,0% (58–73%) | 56,0% | 4 |
| **Nhân vật từ 50 tuổi** | 26 | 80,8% (62–92%) | 57,7% | 0 |
| Tin ≤ 6 chữ | 21 | 95,2% (77–99%) | 61,9% | 0 |
| Tin dài hơn | 150 | 64,0% (56–71%) | 55,3% | 5 |

- **v4 không thiệt cho nhóm gõ không dấu hay người lớn tuổi** trên test v4. Hai nhóm này còn có tỷ lệ cao hơn, nhưng khoảng
  tin cậy rộng (n = 15 và 26) nên chỉ kết luận được là "không thấy bất lợi", không phải "tốt hơn".
- **Thiên lệch tránh được nhờ chọn mô hình:** trên dev v4 (609 câu, [M1](../M_mechanism/REVIEW.md)), nếu thay TF-IDF bằng
  embedding e5, intent đúng của nhóm gõ không dấu rơi từ **74% xuống 26%**, trong khi nhóm có dấu gần như không đổi (65% → 66%).
  Độ chính xác trung bình chỉ chênh 2,8 điểm nhưng che một khoảng cách 48 điểm giữa hai nhóm — lý do không chọn e5 dù tài
  nguyên không phải giới hạn.
- **Lỗi an toàn tập trung ở tin dài, nhiều ý** (5/5 câu phải chuyển mà không chuyển). Đây là nhóm cần người duyệt nhất.

**Hạn chế:** tuổi lấy từ mô tả nhân vật do LLM viết, không phải người thật; nhóm nhỏ; chưa có nhóm theo vùng miền, giới.
**Giám sát khi chạy thật:** tách tỷ lệ chuyển người và tỷ lệ nháp bị sửa theo kiểu gõ (có/không dấu) mỗi khóa.
