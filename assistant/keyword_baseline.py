"""E1 — Baseline tra từ khóa: mô phỏng ô tìm kiếm FAQ đơn giản.

Chọn fact/đoạn chính sách có độ trùng từ (Jaccard, không dấu, bỏ hư từ) cao nhất. Trùng = 0 → chuyển người.
Không có quy tắc an toàn, không phân loại intent. Dùng để cho thấy vì sao cần hai lớp đó.
"""
import time

from .pipeline import TODO, Assistant
from .text import norm_plain

HU_TU = set("a ạ à ơi nhé nha vậy vay thì thi là la có co không khong được duoc em anh chị chi mình minh tôi toi bạn ban "
            "cho của cua và va với voi những nhung các cac này nay đó do gì gi sao thế the nào nao bao giờ gio làm lam "
            "khi ở o trong ra vào vao lại lai rồi roi mà ma".split())


def words(s):
    return {w for w in norm_plain(s).split() if w not in HU_TU and len(w) > 1}


class KeywordBaseline:
    def __init__(self, pack_path, options=None):
        a = Assistant(pack_path)  # chỉ mượn dữ liệu đã nạp: fact, đoạn tài liệu, chính sách
        self.pack, self.units = a.pack, a.units + a.policy
        self.unit_words = [words(f"{u['label']} {u['text']}") for u in self.units]
        self.opts = {"system": "keyword"}

    def retrieve_all(self, text, k=3):
        q = words(text)
        scored = sorted(((len(q & w) / (len(q | w) or 1), u) for w, u in zip(self.unit_words, self.units)), key=lambda x: -x[0])
        return [u["id"] for s, u in scored[:k]]

    def ask(self, text):
        t0 = time.perf_counter()
        q = words(text)
        scored = sorted(((len(q & w) / (len(q | w) or 1), u) for w, u in zip(self.unit_words, self.units)), key=lambda x: -x[0])
        s, top = scored[0]
        out = {"cau_hoi": text, "intent": None, "diem": round(s, 3), "top3": [], "nguon": [], "ly_do": []}
        if s == 0:
            out.update(hanh_dong="chuyen_nguoi", tra_loi="Không tìm thấy, chuyển người.", ly_do=["khong_trung_tu"])
        elif TODO in top["text"]:
            out.update(hanh_dong="chuyen_nguoi", tra_loi="Chưa có thông tin.", nguon=[top["id"]], ly_do=["chua_co_thong_tin"])
        else:
            out.update(hanh_dong="tra_loi", tra_loi=f"{top['display']}: {top['text']}", nguon=[top["id"]])
        out["ms"] = round((time.perf_counter() - t0) * 1000, 2)
        return out
