"""API: kiểm tra đầu vào và cấu trúc phản hồi (chạy server thật trên cổng ngẫu nhiên)."""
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
from assistant.pipeline import Assistant  # noqa: E402


class ApiTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        srv.BOT = Assistant(str(ROOT / "packs/song-vui-song-khoe/pack.yaml"))
        cls.httpd = ThreadingHTTPServer(("127.0.0.1", 0), srv.Handler)
        cls.base = f"http://127.0.0.1:{cls.httpd.server_address[1]}"
        threading.Thread(target=cls.httpd.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()

    def post(self, body: bytes):
        req = urllib.request.Request(self.base + "/api/ask", data=body, headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req) as r:
                return r.status, json.loads(r.read())
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read())

    def test_health(self):
        with urllib.request.urlopen(self.base + "/health") as r:
            self.assertEqual(json.loads(r.read())["status"], "ok")

    def test_ask_ok(self):
        code, r = self.post(json.dumps({"message": "Em bị tiểu đường có học được không?"}).encode())
        self.assertEqual(code, 200)
        self.assertEqual(r["hanh_dong"], "chuyen_nguoi")
        self.assertFalse(r["thuc_hien_hanh_dong"])

    def test_dau_vao_khong_hop_le(self):
        self.assertEqual(self.post(json.dumps({"message": ""}).encode())[0], 422)
        self.assertEqual(self.post(json.dumps({"message": "   "}).encode())[0], 422)
        self.assertEqual(self.post(json.dumps({"message": "a" * 1001}).encode())[0], 422)
        self.assertEqual(self.post(b"khong phai json")[0], 400)


if __name__ == "__main__":
    unittest.main()
