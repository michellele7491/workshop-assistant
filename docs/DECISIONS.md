# Sổ quyết định

Mỗi quyết định: bối cảnh, phương án đã cân nhắc, lý do, bằng chứng. Dùng để trả lời câu hỏi "vì sao em chọn…".

| # | Ngày | Quyết định | Phương án khác | Lý do / bằng chứng |
|---|---|---|---|---|
| D1 | 27/11 | Đề tài: trợ lý workshop IH | CSKH cửa hàng mô phỏng; phân tích nhu cầu khách hàng | Đề ưu tiên vấn đề thật và người dùng thật; hướng phân tích nhu cầu nhạy cảm, khó định nghĩa đúng/sai |
| D2 | 29/11 | Thiết kế "gói workshop" (YAML) + phần dùng chung | Mỗi workshop một hệ thống riêng | Workshop 3 ngày lặp lại, câu hỏi thủ tục giống nhau; chứng minh ở E6 (0 dòng code đổi) |
| D3 | 29/11 | Trường có cấu trúc (ngày, giá, địa điểm) trả nguyên văn, **không qua LLM** | Để LLM trả lời mọi thứ | Sai ngày/giá gây hại trực tiếp; nguyên văn + nguồn kiểm được, không thể bịa |
| D4 | 29/11 | Quy tắc an toàn chạy **trước** mô hình | Chỉ dựa vào bộ phân loại | Bỏ sót ca khẩn cấp đắt hơn mọi lỗi khác; E1 cho thấy không có lớp này thì 0/5 khẩn cấp |
| D5 | 29/11 | TF-IDF tự cài, không thư viện ngoài cho baseline | scikit-learn; mô hình lớn ngay từ đầu | 50 câu train; máy phát triển không cài được thư viện; cần baseline giải thích được |
| D6 | 02/12 | Bổ sung embedding (E3/E4) và LLM sinh câu (E5) | Giữ hệ thống chỉ TF-IDF | Yêu cầu kỹ thuật chỉ đạt ~54%: thiếu thí nghiệm, tối ưu, mảng LLM/RAG |
| D7 | 02/12 | Ghi kế hoạch thí nghiệm trước khi chạy; dev chọn phương án, test chạy một lần | Thử nhiều cấu hình rồi chọn cái tốt nhất | Tránh chỉnh theo kết quả; số liệu báo cáo đáng tin |
| D8 | 02/12 | Câu tự viết chỉ ở train/dev; test = câu hỏi thật | Dùng câu tự viết làm test | Câu và quy tắc cùng một người viết → kết quả lạc quan (E6 đã chứng minh) |
| D9 | 02/12 | Gói demo giả lập + bộ câu công khai | Chỉ dùng dữ liệu thật | Repo phải chạy lại được nhưng không được công khai dữ liệu tổ chức |
| D10 | 02/12 | Giữ E2 dù có tác dụng phụ; thêm chỉ số chặn cho thí nghiệm sau | Đổi quy tắc chấp nhận để loại E2 | Đổi quy tắc sau khi thấy kết quả là chỉnh theo kết quả |
| D11 | 02/12 | Không sửa nhãn truy xuất để test qua | Sửa nhanh nhãn "học phí" | Mọi thay đổi hành vi đi qua thí nghiệm có ghi chép |
| D12 | 02/12 | LLM chỉ cho câu hỏi nội dung, buộc trích dẫn hoặc trả `KHONG_CO_THONG_TIN` | LLM cho mọi câu | Giới hạn phạm vi rủi ro bịa; đo được từ chối đúng |
