"""Giải thích lỗi phân loại của v4 (TF-IDF kNN): với mỗi câu sai, câu train gần nhất và các đặc trưng đóng góp nhiều nhất
vào cosine (trọng số q_k × d_k). Gộp lại để tìm pattern: đặc trưng nào hay kéo câu về intent sai.

python scripts/explain_errors.py --run T4_v4
Đọc dự đoán đã lưu của một lần chạy test (không chạy lại test); chỉ dùng để phân tích lỗi.
"""
import argparse
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from assistant.pipeline import CONFIG_V4, Assistant  # noqa: E402
from assistant.text import features  # noqa: E402


def explain(bot, text, k=5):
    idx = bot.clf
    q = idx._weigh(features(text))
    sims = [sum(w * d.get(f, 0.0) for f, w in q.items()) for d in idx.vecs]
    j = max(range(len(sims)), key=sims.__getitem__)
    d = idx.vecs[j]
    contrib = sorted(((q[f] * d[f], f) for f in q if f in d), reverse=True)[:k]
    return {"gan_nhat": bot.train_text[j], "intent_gan_nhat": bot.train_label[j], "cosine": round(sims[j], 3),
            "dac_trung": [(f, round(c, 3)) for c, f in contrib]}


def kind(f):
    return {"w": "từ", "b": "cặp từ", "c": "chuỗi ký tự"}[f.split(":", 1)[0]]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default="T4_v4")
    a = ap.parse_args()
    bot = Assistant("packs/thanh-loc-than-tam-2026-09/pack.yaml", CONFIG_V4)
    preds = [json.loads(l) for l in (ROOT / "data/private/runs" / a.run / "predictions.jsonl").open(encoding="utf-8")]
    wrong = [p for p in preds if p["gold_intent"] and p["intent"] != p["gold_intent"] and "khan_cap" not in p["ly_do"]
             and "suc_khoe" not in p["ly_do"]]
    rows, feat, pair, loai, tu_chung = [], Counter(), Counter(), Counter(), Counter()
    for p in wrong:
        e = explain(bot, p["cau_hoi"])
        rows.append({"id": p["id"], "cau_hoi": p["cau_hoi"], "gold": p["gold_intent"], "du_doan": p["intent"], **e})
        pair[(p["gold_intent"], p["intent"])] += 1
        top = e["dac_trung"][0][0] if e["dac_trung"] else None
        if top:
            feat[top] += 1
            loai[kind(top)] += 1
        for f, _ in e["dac_trung"]:
            if f.startswith("w:"):
                tu_chung[f[2:]] += 1
    tong_dong_gop_top3 = [sum(c for _, c in r["dac_trung"][:3]) / max(r["cosine"], 1e-9) for r in rows]
    out = {"run": a.run, "n_sai_intent_ngoai_lop_an_toan": len(wrong),
           "cap_nham_nhieu_nhat": [[f"{g} -> {d}", n] for (g, d), n in pair.most_common(8)],
           "loai_dac_trung_dong_gop_lon_nhat": dict(loai),
           "tu_hay_keo_sai": tu_chung.most_common(15),
           "ty_le_cosine_do_3_dac_trung_dau": round(sum(tong_dong_gop_top3) / max(len(rows), 1), 3),
           "cosine_gan_nhat_p50": sorted(r["cosine"] for r in rows)[len(rows) // 2] if rows else None}
    o = ROOT / "reports/M_mechanism"
    o.mkdir(parents=True, exist_ok=True)
    (o / "tfidf_explain.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    pr = ROOT / "data/private/runs/M_explain"
    pr.mkdir(parents=True, exist_ok=True)
    (pr / f"{a.run}_cases.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=1))
    for r in rows[:12]:
        print("-", r["cau_hoi"][:70], "|", r["gold"], "->", r["du_doan"], "| gần:", r["gan_nhat"][:50], r["dac_trung"][:3])


if __name__ == "__main__":
    main()
