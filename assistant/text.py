"""Chuẩn hóa tiếng Việt và trích đặc trưng TF-IDF thuần Python (không cần scikit-learn)."""
import math
import re
import unicodedata
from collections import Counter

# Viết tắt phổ biến khi nhắn tin; chỉ mở rộng khi đứng thành từ riêng.
ABBR = {"k": "khong", "ko": "khong", "kh": "khong", "hok": "khong", "j": "gi", "dc": "duoc", "đc": "duoc",
        "bnhieu": "bao nhieu", "bn": "bao nhieu", "h": "gio", "zum": "zoom", "ad": "admin", "vs": "voi",
        "ntn": "nhu the nao", "a": "a", "e": "em", "c": "chi", "mn": "moi nguoi"}


def strip_accents(s: str) -> str:
    s = unicodedata.normalize("NFD", s)
    s = "".join(ch for ch in s if unicodedata.category(ch) != "Mn")
    return s.replace("đ", "d").replace("Đ", "D")


def has_accents(s: str) -> bool:
    return strip_accents(s) != s


def norm_accented(s: str) -> str:
    s = unicodedata.normalize("NFC", s).lower()
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s]", " ", s)).strip()


def norm_plain(s: str) -> str:
    words = strip_accents(norm_accented(s)).split()
    return " ".join(ABBR.get(w, w) for w in words)


def features(s: str) -> Counter:
    t = norm_plain(s)
    words = t.split()
    f = Counter(f"w:{w}" for w in words)
    f.update(f"b:{a}_{b}" for a, b in zip(words, words[1:]))
    padded = f" {t} "
    for n in (3, 4, 5):
        f.update(f"c:{padded[i:i + n]}" for i in range(len(padded) - n + 1))
    return f


class TfidfIndex:
    """Chỉ mục TF-IDF + cosine. fit() trên danh sách văn bản, query() trả về điểm theo thứ tự văn bản."""

    def __init__(self, docs):
        feats = [features(d) for d in docs]
        df = Counter(k for f in feats for k in f)
        n = len(docs)
        self.idf = {k: math.log((1 + n) / (1 + v)) + 1 for k, v in df.items()}
        self.vecs = [self._weigh(f) for f in feats]
        # O1 (tối ưu suy luận): chỉ mục đảo ngược đặc trưng -> [(văn bản, trọng số)]; chỉ duyệt văn bản chung đặc trưng với câu hỏi
        self.inv = {}
        for i, v in enumerate(self.vecs):
            for k, x in v.items():
                self.inv.setdefault(k, []).append((i, x))
        self.n = n

    def _weigh(self, f):
        v = {k: (1 + math.log(c)) * self.idf.get(k, 0.0) for k, c in f.items() if k in self.idf}
        norm = math.sqrt(sum(x * x for x in v.values())) or 1.0
        return {k: x / norm for k, x in v.items()}

    def query(self, text):
        q = self._weigh(features(text))
        out = [0.0] * self.n
        for k, w in q.items():
            for i, x in self.inv.get(k, ()):
                out[i] += w * x
        return out

    def query_brute(self, text):
        """Cách tính gốc (duyệt mọi văn bản) — giữ để kiểm kết quả O1 giống hệt."""
        q = self._weigh(features(text))
        return [sum(w * d.get(k, 0.0) for k, w in q.items()) for d in self.vecs]
