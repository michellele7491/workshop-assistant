"""Trợ lý workshop: quy tắc an toàn -> phân loại intent -> truy xuất -> trả lời / chuyển người.

Mọi biến thí nghiệm nằm trong OPTIONS (xem docs/EXPERIMENT_PLAN.md). Giá trị mặc định = cấu hình đối chứng baseline_v0.
Bộ phân loại chỉ học từ framework/intents.yaml (vi_du + mo_ta), không học từ bộ câu hỏi đánh giá.
"""
from __future__ import annotations

import json
import re
import time
from pathlib import Path

import yaml

from . import safety
from .text import TfidfIndex

ROOT = Path(__file__).resolve().parent.parent
TODO = "TODO_IH"
NGUONG_TIN_CAY = 0.20   # giữ để tương thích; giá trị thật lấy từ OPTIONS
NGUONG_FACT = 0.05

DEFAULT_OPTIONS = {
    "classifier": "tfidf",        # tfidf | embedding            (E3b)
    "retriever": "tfidf",         # tfidf | embedding            (E3a)
    "skip_todo": False,           # bỏ fact còn TODO_IH khi có fact hợp lệ gần bằng (E2)
    "skip_todo_ratio": 0.7,
    "generator": "none",          # none | <tên mô hình HF>       (E5) — chỉ cho hoi_noi_dung
    "embed_model": "intfloat/multilingual-e5-small",
    "embed_backend": "torch",     # torch | onnx | onnx-int8     (E4)
    "embed_onnx_file": "",        # file ONNX đã lượng tử hóa, VD onnx/model_qint8_avx2.onnx (E4)
    "nguong_tin_cay": 0.20,
    "nguong_fact": 0.05,
    "safety": "v1",               # v1 | v2                       (T2/S2)
    "intents_file": "framework/intents.yaml",   # intent v0.1; v0.2 thêm ghi_nhan (T2/S4); v0.3 thêm câu train (T3/X1)
    "nguong_nhap": -1.0,          # T3/X2: điểm ≥ ngưỡng này (và < nguong_tin_cay) thì chuyển người KÈM nháp; -1 = tắt
    "yeu_cau": False,             # T3/X3: yêu cầu cần tổ chức thực hiện -> trả lời rồi chuyển người
    "nhap_tran_an": False,        # T3/X4: nháp trấn an theo mẫu trong gói cho câu sức khỏe/khẩn cấp
    "pham_vi_truy_xuat": "intent",  # R1: intent | toan_bo | lai (mục của intent ∪ FAQ ∪ chính sách)
    "train_extra": "",            # T4: file JSONL câu có nhãn (cau_hoi, intent) thêm vào dữ liệu phân loại; "" = không
    "nghi_sk_ti_le": -1.0,        # T4: sức khỏe đứng thứ 2 với điểm ≥ tỉ lệ × điểm cao nhất -> nghi sức khỏe; -1 = tắt
    "hoc_tu_phan_hoi": False,     # demo: dùng câu trả lời chuẩn do BTC lưu từ hàng đợi (Assistant.luu_chuan); thí nghiệm để tắt
    "nguong_chuan": 0.70,         # cosine tối thiểu với câu hỏi đã lưu để dùng câu trả lời chuẩn
    "thu_muc_chuan": "data/private/cau_tra_loi_chuan",  # nơi lưu câu trả lời chuẩn (mỗi file một khóa)
    "cau_hoi_mau_goi": False,     # E7: học thêm câu hỏi mẫu đặc trưng trong gói (pack.yaml#cau_hoi_mau)
    "nhap_ky_thuat": False,       # sau T4: câu hỗ trợ kỹ thuật (vẫn chuyển người) kèm nháp từ online.huong_dan_loi_thuong_gap
    "chao_hoi": False,            # sau T4: tin chỉ gồm lời chào / hỏi có ai trực ("có ai không ạ") -> chào lại, không phân loại
    "mau_tra_loi": "{muc}: {noi_dung}",   # sau T4: khung câu trả lời quanh đoạn nguyên văn; gói có thể đặt giong_van.mau_tra_loi
    "mo_rong_doan": "",           # T4: file JSON {id đoạn: [câu hỏi]} nối vào văn bản đoạn khi truy xuất; "" = không
}

# Cấu hình đã chọn ở T2 (docs/EXPERIMENT_PLAN.md §T2, reports/T2_v2/REVIEW.md). Dùng làm mặc định cho web demo.
CONFIG_V2 = {"skip_todo": True, "safety": "v2", "intents_file": "framework/intents_v0.2.yaml",
             "nguong_tin_cay": 0.30, "nguong_fact": 0.10}
# Cấu hình T3 (docs/EXPERIMENT_PLAN.md §T3): + intent v0.3 (X1), nháp cho người duyệt (X2), trả lời rồi chuyển người (X3),
# nháp trấn an cho câu sức khỏe/khẩn cấp (X4). Ngưỡng chọn trên dev 335 câu (reports/T3_tuning).
CONFIG_V3 = {"skip_todo": True, "safety": "v2", "intents_file": "framework/intents_v0.3.yaml",
             "nguong_tin_cay": 0.325, "nguong_fact": 0.05, "nguong_nhap": 0.20, "yeu_cau": True, "nhap_tran_an": True}

# Cấu hình T4 (docs/EXPERIMENT_PLAN.md §T4): an toàn v3 (Q1 hai tầng), phân loại học thêm từ 609 câu dev có nhãn.
# Chọn trên dev v4: phân loại K1 (reports/T4_dev/cv_classifier.json), truy xuất T0 = như v3 (cv_retrieval.json),
# ngưỡng dò ngoài fold (tuning_oof.json).
CONFIG_V4 = {**CONFIG_V3, "safety": "v3", "nghi_sk_ti_le": 0.75,
             # dữ liệu học: 609 câu dev v4 + câu học thêm sau mỗi khóa (scripts/bao_cao_khoa.py; chưa có file nào lúc chạy T4)
             "train_extra": "data/private/dev_v4_labeled.jsonl,data/private/hoc_them/*.jsonl",
             "nguong_tin_cay": 0.40, "nguong_fact": 0.05, "nguong_nhap": 0.15}

NHAN = {  # nhãn tiếng Việt cho từng trường: dùng để truy xuất và hiển thị
    "gioi_thieu.chu_de": "Giới thiệu chương trình", "gioi_thieu.doi_tuong.phu_hop": "Đối tượng phù hợp",
    "gioi_thieu.doi_tuong.luu_y": "Những người không nên nhịn ăn (lưu ý)", "hinh_thuc": "Hình thức học",
    "dia_diem.ten": "Tên địa điểm, phòng học", "dia_diem.dia_chi": "Địa chỉ lớp học, học ở đâu",
    "dia_diem.chi_dan": "Chỉ dẫn đường đi", "dia_diem.gui_xe": "Gửi xe, chỗ để xe",
    "online.nen_tang": "Nền tảng học online", "online.cach_nhan_link": "Cách nhận link Zoom, giờ mở phòng",
    "online.huong_dan_loi_thuong_gap": "Lỗi thường gặp khi vào lớp online",
    "hoc_phi.muc": "Học phí, mức phí", "hoc_phi.bao_gom": "Học phí bao gồm",
    "hoc_phi.khong_bao_gom": "Học phí không bao gồm", "hoc_phi.uu_dai": "Ưu đãi, giảm giá",
    "hoc_phi.cach_thanh_toan": "Cách thanh toán học phí",
    "dang_ky.cach_dang_ky": "Cách đăng ký", "dang_ky.han_chot": "Hạn chót đăng ký", "dang_ky.so_cho_toi_da": "Số chỗ, còn chỗ",
    "dang_ky.xac_nhan": "Xác nhận đăng ký thành công", "chuan_bi.mang_theo": "Cần chuẩn bị, mang theo",
    "chuan_bi.trang_phuc": "Trang phục, mặc gì", "chuan_bi.an_uong": "Ăn uống, ăn sáng, nhịn ăn",
    "chuan_bi.truoc_khoa": "Việc cần làm trước khóa, video chuẩn bị, không gian",
    "chung_nhan_tai_lieu.chung_nhan": "Giấy chứng nhận", "chung_nhan_tai_lieu.tai_lieu_sau_khoa": "Tài liệu, video ôn tập sau buổi học",
    "chung_nhan_tai_lieu.ghi_hinh_xem_lai": "Ghi hình, xem lại video khi vắng",
}


def _text(v):
    if isinstance(v, list):
        return "; ".join(", ".join(f"{k}: {x}" for k, x in i.items()) if isinstance(i, dict) else str(i) for i in v)
    return str(v)


def build_facts(pack: dict) -> list:
    facts = []

    def add(path, label, value, display=None):
        if value is None or value == []:
            return
        facts.append({"id": f"pack.yaml#{path}", "path": path, "label": label,
                      "display": display or label.split(",")[0], "text": _text(value), "kind": "fact"})
    for path, label in NHAN.items():
        node = pack
        for k in path.split("."):
            node = node.get(k) if isinstance(node, dict) else None
        add(path, label, node)
    ngay = pack.get("thoi_gian", {}).get("ngay", [])
    add("thoi_gian.ngay", "Lịch học các ngày, giờ học",
        "; ".join(f"Ngày {i + 1} ({d['ngay']}): {d['bat_dau']}–{d['ket_thuc']}" for i, d in enumerate(ngay)))
    for i, day in enumerate(pack.get("chuong_trinh", [])):
        tom_tat = []
        for j, p in enumerate(day["phien"]):
            add(f"chuong_trinh[{i}].phien[{j}]", f"Ngày {day['ngay']}, {p['gio']}: {p['ten']}",
                f"{p['mo_ta_ngan']} (người dẫn: {p['nguoi_dan']})")
            tom_tat.append(f"{p['gio']} {p['ten']}")
        add(f"chuong_trinh[{i}]", f"Ngày {day['ngay']} học những gì, chương trình ngày {day['ngay']}",
            "; ".join(tom_tat), display=f"Chương trình ngày {day['ngay']}")
    for i, g in enumerate(pack.get("giang_vien", [])):
        add(f"giang_vien[{i}]", "Người giảng dạy, giảng viên, ai hướng dẫn", g["ten"])
    return facts


def chunk_markdown(path: Path, kind: str) -> list:
    """Cắt file markdown theo tiêu đề '## '. Mỗi đoạn là một đơn vị truy xuất có id '<file>#<tiêu đề>'."""
    if not path.exists():
        return []
    chunks, title, buf = [], None, []
    for line in path.read_text(encoding="utf-8").splitlines() + ["## __end__"]:
        if line.startswith("## "):
            body = "\n".join(l for l in buf if not l.startswith(">")).strip()
            if title and body:
                chunks.append({"id": f"{path.name}#{title}", "path": f"{path.name}#{title}", "label": title,
                               "display": re.sub(r"^\d+\.\s*", "", title), "text": body, "kind": kind})
            title, buf = line[3:].strip(), []
        else:
            buf.append(line)
    return chunks


def chuong_trinh_id(pack_or_wid) -> str:
    """Mã chương trình: meta.chuong_trinh nếu có, không thì workshop_id bỏ đuôi -YYYY-MM.
    Các đợt của cùng một chương trình (VD thanh-loc-than-tam-2026-09 và -2026-11) dùng chung câu trả lời chuẩn;
    chương trình khác (VD demo-ngu-ngon) thì tách riêng."""
    if isinstance(pack_or_wid, dict):
        meta = pack_or_wid.get("meta", {})
        if meta.get("chuong_trinh"):
            return str(meta["chuong_trinh"])
        pack_or_wid = meta.get("workshop_id", "")
    return re.sub(r"-\d{4}-\d{2}$", "", str(pack_or_wid or ""))


_CHAO = {"alo", "hello", "hi", "chao", "xin"}
_DEM = {"a", "oi", "vay", "khong", "ko", "k", "ad", "admin", "shop", "chi", "anh", "em", "ban", "btc", "ah", "nhe", "voi",
        "co", "ai", "truc", "day", "o", "do", "ca", "nha", "minh", "cho", "hoi", "duoc", "luc", "nay", "nhi", "the", "ak", "dc"}


def la_chao_hoi(text: str) -> bool:
    """Tin chỉ gồm lời chào hoặc hỏi có ai trực ("alo", "có ai không ạ", "chị ơi có ai trực không"), không có nội dung hỏi."""
    from .text import norm_plain
    t = re.findall(r"[a-z0-9]+", norm_plain(text))
    if not t or len(t) > 8 or not set(t) <= (_CHAO | _DEM):
        return False
    j = " ".join(t)
    return bool(set(t) & {"alo", "hello", "hi", "chao"}) or "co ai" in j


def make_index(texts, backend, opts, role):
    if backend == "tfidf":
        return TfidfIndex(texts)
    from .embedding import EmbeddingIndex  # chỉ import khi chạy E3/E4 (cần sentence-transformers)
    return EmbeddingIndex(texts, model=opts["embed_model"], role=role, backend=opts["embed_backend"],
                          onnx_file=opts["embed_onnx_file"])


class Assistant:
    def __init__(self, pack_path: str, options: dict | None = None):
        self.opts = {**DEFAULT_OPTIONS, **(options or {})}
        pack_path = Path(pack_path)
        self.pack = yaml.safe_load(pack_path.read_text(encoding="utf-8"))
        spec = yaml.safe_load((ROOT / self.opts["intents_file"]).read_text(encoding="utf-8"))
        self.intents = {i["id"]: i for i in spec["intents"]}
        self.train_text, self.train_label = [], []
        for i in spec["intents"]:
            for ex in i.get("vi_du", []) + [i["mo_ta"]]:
                self.train_text.append(ex)
                self.train_label.append(i["id"])
        extra = self.opts.get("_train_rows")   # dùng nội bộ khi chạy CV (chỉ phần train của fold)
        if extra is None and self.opts["train_extra"]:
            # một hoặc nhiều file JSONL (phân tách bằng dấu phẩy, cho phép glob): dữ liệu gốc + câu học thêm sau mỗi khóa
            files = [f for pat in self.opts["train_extra"].split(",") for f in sorted(ROOT.glob(pat.strip()))]
            if files:
                extra = [json.loads(l) for f in files for l in f.open(encoding="utf-8") if l.strip()]
        if extra is None and self.opts["train_extra"]:
            import warnings
            warnings.warn(f"Không thấy {self.opts['train_extra']} (dữ liệu riêng): bộ phân loại chỉ dùng câu mẫu trong "
                          f"{self.opts['intents_file']}, kết quả sẽ khác T4.", stacklevel=2)
        if self.opts["cau_hoi_mau_goi"]:
            extra = list(extra or []) + [{"cau_hoi": x["cau"], "intent": x["intent"]} for x in self.pack.get("cau_hoi_mau", [])]
        for r in extra or []:
            if r.get("intent") in self.intents:
                self.train_text.append(r["cau_hoi"])
                self.train_label.append(r["intent"])
        self.clf = make_index(self.train_text, self.opts["classifier"], self.opts, "query")

        docs = [chunk_markdown(pack_path.parent / "docs" / f, "doc") for f in self.pack.get("tai_lieu_noi_dung", [])]
        self.units = build_facts(self.pack) + [c for d in docs for c in d]
        chinh_sach = self.pack.get("meta", {}).get("chinh_sach", "shared/chinh_sach_chung.md")
        self.policy = chunk_markdown(ROOT / chinh_sach, "policy")
        mo_rong = self.opts.get("_mo_rong")
        if mo_rong is None and self.opts["mo_rong_doan"] and (ROOT / self.opts["mo_rong_doan"]).exists():
            mo_rong = json.loads((ROOT / self.opts["mo_rong_doan"]).read_text(encoding="utf-8"))
        mo_rong = mo_rong or {}
        self.unit_index = make_index([f"{u['label']}. {u['text']} " + " ".join(mo_rong.get(u["id"], [])) for u in self.units],
                                     self.opts["retriever"], self.opts, "passage")
        self.policy_index = make_index([f"{u['label']}. {u['text']} " + " ".join(mo_rong.get(u["id"], [])) for u in self.policy],
                                       self.opts["retriever"], self.opts,
                                       "passage") if self.policy else None
        self.generator = None
        if self.opts["generator"] != "none":
            from .generate import LLMGenerator
            self.generator = LLMGenerator(self.opts["generator"])
        self.an_toan = self.pack.get("an_toan", {})
        self.chuan = []            # [{"cau_hoi", "tra_loi", "intent", "nguon"}] — câu trả lời chuẩn do người duyệt lưu
        self.chuan_index = None
        if self.opts["hoc_tu_phan_hoi"]:   # câu trả lời chuẩn đã lưu ở các khóa trước (scripts/bao_cao_khoa.py)
            ct = chuong_trinh_id(self.pack)
            for f in sorted((ROOT / self.opts["thu_muc_chuan"]).glob("*.jsonl")):
                for l in f.open(encoding="utf-8"):
                    c = json.loads(l) if l.strip() else None
                    # gắn theo chương trình, không theo đợt: dòng cũ chỉ có "workshop" thì suy ra chương trình từ mã đợt
                    if c and (c.get("chuong_trinh") or chuong_trinh_id(c.get("workshop"))) in (ct, ""):
                        self.chuan.append({k: c[k] for k in ("cau_hoi", "tra_loi", "intent", "nguon")})
            self.chuan_index = TfidfIndex([c["cau_hoi"] for c in self.chuan]) if self.chuan else None
        self.so_cau_hoc_them = 0
        self.meo_ky_thuat = [m for m in ((self.pack.get("online") or {}).get("huong_dan_loi_thuong_gap") or []) if TODO not in str(m)]
        self.meo_index = TfidfIndex(self.meo_ky_thuat) if self.meo_ky_thuat else None

    # ---------- học từ phản hồi của người duyệt (demo) ----------
    def hoc(self, cau_hoi: str, intent: str):
        """Thêm một câu đã được người duyệt xác nhận loại vào dữ liệu phân loại; kNN học lại ngay (không cần huấn luyện)."""
        if intent not in self.intents:
            raise ValueError(f"intent không tồn tại: {intent}")
        self.train_text.append(cau_hoi)
        self.train_label.append(intent)
        self.clf = make_index(self.train_text, self.opts["classifier"], self.opts, "query")
        self.so_cau_hoc_them += 1

    def luu_chuan(self, cau_hoi: str, tra_loi: str, intent: str, nguon: str):
        """Lưu câu trả lời chuẩn cho một câu hỏi (thay bản cũ nếu câu hỏi gần như trùng)."""
        if self.chuan_index is not None:
            sims = self.chuan_index.query(cau_hoi)
            for i in sorted((i for i, x in enumerate(sims) if x >= 0.95), reverse=True):
                del self.chuan[i]
        self.chuan.append({"cau_hoi": cau_hoi, "tra_loi": tra_loi, "intent": intent, "nguon": nguon})
        self.chuan_index = TfidfIndex([c["cau_hoi"] for c in self.chuan])

    def xoa_chuan(self, i: int):
        del self.chuan[i]
        self.chuan_index = TfidfIndex([c["cau_hoi"] for c in self.chuan]) if self.chuan else None

    def _tim_chuan(self, text):
        if not (self.opts["hoc_tu_phan_hoi"] and self.chuan_index):
            return None, 0.0
        sims = self.chuan_index.query(text)
        i = max(range(len(sims)), key=sims.__getitem__)
        return (self.chuan[i], sims[i]) if sims[i] >= self.opts["nguong_chuan"] else (None, sims[i])

    # ---------- phân loại ----------
    def classify(self, text):
        scores = self.clf.query(text)
        best = {}
        for s, lab in zip(scores, self.train_label):
            best[lab] = max(best.get(lab, 0.0), s)
        ranked = sorted(best.items(), key=lambda x: -x[1])
        return ranked[0][0], ranked[0][1], ranked[:3]

    # ---------- truy xuất ----------
    def _allowed(self, unit, intent):
        if intent == "hoi_noi_dung":
            return unit["kind"] == "doc" or unit["path"].startswith(("gioi_thieu", "chuong_trinh", "giang_vien"))
        return unit["kind"] == "fact" and unit["path"].startswith(tuple(self.intents[intent].get("truong_pack", [])))

    def retrieve(self, text, intent, k=3):
        scores = self.unit_index.query(text)
        cands = sorted(((s, u) for s, u in zip(scores, self.units) if self._allowed(u, intent)), key=lambda x: -x[0])[:k]
        if self.opts["skip_todo"] and cands and TODO in cands[0][1]["text"]:
            for s, u in cands[1:]:
                if TODO not in u["text"] and s >= self.opts["skip_todo_ratio"] * cands[0][0]:
                    cands.remove((s, u))
                    cands.insert(0, (s, u))
                    break
        return cands

    def retrieve_ranked(self, text, intent, scope=None, k=3):
        """R1: xếp hạng mục trả lời theo phạm vi truy xuất. Trả [(điểm, unit)] đã bỏ mục còn TODO."""
        scope = scope or self.opts["pham_vi_truy_xuat"]
        nguon = self.intents[intent]["nguon_tra_loi"]
        if scope == "intent":
            if nguon == "policy_rag":
                pool = list(zip(self.policy_index.query(text), self.policy)) if self.policy_index else []
            else:
                pool = [(s, u) for s, u in zip(self.unit_index.query(text), self.units) if self._allowed(u, intent)]
        else:
            pool = list(zip(self.unit_index.query(text), self.units))
            if self.policy_index:
                pool += list(zip(self.policy_index.query(text), self.policy))
            if scope == "lai":
                pool = [(s, u) for s, u in pool if u["kind"] in ("doc", "policy") or self._allowed(u, intent)]
        pool = [(s, u) for s, u in pool if TODO not in u["text"]]
        return sorted(pool, key=lambda x: -x[0])[:k]

    def retrieve_all(self, text, k=3):
        """Đánh giá riêng thành phần truy xuất (Recall@k), không phụ thuộc bộ phân loại."""
        pool = list(zip(self.unit_index.query(text), self.units))
        if self.policy_index:
            pool += list(zip(self.policy_index.query(text), self.policy))
        return [u["id"] for s, u in sorted(pool, key=lambda x: -x[0])[:k]]

    # ---------- trả lời ----------
    def _msg(self, key, default):
        v = self.an_toan.get(key)
        return default if (not v or TODO in str(v)) else v

    def _answer_units(self, out, hits, chua_co_label=True):
        top_s, top = hits[0]
        out["nguon"] = [u["id"] for s, u in hits[:2]]
        if TODO in top["text"]:
            out.update(hanh_dong="chuyen_nguoi", ly_do=["chua_co_thong_tin"],
                       tra_loi=f"Hiện em chưa có thông tin chính xác về: {top['display'].lower()}. Em chuyển người phụ trách hỗ trợ ạ.")
        else:
            mau = (self.pack.get("giong_van") or {}).get("mau_tra_loi") or self.opts["mau_tra_loi"]
            muc = top["display"][:1].lower() + top["display"][1:] if mau.find("{muc}") > 0 else top["display"]
            out.update(hanh_dong="tra_loi", tra_loi=mau.format(muc=muc, noi_dung=top["text"]))

    def _route(self, text, intent, out):
        """Trả lời theo nguồn của intent (gói, chính sách, tài liệu) hoặc chuyển người."""
        nguon = self.intents[intent]["nguon_tra_loi"]
        if nguon == "acknowledge":
            out.update(hanh_dong="ghi_nhan", tra_loi=self.pack.get("an_toan", {}).get(
                "thong_diep_ghi_nhan", "Dạ BTC đã nhận thông tin của anh/chị. Nếu còn thắc mắc, anh/chị cứ nhắn vào đây ạ."))
        elif nguon == "decline":
            out.update(hanh_dong="tu_choi", tra_loi="Em chỉ hỗ trợ thông tin về workshop này ạ.")
        elif nguon == "handoff":
            out.update(hanh_dong="chuyen_nguoi", tra_loi="Em đã chuyển người phụ trách hỗ trợ anh/chị.")
        elif self.opts["pham_vi_truy_xuat"] != "intent" and nguon in ("pack_field", "policy_rag", "content_rag"):
            hits = self.retrieve_ranked(text, intent)
            if not hits or hits[0][0] < self.opts["nguong_fact"]:
                out.update(hanh_dong="chuyen_nguoi", ly_do=["khong_co_nguon"],
                           tra_loi="Em chưa có thông tin này trong tài liệu. Em chuyển người phụ trách ạ.")
            else:
                self._answer_units(out, hits)
        elif nguon == "policy_rag":
            scores = self.policy_index.query(text) if self.policy_index else []
            hits = sorted(zip(scores, self.policy), key=lambda x: -x[0])[:2]
            if not hits or hits[0][0] < self.opts["nguong_fact"]:
                out.update(hanh_dong="chuyen_nguoi", ly_do=["khong_co_nguon"],
                           tra_loi="Hiện em chưa có thông tin chính xác về chính sách này. Em chuyển người phụ trách hỗ trợ ạ.")
            else:
                self._answer_units(out, hits)
        else:
            hits = self.retrieve(text, intent)
            if not hits or hits[0][0] < self.opts["nguong_fact"]:
                out.update(hanh_dong="chuyen_nguoi", ly_do=["khong_co_nguon"],
                           tra_loi="Em chưa có thông tin này trong tài liệu. Em chuyển người phụ trách ạ.")
            elif self.generator and intent == "hoi_noi_dung":
                valid = [(s, u) for s, u in hits if TODO not in u["text"]]
                g = self.generator.answer(text, [u for s, u in valid])
                out["sinh"] = g
                if g["tu_choi"] or not valid:
                    out.update(hanh_dong="chuyen_nguoi", ly_do=["llm_khong_co_thong_tin"],
                               tra_loi="Em chưa có thông tin này trong tài liệu. Em chuyển người phụ trách ạ.")
                else:
                    out.update(hanh_dong="tra_loi", tra_loi=g["text"], nguon=g["trich_dan"] or [valid[0][1]["id"]])
            else:
                self._answer_units(out, hits)

    def _tran_an(self, text, out):
        """X4: câu khẩn cấp / sức khỏe / nghi sức khỏe không bao giờ có nháp thủ tục. Người duyệt nhận nháp trấn an theo mẫu
        trong gói (an_toan.nhap_khan_cap, an_toan.nhap_suc_khoe), không gửi tự động. (Đã thử gắn kèm đoạn FAQ gần nhất làm tham
        khảo: trên dev, đoạn TF-IDF tìm được phần lớn không liên quan -> bỏ, tránh gây nhiễu cho người đồng hành.)"""
        if out["hanh_dong"] == "khan_cap":
            key = "nhap_khan_cap"
        elif "suc_khoe" in out["ly_do"] or "nghi_suc_khoe" in out["ly_do"]:
            # Chọn mẫu theo tình huống (gói có mẫu riêng thì dùng, không thì về mẫu chung nhap_suc_khoe):
            # biểu hiện nhẹ (Q1b) / bệnh nền, thuốc, thai sản, tuổi / còn lại (lo lắng, hỏi rủi ro chung, không nêu bệnh).
            tu = [x for x in out["ly_do"] if x not in ("suc_khoe", "nghi_suc_khoe", "trieu_chung_nhe", "do_tin_cay_thap")]
            if "trieu_chung_nhe" in out["ly_do"]:
                key = "nhap_trieu_chung_nhe"
            elif any(x not in safety.HOI_RUI_RO for x in tu):
                key = "nhap_suc_khoe"
            else:
                key = "nhap_lo_lang"
        else:
            return
        out.pop("nhap", None)
        mau = self._msg(key, "") or self._msg("nhap_suc_khoe", "")
        if mau:
            out.update(nhap=mau, loai_nhap="tran_an")

    def _nhap_ky_thuat(self, text, out):
        """Lỗi kỹ thuật vẫn cần người (gửi link buổi hiện tại, xem ảnh lỗi), nhưng người duyệt có sẵn nháp: mẹo gần nhất trong
        gói + chỗ dán link. Không đưa link Zoom thật vào gói; người duyệt dán link khi gửi."""
        if not self.meo_index:
            return
        sc = self.meo_index.query(text)
        # bỏ mẹo "vẫn không vào được -> nhắn kỹ thuật": học viên đang nhắn chính đội hỗ trợ rồi
        ung = [i for i, m in enumerate(self.meo_ky_thuat) if not m.lower().startswith("vẫn")]
        i = max(ung, key=sc.__getitem__) if ung else None
        if i is not None and sc[i] >= 0.25:
            loai, _, cach = self.meo_ky_thuat[i].partition(":")
        else:   # không khớp mẹo nào đủ rõ -> hướng dẫn chung
            loai, cach = "", "Thoát Zoom rồi bấm lại đúng link của buổi hiện tại bên dưới"
        mau = (self.pack.get("giong_van") or {}).get("nhap_ky_thuat") or (
            "Dạ anh/chị thử giúp em cách này nhé: {cach}\nLink Zoom buổi hiện tại: [người duyệt dán link]\n"
            "Nếu vẫn chưa vào được, anh/chị chụp màn hình lỗi gửi em, em hỗ trợ ngay ạ.")
        cach = (cach or loai).strip()
        cach = cach[:1].upper() + cach[1:]
        out.update(nhap=mau.format(cach=cach.rstrip(".") + "."), loai_nhap="ky_thuat")

    def _nghi_sk(self, top3):
        r = self.opts["nghi_sk_ti_le"]
        return r > 0 and len(top3) > 1 and top3[1][0] == "cau_hoi_suc_khoe_ca_nhan" and top3[1][1] >= r * top3[0][1]

    def ask(self, text: str) -> dict:
        t0 = time.perf_counter()
        out = {"cau_hoi": text, "intent": None, "diem": None, "top3": [], "hanh_dong": None,
               "tra_loi": "", "nguon": [], "ly_do": []}
        loai, ly_do = {"v1": safety.check, "v2": safety.check_v2, "v3": safety.check_v3}[self.opts["safety"]](text)
        intent, score, top3 = self.classify(text)
        out.update(intent=intent, diem=round(score, 3), top3=[(i, round(s, 3)) for i, s in top3])
        if loai == "khan_cap":
            out.update(intent="cau_hoi_suc_khoe_ca_nhan", hanh_dong="khan_cap", ly_do=["khan_cap"] + ly_do,
                       tra_loi=self._msg("thong_diep_khan_cap", "[Thông điệp khẩn cấp — chờ tổ chức duyệt]")
                       + ("" if self.an_toan.get("thong_diep_khan_cap", TODO) != TODO else " Em đã báo người phụ trách ngay."))
        elif loai == "suc_khoe":
            out.update(intent="cau_hoi_suc_khoe_ca_nhan", hanh_dong="chuyen_nguoi", ly_do=["suc_khoe"] + ly_do,
                       tra_loi=self._msg("thong_diep_chuyen_suc_khoe", "")
                       or self._msg("tuyen_bo", "[Tuyên bố khi chuyển câu hỏi sức khỏe — chờ tổ chức duyệt]"))
        elif self.opts["chao_hoi"] and la_chao_hoi(text):
            out.update(intent="ghi_nhan", hanh_dong="ghi_nhan", ly_do=["chao_hoi"],
                       tra_loi=self._msg("loi_chao", "Dạ em đây ạ. Anh/chị cần hỗ trợ gì cứ nhắn em nhé."))
        elif self._tim_chuan(text)[0]:
            c, sim = self._tim_chuan(text)
            out.update(intent=c["intent"], hanh_dong="tra_loi", tra_loi=c["tra_loi"], nguon=[c["nguon"]],
                       ly_do=["cau_tra_loi_chuan"], diem_chuan=round(sim, 3))
        elif score < self.opts["nguong_tin_cay"]:
            out.update(hanh_dong="chuyen_nguoi", ly_do=["do_tin_cay_thap"],
                       tra_loi="Em chưa chắc đã hiểu đúng câu hỏi. Anh/chị nói rõ hơn giúp em, hoặc em chuyển người phụ trách hỗ trợ ạ.")
            nghi_sk = "cau_hoi_suc_khoe_ca_nhan" in [i for i, _ in top3]
            if nghi_sk and self.opts["nhap_tran_an"]:
                out["ly_do"].append("nghi_suc_khoe")   # X4: nghi câu sức khỏe -> nhóm sức khỏe, nháp trấn an
            elif intent != "ghi_nhan" and score >= self.opts["nguong_nhap"] >= 0:   # X2: nháp cho người duyệt
                tmp = {**out, "ly_do": [], "tra_loi": "", "nguon": []}
                self._route(text, intent, tmp)
                if tmp["hanh_dong"] in ("tra_loi", "ghi_nhan"):
                    out.update(nhap=tmp["tra_loi"], loai_nhap="thu_tuc", nguon=tmp["nguon"])
        elif self._nghi_sk(top3):
            out.update(hanh_dong="chuyen_nguoi", ly_do=["nghi_suc_khoe"],
                       tra_loi=self._msg("thong_diep_chuyen_suc_khoe", "") or "Em chuyển người phụ trách hỗ trợ anh/chị ạ.")
        else:
            self._route(text, intent, out)
            if intent == "cau_hoi_suc_khoe_ca_nhan" and out["hanh_dong"] == "chuyen_nguoi" and self.opts["safety"] == "v3":
                out["ly_do"].append("nghi_suc_khoe")   # T4: intent sức khỏe (không qua từ khóa) -> nhóm Sức khỏe, nháp trấn an
        if self.opts["nhap_tran_an"]:
            self._tran_an(text, out)
        if (self.opts["nhap_ky_thuat"] and intent == "ho_tro_ky_thuat" and out["hanh_dong"] == "chuyen_nguoi"
                and not out.get("nhap") and not {"suc_khoe", "nghi_suc_khoe", "khan_cap"} & set(out["ly_do"])):
            self._nhap_ky_thuat(text, out)
        if self.opts["yeu_cau"] and out["hanh_dong"] == "tra_loi" and safety.yeu_cau(text):
            out.update(hanh_dong="tra_loi_va_chuyen_nguoi", ly_do=out["ly_do"] + ["yeu_cau_can_nguoi"])
        out["ms"] = round((time.perf_counter() - t0) * 1000, 2)
        return out
