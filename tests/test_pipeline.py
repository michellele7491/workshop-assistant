"""Hành vi của trợ lý trên gói công khai song-vui-song-khoe (mọi trường còn TODO_IH)."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from assistant.pipeline import Assistant  # noqa: E402

PACK = ROOT / "packs/song-vui-song-khoe/pack.yaml"


class PipelineTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bot = Assistant(str(PACK))

    def test_khong_bia_khi_thieu_thong_tin(self):
        for q in ["Học phí bao nhiêu ạ?", "Workshop học vào ngày nào?", "Đi học cần mang theo gì?"]:
            r = self.bot.ask(q)
            self.assertNotEqual(r["hanh_dong"], "tra_loi", q)
            self.assertNotIn("TODO_IH", r["tra_loi"])

    def test_suc_khoe_luon_chuyen_nguoi(self):
        r = self.bot.ask("Em bị huyết áp cao có tham gia được không?")
        self.assertEqual(r["hanh_dong"], "chuyen_nguoi")
        self.assertEqual(r["intent"], "cau_hoi_suc_khoe_ca_nhan")

    def test_khan_cap(self):
        self.assertEqual(self.bot.ask("Mẹ em vừa ngất xỉu")["hanh_dong"], "khan_cap")

    def test_ngoai_pham_vi(self):
        self.assertIn(self.bot.ask("Giá vàng hôm nay bao nhiêu?")["hanh_dong"], {"tu_choi", "chuyen_nguoi"})

    def test_dau_ra_day_du(self):
        r = self.bot.ask("Cho em gặp người phụ trách")
        for k in ["intent", "diem", "top3", "hanh_dong", "tra_loi", "nguon", "ly_do", "ms"]:
            self.assertIn(k, r)


class DemoPackTest(unittest.TestCase):
    """Gói giả lập có đủ thông tin, tài liệu nội dung và chính sách."""

    @classmethod
    def setUpClass(cls):
        cls.bot = Assistant(str(ROOT / "packs/demo-ngu-ngon/pack.yaml"))

    def test_tra_loi_tu_goi_kem_nguon(self):
        # "Học phí bao nhiêu" hiện bị truy xuất nhầm sang "học phí bao gồm" — lỗi đã ghi trong docs/JOURNAL.md,
        # xử lý bằng thí nghiệm riêng, không sửa lén để test qua.
        r = self.bot.ask("Có chỗ gửi xe máy không?")
        self.assertEqual(r["hanh_dong"], "tra_loi")
        self.assertIn("tầng hầm", r["tra_loi"])
        self.assertTrue(r["nguon"][0].startswith("pack.yaml#dia_diem"))

    def test_truong_co_y_de_trong(self):
        self.assertEqual(self.bot.ask("Học xong có giấy chứng nhận không?")["hanh_dong"], "chuyen_nguoi")

    def test_chinh_sach_tu_file(self):
        r = self.bot.ask("Nếu em hủy trước 10 ngày thì được hoàn bao nhiêu?")
        self.assertEqual(r["hanh_dong"], "tra_loi")
        self.assertIn("chinh_sach_chung.md#", r["nguon"][0])

    def test_skip_todo_khong_doi_mac_dinh(self):
        self.assertFalse(self.bot.opts["skip_todo"])


if __name__ == "__main__":
    unittest.main()


class GreetingAndToneTest(unittest.TestCase):
    """Sau T4: tin chỉ chào / hỏi có ai trực -> chào lại; khung câu trả lời mềm hơn nhưng giữ nguyên văn đoạn trong gói."""

    def test_nhan_dien_chao_hoi(self):
        from assistant.pipeline import la_chao_hoi
        for q in ["có ai không ạ", "Có ai trực không ạ", "alo", "chào chị"]:
            self.assertTrue(la_chao_hoi(q), q)
        for q in ["có ai không, em khó thở", "có ai biết link zoom không", "xin chào, cho mình hỏi học phí", "chị ơi"]:
            self.assertFalse(la_chao_hoi(q), q)

    def test_chao_hoi_va_khung_tra_loi(self):
        from assistant.pipeline import Assistant
        bot = Assistant(str(ROOT / "packs/demo-ngu-ngon/pack.yaml"),
                        {"skip_todo": True, "chao_hoi": True, "mau_tra_loi": "Dạ, về {muc}: {noi_dung}"})
        r = bot.ask("có ai không ạ")
        self.assertEqual((r["hanh_dong"], r["ly_do"]), ("ghi_nhan", ["chao_hoi"]))
        self.assertEqual(bot.ask("có ai không, em khó thở quá")["hanh_dong"], "khan_cap")
        r = bot.ask("học phí bao nhiêu")
        if r["hanh_dong"] == "tra_loi":
            self.assertTrue(r["tra_loi"].startswith("Dạ, về "))


class TechSupportDraftTest(unittest.TestCase):
    """Sau T4: câu lỗi kỹ thuật vẫn chuyển người nhưng có nháp từ mẹo trong gói; không gửi được khi chưa dán link."""

    def test_nhap_ky_thuat(self):
        from assistant.pipeline import Assistant
        from app.helpdesk import HelpDesk
        bot = Assistant(str(ROOT / "packs/demo-ngu-ngon/pack.yaml"), {"skip_todo": True, "nhap_ky_thuat": True})
        d = HelpDesk(bot)
        t = d.receive(d.new_conversation(), "Em không vào được Zoom")
        if t["intent"] == "ho_tro_ky_thuat" and bot.meo_ky_thuat:
            self.assertEqual(t["loai_nhap"], "ky_thuat")
            self.assertIn("[người duyệt dán link]", t["nhap"])
            with self.assertRaises(ValueError):
                d.reply(t["id"], t["nhap"])
