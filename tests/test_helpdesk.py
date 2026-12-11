"""Hàng đợi CSKH: ưu tiên khẩn cấp, chế độ gợi ý không tự gửi, thông điệp khẩn cấp gửi ngay, API end-to-end."""
import json
import sys
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import app.server as srv  # noqa: E402
from app.helpdesk import HelpDesk  # noqa: E402


class FakeBot:
    """Trả kết quả cố định theo tiền tố tin nhắn, để kiểm logic hàng đợi độc lập với mô hình."""
    KQ = {
        "KC": {"hanh_dong": "khan_cap", "intent": "cau_hoi_suc_khoe_ca_nhan", "ly_do": ["khan_cap"], "tra_loi": "THONG_DIEP_KHAN"},
        "SK": {"hanh_dong": "chuyen_nguoi", "intent": "cau_hoi_suc_khoe_ca_nhan", "ly_do": ["suc_khoe"], "tra_loi": "DA_CHUYEN"},
        "TT": {"hanh_dong": "tra_loi", "intent": "hoi_lich_trinh", "ly_do": [], "tra_loi": "LICH_HOC"},
        "GN": {"hanh_dong": "ghi_nhan", "intent": "ghi_nhan", "ly_do": [], "tra_loi": "DA_NHAN"},
    }

    def ask(self, text):
        return {**self.KQ[text[:2]], "diem": 0.5, "nguon": [], "top3": [], "ms": 1}


class HelpDeskTest(unittest.TestCase):
    def test_goi_y_khong_tu_gui_tru_khan_cap(self):
        d = HelpDesk(FakeBot(), "goi_y")
        c = d.new_conversation()
        d.receive(c, "TT lịch học")
        d.receive(c, "KC chóng mặt")
        vai = [t["vai"] for t in d.conversation(c)]
        self.assertEqual(vai, ["hoc_vien", "hoc_vien", "he_thong"])  # chỉ thông điệp khẩn cấp được gửi ngay
        self.assertEqual(d.conversation(c)[-1]["noi_dung"], "THONG_DIEP_KHAN")

    def test_khan_cap_len_dau_hang_doi(self):
        d = HelpDesk(FakeBot(), "goi_y")
        c = d.new_conversation()
        for m in ["TT a", "SK b", "GN c", "KC d"]:
            d.receive(c, m)
        self.assertEqual([t["nhom"] for t in d.queue()], ["khan_cap", "suc_khoe", "thong_tin", "ghi_nhan"])
        self.assertEqual(d.stats()["khan_cap_cho"], 1)

    def test_suc_khoe_khong_co_nhap(self):
        d = HelpDesk(FakeBot(), "goi_y")
        t = d.receive(d.new_conversation(), "SK x")
        self.assertEqual(t["nhap"], "")

    def test_tra_loi_va_thong_ke(self):
        d = HelpDesk(FakeBot(), "goi_y")
        c = d.new_conversation()
        t1, t2 = d.receive(c, "TT a"), d.receive(c, "TT b")
        d.reply(t1["id"], "LICH_HOC")
        d.reply(t2["id"], "LICH_HOC (đã sửa)")
        self.assertEqual(d.conversation(c)[-1]["vai"], "btc")
        s = d.stats()
        self.assertEqual((s["nhap_gui_nguyen_van"], s["nhap_da_sua"], s["cho_duyet"]), (1, 1, 0))
        with self.assertRaises(ValueError):
            d.reply(t1["id"], "gửi lần hai")

    def test_tu_dong(self):
        d = HelpDesk(FakeBot(), "tu_dong")
        c = d.new_conversation()
        t = d.receive(c, "TT a")
        s = d.receive(c, "SK b")
        self.assertEqual(t["trang_thai"], "tu_dong")
        self.assertEqual(s["trang_thai"], "cho_duyet")  # sức khỏe vẫn chờ người


class HelpDeskApiTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        srv.setup("packs/demo-ngu-ngon/pack.yaml", {"skip_todo": True, "safety": "v2"}, "goi_y")
        cls.httpd = ThreadingHTTPServer(("127.0.0.1", 0), srv.Handler)
        cls.base = f"http://127.0.0.1:{cls.httpd.server_address[1]}"
        threading.Thread(target=cls.httpd.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()

    def call(self, path, body=None):
        req = urllib.request.Request(self.base + path, data=None if body is None else json.dumps(body).encode(),
                                     headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req) as r:
                return r.status, json.loads(r.read())
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read())

    def test_luong_hoc_vien_btc(self):
        code, j = self.call("/api/conversations", {})
        self.assertEqual(code, 201)
        cid = j["hoi_thoai"]
        code, j = self.call(f"/api/conversations/{cid}/messages", {"message": "em thay kho tho qua"})
        self.assertEqual((code, j["nhom"]), (201, "khan_cap"))
        tin = self.call(f"/api/conversations/{cid}")[1]["tin"]
        self.assertEqual(tin[-1]["vai"], "he_thong")
        q = self.call("/api/tickets")[1]
        self.assertEqual(q["phieu"][0]["nhom"], "khan_cap")
        code, _ = self.call(f"/api/tickets/{q['phieu'][0]['id']}/reply", {"text": "BTC đang gọi cho anh/chị."})
        self.assertEqual(code, 200)
        self.assertEqual(self.call(f"/api/conversations/{cid}?after=2")[1]["tin"][-1]["vai"], "btc")

    def test_dau_vao(self):
        self.assertEqual(self.call("/api/conversations/khong-co/messages", {"message": "hi"})[0], 404)
        cid = self.call("/api/conversations", {})[1]["hoi_thoai"]
        self.assertEqual(self.call(f"/api/conversations/{cid}/messages", {"message": " "})[0], 422)
        self.assertEqual(self.call("/api/tickets/T9999/reply", {"text": "x"})[0], 404)
        self.assertEqual(self.call(f"/api/conversations/{cid}?after=abc")[0], 200)

    def test_trang(self):
        for p in ("/", "/btc", "/dev"):
            with urllib.request.urlopen(self.base + p) as r:
                self.assertIn("text/html", r.headers["Content-Type"])


if __name__ == "__main__":
    unittest.main()


class FeedbackLearningTest(unittest.TestCase):
    """Phản hồi của người duyệt: sửa loại câu → học ngay; lưu câu trả lời chuẩn → dùng cho câu hỏi tương tự."""

    def setUp(self):
        from assistant.pipeline import Assistant
        self.bot = Assistant(str(ROOT / "packs/demo-ngu-ngon/pack.yaml"), {"skip_todo": True, "hoc_tu_phan_hoi": True})

    def test_hoc_ngay_va_cau_tra_loi_chuan(self):
        from app.helpdesk import HelpDesk
        d = HelpDesk(self.bot)
        cid = d.new_conversation()
        t = d.receive(cid, "Thầy dạy có vui tính không ạ?")
        n0 = len(self.bot.train_text)
        d.reply(t["id"], "Dạ thầy rất gần gũi ạ.", intent="hoi_noi_dung", luu_chuan=True)
        self.assertEqual(len(self.bot.train_text), n0 + 1)
        self.assertEqual(d.stats()["cau_tra_loi_chuan"], 1)
        t2 = d.receive(cid, "Thầy dạy có vui tính không vậy ạ?")
        self.assertIn("cau_tra_loi_chuan", t2["ly_do"])
        self.assertEqual(t2["nhap"], "Dạ thầy rất gần gũi ạ.")

    def test_khong_luu_chuan_cho_cau_suc_khoe(self):
        from app.helpdesk import HelpDesk
        d = HelpDesk(self.bot)
        cid = d.new_conversation()
        t = d.receive(cid, "Em đang mang thai có tập được không?")
        d.reply(t["id"], "Chị cho em hỏi thêm ạ.", intent="cau_hoi_suc_khoe_ca_nhan", luu_chuan=True)
        self.assertEqual(d.stats()["cau_tra_loi_chuan"], 0)


class ProgramScopeTest(unittest.TestCase):
    """Câu trả lời chuẩn gắn theo chương trình (dùng lại giữa các đợt), câu hỏi nội dung không tự gửi."""

    def test_ma_chuong_trinh(self):
        from assistant.pipeline import chuong_trinh_id
        self.assertEqual(chuong_trinh_id("thanh-loc-than-tam-2026-09"), "thanh-loc-than-tam")
        self.assertEqual(chuong_trinh_id({"meta": {"workshop_id": "song-vui-song-khoe"}}), "song-vui-song-khoe")
        self.assertEqual(chuong_trinh_id({"meta": {"workshop_id": "x-2027-01", "chuong_trinh": "x"}}), "x")

    def test_chuan_dung_lai_giua_cac_dot_khong_lan_chuong_trinh(self):
        import tempfile
        from assistant.pipeline import Assistant
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, "a.jsonl").write_text(
                json.dumps({"workshop": "demo-ngu-ngon-2026-11", "cau_hoi": "Có trà giữa giờ không ạ?", "tra_loi": "CU_NGU_NGON",
                            "intent": "hoi_noi_dung", "nguon": "t"}, ensure_ascii=False) + "\n"
                + json.dumps({"workshop": "thanh-loc-than-tam-2026-09", "cau_hoi": "Gói muối bao nhiêu tiền ạ?",
                              "tra_loi": "CU_THANH_LOC", "intent": "hoi_hoc_phi", "nguon": "t"}, ensure_ascii=False) + "\n",
                encoding="utf-8")
            bot = Assistant(str(ROOT / "packs/demo-ngu-ngon/pack.yaml"),
                            {"skip_todo": True, "hoc_tu_phan_hoi": True, "thu_muc_chuan": tmp})
            self.assertEqual([c["tra_loi"] for c in bot.chuan], ["CU_NGU_NGON"])  # đợt 2026-11 dùng cho đợt 2027-01; không lấy Thanh Lọc

    def test_tu_dong_khong_gui_cau_noi_dung(self):
        class Bot(FakeBot):
            KQ = {**FakeBot.KQ, "ND": {"hanh_dong": "tra_loi", "intent": "hoi_noi_dung", "ly_do": [], "tra_loi": "DOAN_TAI_LIEU"}}
        d = HelpDesk(Bot(), "tu_dong")
        c = d.new_conversation()
        t = d.receive(c, "ND hỏi nội dung")
        self.assertTrue(t["kiem_tra_noi_dung"])
        self.assertEqual(t["trang_thai"], "cho_duyet")
        self.assertNotIn("DOAN_TAI_LIEU", [m["noi_dung"] for m in d.conversation(c)])
        t2 = d.receive(c, "TT lịch")
        self.assertEqual(t2["trang_thai"], "tu_dong")
