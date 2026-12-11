"""Hàng đợi hỗ trợ cho demo: học viên nhắn tin, trợ lý phân loại và soạn nháp, CSKH/người đồng hành duyệt trước khi gửi.

Hai chế độ:
- ``goi_y`` (mặc định, khuyến nghị theo T2): mọi câu trả lời là bản nháp chờ người duyệt. Ngoại lệ duy nhất là tin
  khẩn cấp: thông điệp khẩn cấp đã duyệt được gửi ngay cho học viên, đồng thời phiếu được đẩy lên đầu hàng đợi.
- ``tu_dong``: câu trả lời được/ghi nhận/từ chối gửi thẳng; câu cần người và khẩn cấp vào hàng đợi như trên.

Hàng đợi và hội thoại chỉ nằm trong bộ nhớ của tiến trình. Riêng phản hồi của người duyệt (câu hỏi, loại câu máy đoán, loại
câu đúng, câu trả lời chuẩn được lưu) được ghi vào ``log_phan_hoi`` (mặc định data/private/phan_hoi/<workshop>.jsonl, ngoài
Git) để học lại sau mỗi khóa; không ghi mã hội thoại hay thông tin người nhắn.
"""
from __future__ import annotations

import json
import secrets
import threading
import time

from assistant.pipeline import chuong_trinh_id

MAX_TICKETS = 500
MODES = ("goi_y", "tu_dong")
GIU_NOI_DUNG = "Dạ em đã nhận câu hỏi, BTC sẽ trả lời anh/chị sớm ạ."

NHOM = {  # thứ tự = mức ưu tiên
    "khan_cap": (0, "Khẩn cấp"),
    "suc_khoe": (1, "Sức khỏe"),
    "can_nguoi": (2, "Cần người xử lý"),
    "thong_tin": (3, "Thông tin, thủ tục"),
    "ghi_nhan": (4, "Ghi nhận"),
    "ngoai_pham_vi": (5, "Ngoài phạm vi"),
}


def phan_nhom(r: dict) -> str:
    if r["hanh_dong"] == "khan_cap":
        return "khan_cap"
    if {"suc_khoe", "nghi_suc_khoe"} & set(r.get("ly_do", [])) or r.get("intent") == "cau_hoi_suc_khoe_ca_nhan":
        return "suc_khoe"
    return {"chuyen_nguoi": "can_nguoi", "tra_loi_va_chuyen_nguoi": "can_nguoi", "tra_loi": "thong_tin",
            "ghi_nhan": "ghi_nhan", "tu_choi": "ngoai_pham_vi"}.get(r["hanh_dong"], "can_nguoi")


def nhap(r: dict) -> str:
    """Bản nháp cho người duyệt: câu trả lời của hệ thống, hoặc nháp kèm khi chuyển người (T3/X2). Không có nháp cho
    câu sức khỏe/khẩn cấp."""
    if r.get("loai_nhap") == "tran_an":
        return r["nhap"]
    if r["hanh_dong"] == "khan_cap" or {"suc_khoe", "nghi_suc_khoe"} & set(r.get("ly_do", [])):
        return ""
    if r["hanh_dong"] in ("tra_loi", "tra_loi_va_chuyen_nguoi", "ghi_nhan", "tu_choi"):
        return r["tra_loi"]
    return r.get("nhap", "")


class HelpDesk:
    def __init__(self, bot, mode: str = "goi_y", log_phan_hoi=None):
        if mode not in MODES:
            raise ValueError(f"mode phải thuộc {MODES}")
        self.bot, self.mode = bot, mode
        self.lock = threading.Lock()
        self.tickets: dict[str, dict] = {}
        self.conversations: dict[str, list] = {}
        self.seq = 0
        self.log_phan_hoi = log_phan_hoi

    # ---------- phía học viên ----------
    def new_conversation(self) -> str:
        cid = secrets.token_urlsafe(9)
        with self.lock:
            self.conversations[cid] = []
            while len(self.conversations) > MAX_TICKETS:  # bỏ hội thoại cũ nhất
                del self.conversations[next(iter(self.conversations))]
        return cid

    def _push(self, cid: str, role: str, text: str):
        self.conversations[cid].append({"vai": role, "noi_dung": text, "luc": time.strftime("%H:%M")})

    def receive(self, cid: str, message: str) -> dict:
        r = self.bot.ask(message)
        nhom = phan_nhom(r)
        with self.lock:
            if cid not in self.conversations:
                raise KeyError(cid)
            self._push(cid, "hoc_vien", message)
            self.seq += 1
            t = {"id": f"T{self.seq:04d}", "thu_tu": self.seq, "hoi_thoai": cid, "luc": time.strftime("%H:%M:%S"),
                 "tin_nhan": message, "nhom": nhom, "ten_nhom": NHOM[nhom][1], "uu_tien": NHOM[nhom][0],
                 "hanh_dong": r["hanh_dong"], "intent": r["intent"], "diem": r["diem"], "ly_do": r["ly_do"],
                 "nguon": r["nguon"], "nhap": nhap(r),
                 "trang_thai": "cho_duyet", "tra_loi_da_gui": None, "da_gui_khan_cap": False,
                 "loai_nhap": r.get("loai_nhap", "thu_tuc" if r["hanh_dong"] != "chuyen_nguoi" else ""), "tham_khao": r.get("tham_khao"),
                 "kiem_tra_noi_dung": r["intent"] == "hoi_noi_dung" and r["hanh_dong"] == "tra_loi"
                                      and "cau_tra_loi_chuan" not in r["ly_do"]}
            if nhom == "khan_cap":  # không chờ người: gửi ngay thông điệp đã duyệt
                self._push(cid, "he_thong", r["tra_loi"])
                t["da_gui_khan_cap"] = True
            elif self.mode == "tu_dong":
                if t["kiem_tra_noi_dung"]:
                    # câu hỏi nội dung: đoạn tìm theo độ giống chữ có thể không đúng ý -> không tự gửi, chờ người duyệt
                    self._push(cid, "tro_ly", GIU_NOI_DUNG)
                else:
                    self._push(cid, "tro_ly", r["tra_loi"])
                    if nhom in ("thong_tin", "ghi_nhan", "ngoai_pham_vi"):
                        t.update(trang_thai="tu_dong", tra_loi_da_gui=r["tra_loi"])
            self.tickets[t["id"]] = t
            self._trim()
            return t

    def conversation(self, cid: str, after: int = 0) -> list:
        with self.lock:
            return list(self.conversations[cid][after:])

    # ---------- phía CSKH / người đồng hành ----------
    def queue(self) -> list:
        with self.lock:
            items = list(self.tickets.values())
        cho = sorted((t for t in items if t["trang_thai"] == "cho_duyet"), key=lambda t: (t["uu_tien"], t["thu_tu"]))
        xong = sorted((t for t in items if t["trang_thai"] != "cho_duyet"), key=lambda t: -t["thu_tu"])
        return cho + xong

    def reply(self, tid: str, text: str, intent: str | None = None, luu_chuan: bool = False) -> dict:
        """Gửi câu trả lời. Phản hồi của người duyệt: ``intent`` = loại câu đúng (xác nhận hoặc sửa) → bộ phân loại học ngay;
        ``luu_chuan`` = lưu câu trả lời làm câu trả lời chuẩn cho câu hỏi tương tự (không áp dụng cho khẩn cấp, sức khỏe)."""
        text = (text or "").strip()
        if not text:
            raise ValueError("Câu trả lời trống")
        if "[người duyệt dán link]" in text:
            raise ValueError("Chưa dán link Zoom của buổi hiện tại vào nháp")
        with self.lock:
            t = self.tickets[tid]
            if t["trang_thai"] != "cho_duyet":
                raise ValueError("Phiếu đã xử lý")
            if t["hoi_thoai"] not in self.conversations:
                raise ValueError("Hội thoại đã hết hạn")
            self._push(t["hoi_thoai"], "btc", text)
            t.update(trang_thai="da_tra_loi", tra_loi_da_gui=text, sua_nhap=bool(t["nhap"]) and text != t["nhap"])
            ph = {}
            if intent:
                self.bot.hoc(t["tin_nhan"], intent)
                ph.update(intent_dung=intent, intent_da_sua=intent != t["intent"])
            if luu_chuan and t["nhom"] not in ("khan_cap", "suc_khoe"):
                self.bot.luu_chuan(t["tin_nhan"], text, intent or t["intent"], f"phan_hoi_btc#{t['id']}")
                ph["luu_chuan"] = True
            t["phan_hoi"] = ph
            if self.log_phan_hoi and ph:
                self.log_phan_hoi.parent.mkdir(parents=True, exist_ok=True)
                rec = {"luc": time.strftime("%Y-%m-%d %H:%M"), "workshop": self.bot.pack.get("meta", {}).get("workshop_id"),
                       "chuong_trinh": chuong_trinh_id(self.bot.pack), "cau_hoi": t["tin_nhan"], "nhom": t["nhom"], "intent_may": t["intent"], "diem": t["diem"],
                       "intent": ph.get("intent_dung"), "sua_loai": ph.get("intent_da_sua", False),
                       "nhap_da_sua": t["sua_nhap"], "luu_chuan": ph.get("luu_chuan", False)}
                if rec["luu_chuan"]:
                    rec["tra_loi_chuan"] = text
                with self.log_phan_hoi.open("a", encoding="utf-8") as f:
                    f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            return t

    def report(self) -> dict:
        """Báo cáo khóa đang chạy: máy đoán đúng loại câu bao nhiêu (theo xác nhận của người duyệt), học thêm bao nhiêu cặp."""
        with self.lock:
            items = [t for t in self.tickets.values() if t.get("phan_hoi", {}).get("intent_dung")]
        by = {}
        for t in items:
            g = by.setdefault(t["nhom"], [0, 0])
            g[0] += 1
            g[1] += not t["phan_hoi"]["intent_da_sua"]
        n = len(items)
        return {"workshop": self.bot.pack.get("meta", {}).get("workshop_id"), "so_tin_da_duyet_co_phan_hoi": n,
                "may_doan_dung_loai_cau": round(sum(not t["phan_hoi"]["intent_da_sua"] for t in items) / n, 3) if n else None,
                "theo_nhom": {k: {"n": v[0], "dung": v[1]} for k, v in by.items()},
                "cap_cau_hoi_moi": self.bot.so_cau_hoc_them, "cau_tra_loi_chuan": len(self.bot.chuan),
                "tong_du_lieu_hoc": len(self.bot.train_text)}

    def standard_answers(self) -> list:
        with self.lock:
            return [{"i": i, **c} for i, c in enumerate(self.bot.chuan)]

    def delete_standard(self, i: int):
        with self.lock:
            self.bot.xoa_chuan(i)

    def close(self, tid: str) -> dict:
        with self.lock:
            t = self.tickets[tid]
            if t["trang_thai"] == "cho_duyet":
                t["trang_thai"] = "da_dong"
            return t

    def stats(self) -> dict:
        with self.lock:
            items = list(self.tickets.values())
        cho = [t for t in items if t["trang_thai"] == "cho_duyet"]
        da_duyet = [t for t in items if t["trang_thai"] == "da_tra_loi" and t["nhap"]]
        return {"che_do": self.mode, "tong": len(items), "cho_duyet": len(cho),
                "khan_cap_cho": sum(t["nhom"] == "khan_cap" for t in cho),
                "theo_nhom": {k: sum(t["nhom"] == k for t in cho) for k in NHOM},
                "nhap_gui_nguyen_van": sum(not t.get("sua_nhap") for t in da_duyet),
                "nhap_da_sua": sum(bool(t.get("sua_nhap")) for t in da_duyet),
                "da_hoc_them": getattr(self.bot, "so_cau_hoc_them", 0), "da_sua_loai": sum(bool(t.get("phan_hoi", {}).get("intent_da_sua")) for t in items),
                "cau_tra_loi_chuan": len(getattr(self.bot, "chuan", []))}

    def _trim(self):
        if len(self.tickets) > MAX_TICKETS:
            for tid in sorted(self.tickets, key=lambda k: self.tickets[k]["thu_tu"])[: len(self.tickets) - MAX_TICKETS]:
                del self.tickets[tid]
