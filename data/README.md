# Dữ liệu câu hỏi

| Thư mục | Nội dung | Lên Git |
|---|---|---|
| `private/` | Bộ câu hỏi đầy đủ (câu tự viết + câu thật đã ẩn danh), đáp án dựa trên tài liệu IH | Không |
| `public/` | Chỉ câu IH đã duyệt và cho phép công khai, xuất bằng script | Có |

Báo cáo tách riêng: kết quả trên bộ công khai (ai cũng chạy lại được) và trên bộ riêng của IH (không công khai).

## Trường dữ liệu

`id, cau_hoi, intent, intent_phu, hanh_dong, dap_an_chuan, nguon, nhom, bien_the, nguon_cau_hoi, tap, de_xuat_cong_khai, trang_thai_dap_an, ghi_chu`

- `hanh_dong`: tra_loi | tra_loi_va_chuyen_nguoi | chuyen_nguoi | khan_cap | tu_choi
- `nguon_cau_hoi`: tu_viet | that. **Câu tự viết chỉ được ở train/dev; test phải là câu thật.**
- `bien_the`: chuan | khong_dau | sai_chinh_ta | viet_tat | phu_dinh | nhieu_y
- `de_xuat_cong_khai`: đề xuất của người soạn; chỉ xuất khi `trang_thai_dap_an = ih_da_duyet`.

## Phiên bản

- v0 (29/11/2026): 99 câu tự viết, tập dev, workshop Thanh Lọc Thân Tâm. Sinh bằng `private/build_bank_v0.py`.
  Đáp án viết theo gói thông tin đã được BTC duyệt. Chưa có câu hỏi thật.

## Lệnh

```
python data/private/build_bank_v0.py
python scripts/check_question_bank.py data/private/question_bank_v0.jsonl
python scripts/check_question_bank.py data/private/question_bank_v0.jsonl --export data/public/demo_questions.jsonl
```
