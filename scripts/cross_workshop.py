"""Nhiều workshop dùng chung một bộ phân loại: điều gì xảy ra khi câu hỏi nội dung của workshop A gặp gói workshop B?

Chạy 144 câu hoi_noi_dung của dev (viết cho Thanh Lọc Thân Tâm) trên gói Thanh Lọc và trên gói demo Ngủ ngon.
Trên gói Ngủ ngon mọi đoạn được chọn đều sai ý (gói không có nội dung Thanh Lọc) -> đo xem tín hiệu nào tách được
"gói có câu trả lời" với "gói không có": (1) điểm TF-IDF của đoạn tốt nhất, (2) tỉ lệ cặp từ của câu hỏi có trong gói.
Chỉ đọc dữ liệu dev; không chạm bộ test.
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from assistant.pipeline import CONFIG_V4, Assistant  # noqa: E402
from assistant.text import norm_plain  # noqa: E402

PACKS = {"thanh_loc (gói đúng)": "packs/thanh-loc-than-tam-2026-09/pack.yaml", "ngu_ngon (gói khác)": "packs/demo-ngu-ngon/pack.yaml"}


def bigrams(s):
    t = re.findall(r"[a-z0-9]+", norm_plain(s))
    return {a + "_" + b for a, b in zip(t, t[1:])}


def main():
    rows = [json.loads(l) for l in (ROOT / "data/private/dev_v4_labeled.jsonl").open(encoding="utf-8")]
    noi = [r for r in rows if r["intent"] == "hoi_noi_dung"]
    c = Counter()
    for r in rows:
        if r["intent"] != "hoi_noi_dung":
            c.update(bigrams(r["cau_hoi"]))
    chung = {w for w, n in c.items() if n >= 2}   # cặp từ chung chung (xuất hiện ở câu hỏi thủ tục)
    out = {"n": len(noi), "goi": {}}
    for ten, pk in PACKS.items():
        a = Assistant(pk, {**CONFIG_V4})
        vocab = set().union(*(bigrams(u["label"] + " " + u["text"]) for u in a.units + a.policy))
        diem, phu, nhap = [], [], 0
        for r in noi:
            p = a.ask(r["cau_hoi"])
            nhap += p["hanh_dong"] == "tra_loi"
            h = a.retrieve(r["cau_hoi"], "hoi_noi_dung")
            diem.append(h[0][0] if h else 0.0)
            cw = bigrams(r["cau_hoi"]) - chung
            phu.append(len(cw & vocab) / len(cw) if cw else 1.0)
        out["goi"][ten] = {
            "co_nhap": nhap,
            "giu_lai_theo_diem": {t: sum(x >= t for x in diem) for t in (0.05, 0.10, 0.15, 0.20)},
            "giu_lai_theo_cap_tu": {t: sum(x > t for x in phu) for t in (0.0, 0.2, 0.3)},
        }
    (ROOT / "reports/cross_workshop/cross_workshop.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
