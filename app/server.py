"""Web demo (chỉ dùng thư viện chuẩn + PyYAML).

python app/server.py --pack packs/thanh-loc-than-tam-2026-09/pack.yaml --port 8000
  http://localhost:8000/      giao diện học viên
  http://localhost:8000/btc   hàng đợi CSKH/người đồng hành (duyệt nháp, khẩn cấp lên đầu)
  http://localhost:8000/dev   giao diện kỹ thuật: intent, điểm, nguồn của từng câu

Mặc định dùng cấu hình v4 (EXPERIMENT_PLAN §T4) và chế độ gợi ý. Trang /btc không có đăng nhập: chỉ chạy trên localhost.
"""
import argparse
import json
import re
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from app.helpdesk import MODES, HelpDesk  # noqa: E402
from assistant.pipeline import CONFIG_V2, CONFIG_V3, CONFIG_V4, Assistant  # noqa: E402

MAX_LEN = 1000
BOT = None
DESK = None
PAGES = {"/": "hoc_vien.html", "/index.html": "hoc_vien.html", "/btc": "btc.html", "/dev": "index.html", "/bao-cao": "bao_cao.html"}
CHU_DE = [  # nút chủ đề cho học viên: gửi sẵn một câu, đi qua đúng luồng xử lý như tin tự gõ
    {"nhan": "Lịch học", "cau": "Lịch học 3 ngày như thế nào ạ?"},
    {"nhan": "Chuẩn bị & muối", "cau": "Em cần chuẩn bị những gì trước buổi đại thanh lọc?"},
    {"nhan": "Lỗi Zoom, link", "cau": "Em không vào được Zoom"},
    {"nhan": "Hỏi người đồng hành về sức khỏe", "cau": "Em muốn hỏi người đồng hành về tình trạng sức khỏe của em"},
]


def read_json(h):
    try:
        n = int(h.headers.get("Content-Length", 0))
        return json.loads(h.rfile.read(n) or b"{}")
    except (ValueError, json.JSONDecodeError):
        return None


def valid_text(msg):
    if not isinstance(msg, str) or not msg.strip():
        return "Tin nhắn trống"
    if len(msg) > MAX_LEN:
        return f"Tin nhắn dài quá {MAX_LEN} ký tự"
    return None


class Handler(BaseHTTPRequestHandler):
    def _send(self, code, body, ctype="application/json; charset=utf-8"):
        data = body if isinstance(body, bytes) else json.dumps(body, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        u = urlparse(self.path)
        if u.path in PAGES:
            return self._send(200, (ROOT / "app/static" / PAGES[u.path]).read_bytes(), "text/html; charset=utf-8")
        if u.path == "/health":
            meta = BOT.pack.get("meta", {})
            return self._send(200, {"status": "ok", "workshop": BOT.pack["gioi_thieu"]["ten"],
                                    "trang_thai_goi": meta.get("trang_thai"), "phien_ban_intent": meta.get("phien_ban_intent"),
                                    "che_do": DESK.mode if DESK else None})
        if u.path == "/api/welcome":
            return self._send(200, {"workshop": BOT.pack["gioi_thieu"]["ten"], "che_do": DESK.mode,
                                    "loi_chao": BOT.an_toan.get("tuyen_bo", ""), "chu_de": CHU_DE})
        m = re.fullmatch(r"/api/conversations/([\w-]+)", u.path)
        if m:
            x = (parse_qs(u.query).get("after") or ["0"])[0]
            after = int(x) if x.isdigit() else 0
            try:
                return self._send(200, {"tin": DESK.conversation(m.group(1), after)})
            except KeyError:
                return self._send(404, {"error": "Không có hội thoại"})
        if u.path == "/api/tickets":
            return self._send(200, {"thong_ke": DESK.stats(), "phieu": DESK.queue()})
        if u.path == "/api/bao-cao":
            ls = ROOT / "reports/khoa/lich_su.json"
            return self._send(200, {"khoa_hien_tai": DESK.report(),
                                    "lich_su": json.loads(ls.read_text(encoding="utf-8")) if ls.exists() else []})
        if u.path == "/api/intents":
            return self._send(200, {"intents": [{"id": k, "mo_ta": v.get("mo_ta", "")} for k, v in BOT.intents.items()]})
        if u.path == "/api/standard":
            return self._send(200, {"cau_tra_loi_chuan": DESK.standard_answers()})
        self._send(404, {"error": "not found"})

    def do_POST(self):
        u = urlparse(self.path)
        body = read_json(self)
        if body is None:
            return self._send(400, {"error": "JSON không hợp lệ"})
        if u.path == "/api/ask":  # API kỹ thuật, không qua hàng đợi
            err = valid_text(body.get("message", ""))
            if err:
                return self._send(422, {"error": err})
            r = BOT.ask(body["message"].strip())
            r["thuc_hien_hanh_dong"] = False  # trợ lý không tự hủy, hoàn tiền hay xác nhận thanh toán
            return self._send(200, r)
        if u.path == "/api/conversations":
            return self._send(201, {"hoi_thoai": DESK.new_conversation()})
        m = re.fullmatch(r"/api/conversations/([\w-]+)/messages", u.path)
        if m:
            err = valid_text(body.get("message", ""))
            if err:
                return self._send(422, {"error": err})
            try:
                t = DESK.receive(m.group(1), body["message"].strip())
            except KeyError:
                return self._send(404, {"error": "Không có hội thoại"})
            return self._send(201, {"phieu": t["id"], "nhom": t["nhom"]})
        m = re.fullmatch(r"/api/tickets/(T\d+)/(reply|close)", u.path)
        if m:
            try:
                if m.group(2) == "reply":
                    err = valid_text(body.get("text", ""))
                    if err:
                        return self._send(422, {"error": err})
                    intent = body.get("intent") or None
                    if intent is not None and intent not in BOT.intents:
                        return self._send(422, {"error": "intent không hợp lệ"})
                    return self._send(200, DESK.reply(m.group(1), body["text"], intent, bool(body.get("luu_chuan"))))
                return self._send(200, DESK.close(m.group(1)))
            except KeyError:
                return self._send(404, {"error": "Không có phiếu"})
            except ValueError as e:
                return self._send(409, {"error": str(e)})
        m = re.fullmatch(r"/api/standard/(\d+)/delete", u.path)
        if m:
            try:
                DESK.delete_standard(int(m.group(1)))
            except IndexError:
                return self._send(404, {"error": "Không có câu trả lời chuẩn"})
            return self._send(200, {"ok": True})
        self._send(404, {"error": "not found"})

    def log_message(self, *args):  # không ghi nội dung tin nhắn ra log
        pass


def setup(pack: str, opts: dict, mode: str = "goi_y", luu_phan_hoi: bool = False):
    global BOT, DESK
    BOT = Assistant(str(ROOT / pack), opts)
    wid = BOT.pack.get("meta", {}).get("workshop_id", "workshop")
    DESK = HelpDesk(BOT, mode, ROOT / "data/private/phan_hoi" / f"{wid}.jsonl" if luu_phan_hoi else None)


def main():
    from scripts.evaluate import parse_opts
    ap = argparse.ArgumentParser()
    ap.add_argument("--pack", default="packs/demo-ngu-ngon/pack.yaml")
    ap.add_argument("--port", type=int, default=8000)
    ap.add_argument("--host", default="127.0.0.1", help="0.0.0.0 khi chạy trong Docker")
    ap.add_argument("--config", default="v4", choices=["v1", "v2", "v3", "v4"], help="v1: T1; v2: chọn ở T2; v3: chọn ở T3; v4: chọn ở T4")
    ap.add_argument("--mode", default="goi_y", choices=MODES)
    ap.add_argument("--opt", action="append", help="ghi đè tùy chọn pipeline, VD --opt nguong_tin_cay=0.3")
    ap.add_argument("--khong-luu-phan-hoi", action="store_true", help="không ghi phản hồi của người duyệt ra data/private/phan_hoi/")
    a = ap.parse_args()
    if a.config == "v4" and not (ROOT / CONFIG_V4["train_extra"].split(",")[0]).exists():
        # v4 học thêm từ dữ liệu có nhãn không công khai; thiếu file thì ngưỡng của v4 không còn đúng thang điểm -> dùng v3
        print(f"Không có {CONFIG_V4['train_extra'].split(',')[0]} (dữ liệu riêng) -> dùng cấu hình v3.")
        a.config = "v3"
    opts = {"hoc_tu_phan_hoi": True, "chao_hoi": True, "nhap_ky_thuat": True,
            "mau_tra_loi": "Dạ, về {muc}: {noi_dung}\nAnh/chị cần thêm thông tin gì cứ nhắn em nhé.", **{"v1": {"skip_todo": True}, "v2": CONFIG_V2, "v3": CONFIG_V3, "v4": CONFIG_V4}[a.config], **parse_opts(a.opt)}
    setup(a.pack, opts, a.mode, luu_phan_hoi=not a.khong_luu_phan_hoi)
    print(f"Workshop Assistant ({a.config}, {a.mode}): http://{a.host}:{a.port}  ·  /btc  ·  /dev  (gói: {a.pack})")
    ThreadingHTTPServer((a.host, a.port), Handler).serve_forever()


if __name__ == "__main__":
    main()
