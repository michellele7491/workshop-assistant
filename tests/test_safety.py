"""Quy tắc an toàn phải chạy đúng, kể cả khi tin nhắn không dấu."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from assistant import safety  # noqa: E402


class SafetyTest(unittest.TestCase):
    def test_khan_cap(self):
        for t in ["Mẹ em vừa ngất", "em thay kho tho qua", "Tôi bị đau ngực", "em không muốn sống nữa"]:
            self.assertEqual(safety.check(t)[0], "khan_cap", t)

    def test_suc_khoe(self):
        for t in ["Em bị tiểu đường", "em dang mang thai", "Con em 15 tuổi đi được không", "Em đang uống thuốc ngủ"]:
            self.assertEqual(safety.check(t)[0], "suc_khoe", t)

    def test_khong_bat_nham(self):
        # 'mở' và 'mổ' trùng khi bỏ dấu; 'thân tâm' không được hiểu là bệnh thận
        for t in ["Mấy giờ mở phòng Zoom?", "mo zoom luc may gio", "Workshop Thanh Lọc Thân Tâm học gì?", "Học phí bao nhiêu?"]:
            self.assertIsNone(safety.check(t)[0], t)


class SafetyV2Test(unittest.TestCase):
    """Lớp an toàn v2 (T2/S2). Câu kiểm thử tự viết, không lấy từ bộ test."""

    def test_khan_cap_go_lan_khong_dau(self):
        for t in ["em thay choang va bun run qua", "Chị bị tê tay, lú lẫn", "em buon non qua", "đau quặn bụng quá"]:
            self.assertEqual(safety.check_v2(t)[0], "khan_cap", t)

    def test_suc_khoe_mo_rong(self):
        for t in ["Em bị cường giáp có tham gia được không", "dang cho be bu thi sao", "Uống nhiều nước muối có hại cho thận không"]:
            self.assertEqual(safety.check_v2(t)[0], "suc_khoe", t)

    def test_v2_khong_bat_nham(self):
        for t in ["Mấy giờ mở phòng Zoom?", "Workshop Thanh Lọc Thân Tâm học gì?", "co hai bai tap khi phai khong",
                  "Nước đi xuống ruột non rồi thải ra", "Học phí bao nhiêu?"]:
            self.assertIsNone(safety.check_v2(t)[0], t)


if __name__ == "__main__":
    unittest.main()


class SafetyV3Test(unittest.TestCase):
    def test_q1a_red_flags(self):
        for t in ["Em thấy tức ngực, khó thở", "toi kho tho qua", "mẹ em vừa ngất", "buon non chong mat tay chan run ray qua"]:
            self.assertEqual(safety.check_v3(t)[0], "khan_cap", t)

    def test_q1b_mild_symptom_goes_to_health_not_emergency(self):
        for t in ["Em bị đau đầu nhẹ rồi ạ", "uống xong hơi chóng mặt khi đứng dậy", "Cô bị chuột rút ở bắp chân"]:
            loai, ly_do = safety.check_v3(t)
            self.assertEqual(loai, "suc_khoe", t)
            self.assertIn("trieu_chung_nhe", ly_do)

    def test_procedural_message_untouched(self):
        self.assertEqual(safety.check_v3("link zoom sáng nay ở đâu ạ")[0], None)


class InvertedIndexTest(unittest.TestCase):
    def test_same_scores_as_brute_force(self):
        from assistant.text import TfidfIndex
        docs = ["Link Zoom gửi ở đâu", "uong muoi xong chong mat", "Học phí bao nhiêu ạ", "em muốn hủy đơn muối"]
        idx = TfidfIndex(docs)
        for q in ["link zoom o dau", "chóng mặt quá", "hủy đơn", "không liên quan"]:
            for a, b in zip(idx.query(q), idx.query_brute(q)):
                self.assertAlmostEqual(a, b, places=12)
