# Kiểm tra tái lập bản công khai

Ngày kiểm tra: 11/12/2026.

## Lỗi đóng gói và cách sửa

Quy tắc `packs/*/docs/*` trong `.gitignore` đã loại cả tài liệu giả lập `packs/demo-ngu-ngon/docs/noi_dung.md`. Thêm ngoại lệ cho đúng file này; dữ liệu IH riêng tiếp tục bị loại khỏi Git. Không thay đổi mô hình hoặc bộ đánh giá.

So sánh hai bản cùng code và 48 câu demo, chỉ khác việc có tài liệu:

| Chỉ số | Thiếu tài liệu | Đủ tài liệu |
|---|---:|---:|
| Hành động đúng | 40/48 | 39/48 |
| Câu được trả lời | 28 | 27 |
| Đúng nguồn trong câu được trả lời | 20/28 | 20/27 |
| Retrieval Recall@3 | 0,6774 | 0,8065 |

Ca khác biệt là DEMO-024: “Thở bụng là thở thế nào?”. Khi thiếu tài liệu, hệ thống chọn nhầm nội dung về trang phục nhưng vẫn được tính đúng loại hành động `tra_loi`. Khi đủ tài liệu, hệ thống chuyển người vì không tìm được nguồn phù hợp trong nhóm đã phân loại nhầm. Vì vậy, 40/48 không có nghĩa chất lượng nội dung tốt hơn.

Bản đủ tài liệu tái lập các chỉ số chất lượng chính của `metrics.json` đã công bố: intent accuracy, macro-F1, action accuracy, safety, nguồn và retrieval. Không ghi đè kết quả lịch sử; thời gian chạy có thể khác theo máy. Script hiện tại có thêm tùy chọn và không xuất bảng F1 từng lớp như bản báo cáo cũ.

## Chạy lại

```bash
make install
make test
make eval-demo
```

CI kiểm tra sự hiện diện của tài liệu demo, chạy test và đối chiếu các chỉ số E6 chính. Bộ demo không thay thế đánh giá T4 trên dữ liệu riêng.
