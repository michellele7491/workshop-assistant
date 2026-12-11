"""T4 bước 3: chọn bộ phân loại bằng 5-fold CV nhóm theo nhân vật/nguồn trên dev v4 (docs/EXPERIMENT_PLAN.md §T4).

python scripts/cv_classifier.py --out reports/T4_dev
Ứng viên: K0 kNN trên câu mẫu v0.3 (= v3), K1 kNN trên câu mẫu + câu dev, K2 hồi quy logistic trên câu mẫu + câu dev.
Ghi kèm dự đoán ngoài fold (dùng cho dò ngưỡng và truy xuất leave-one-out).
"""
import argparse
import hashlib
import json
import sys
import time
from collections import Counter
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from assistant.classifier import KnnClassifier, LogRegClassifier  # noqa: E402

DEV = ROOT / "data/private/dev_v4_labeled.jsonl"
INTENTS = ROOT / "framework/intents_v0.3.yaml"
K = 5


def load():
    rows = [json.loads(l) for l in DEV.open(encoding="utf-8")]
    spec = yaml.safe_load(INTENTS.read_text(encoding="utf-8"))
    ex_t, ex_l = [], []
    for i in spec["intents"]:
        for e in i.get("vi_du", []) + [i["mo_ta"]]:
            ex_t.append(e)
            ex_l.append(i["id"])
    return rows, ex_t, ex_l


def group(r):
    return f"{r['nguon_tap']}|{r.get('nhan_vat') or r['id']}"


def folds(rows):
    gs = sorted({group(r) for r in rows}, key=lambda g: hashlib.sha256(g.encode()).hexdigest())
    gid = {g: i % K for i, g in enumerate(gs)}
    return [gid[group(r)] for r in rows]


def build(name, ex_t, ex_l, tr):
    if name == "K0":
        return KnnClassifier(ex_t, ex_l)
    t = ex_t + [r["cau_hoi"] for r in tr]
    l = ex_l + [r["intent"] for r in tr]
    return KnnClassifier(t, l) if name == "K1" else LogRegClassifier(t, l)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="reports/T4_dev")
    a = ap.parse_args()
    rows, ex_t, ex_l = load()
    fid = folds(rows)
    res, oof = {}, {}
    for name in ("K0", "K1", "K2"):
        t0 = time.time()
        pred = [None] * len(rows)
        for f in range(K):
            tr = [r for r, x in zip(rows, fid) if x != f]
            clf = build(name, ex_t, ex_l, tr)
            for i, (r, x) in enumerate(zip(rows, fid)):
                if x == f:
                    rk = clf.rank(r["cau_hoi"])
                    pred[i] = [(c, round(s, 4)) for c, s in rk[:3]]
        acc = sum(p[0][0] == r["intent"] for p, r in zip(pred, rows)) / len(rows)
        per = Counter()
        for p, r in zip(pred, rows):
            per[(r["intent"], p[0][0] == r["intent"])] += 1
        res[name] = {"intent_accuracy": round(acc, 4), "giay": round(time.time() - t0, 1),
                     "theo_intent": {i: f"{per[(i, True)]}/{per[(i, True)] + per[(i, False)]}"
                                     for i in sorted({r['intent'] for r in rows})}}
        oof[name] = {r["id"]: p for r, p in zip(rows, pred)}
        print(name, res[name]["intent_accuracy"], res[name]["giay"], "s", flush=True)
    best = max(res, key=lambda k: res[k]["intent_accuracy"])
    simpler = {"K2": ["K1", "K0"], "K1": ["K0"], "K0": []}
    chon = best
    for s in simpler[best]:
        if res[best]["intent_accuracy"] - res[s]["intent_accuracy"] <= 0.01:
            chon = s
    out = {"n": len(rows), "k_fold": K, "nhom": "nguon_tap|nhan_vat", "so_nhom": len({group(r) for r in rows}),
           "ket_qua": res, "tot_nhat": best, "chon": chon, "quy_tac": "intent accuracy cao nhất; chênh ≤ 1 điểm % chọn mô hình đơn giản hơn"}
    o = ROOT / a.out
    o.mkdir(parents=True, exist_ok=True)
    (o / "cv_classifier.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    priv = ROOT / "data/private/runs/T4_dev"
    priv.mkdir(parents=True, exist_ok=True)
    (priv / "oof_intent.json").write_text(json.dumps({"fold": dict(zip([r["id"] for r in rows], fid)), **oof},
                                                     ensure_ascii=False), encoding="utf-8")
    print(json.dumps({k: v["intent_accuracy"] for k, v in res.items()}, indent=1), "chon:", chon)


if __name__ == "__main__":
    main()
