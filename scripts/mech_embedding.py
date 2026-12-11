"""M1: cơ chế của embedding so với TF-IDF trong phân loại intent (docs/EXPERIMENT_PLAN.md §M). Chạy trên Colab.

python scripts/mech_embedding.py
Cùng 609 câu dev v4, cùng 5 fold nhóm theo nhân vật như T4 (data/private/runs/T4_dev/oof_intent.json).
Kiểm H1 (chuẩn hóa đầu vào), H2 (điểm bị nén, risk–coverage), H3 (so sánh công bằng: cùng 609 câu), H4 (bổ trợ theo độ trùng từ).
"""
import json
import sys
from pathlib import Path

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from assistant.classifier import KnnClassifier  # noqa: E402
from assistant.text import has_accents, norm_plain, strip_accents  # noqa: E402

MODEL = "intfloat/multilingual-e5-small"


def auroc(pos, neg):
    pos, neg = np.asarray(pos), np.asarray(neg)
    if not len(pos) or not len(neg):
        return None
    allv = np.concatenate([pos, neg])
    ranks = allv.argsort().argsort() + 1.0
    return float((ranks[:len(pos)].sum() - len(pos) * (len(pos) + 1) / 2) / (len(pos) * len(neg)))


def coverage_at(scores, correct, prec=0.9):
    """Tỷ lệ câu được giữ lại (điểm ≥ ngưỡng) lớn nhất sao cho độ chính xác trong phần giữ lại ≥ prec."""
    o = np.argsort(-np.asarray(scores))
    c = np.asarray(correct)[o]
    acc = np.cumsum(c) / np.arange(1, len(c) + 1)
    ok = np.where(acc >= prec)[0]
    return float((ok.max() + 1) / len(c)) if len(ok) else 0.0


def jacc(a, b):
    a, b = set(a.split()), set(b.split())
    return len(a & b) / max(len(a | b), 1)


def main():
    from sentence_transformers import SentenceTransformer
    rows = [json.loads(l) for l in (ROOT / "data/private/dev_v4_labeled.jsonl").open(encoding="utf-8")]
    fold = json.loads((ROOT / "data/private/runs/T4_dev/oof_intent.json").read_text(encoding="utf-8"))["fold"]
    spec = yaml.safe_load((ROOT / "framework/intents_v0.3.yaml").read_text(encoding="utf-8"))
    ex = [(e, i["id"]) for i in spec["intents"] for e in i.get("vi_du", []) + [i["mo_ta"]]]
    m = SentenceTransformer(MODEL)
    enc = lambda ts: np.asarray(m.encode(["query: " + t for t in ts], normalize_embeddings=True, batch_size=64))
    msgs = [r["cau_hoi"] for r in rows]
    gold = [r["intent"] for r in rows]
    E_ex, E_raw = enc([e for e, _ in ex]), enc(msgs)
    E_plain = enc([norm_plain(t) for t in msgs])            # H1: đưa e5 văn bản đã chuẩn hóa như TF-IDF
    E_strip = enc([strip_accents(t) for t in msgs])         # H1: bỏ dấu nhân tạo
    ex_lab = [l for _, l in ex]

    def emb_knn(E_msg, f, E_train_msg):
        tr = [i for i, r in enumerate(rows) if fold[r["id"]] != f]
        T = np.vstack([E_ex, E_train_msg[tr]])
        L = ex_lab + [gold[i] for i in tr]
        out = {}
        for i, r in enumerate(rows):
            if fold[r["id"]] != f:
                continue
            s = T @ E_msg[i]
            best = {}
            for v, l in zip(s, L):
                best[l] = max(best.get(l, -1), float(v))
            rk = sorted(best.items(), key=lambda x: -x[1])
            out[i] = (rk[0][0], rk[0][1], rk[0][1] - rk[1][1])
        return out

    def tfidf_knn(f, texts):
        tr = [i for i, r in enumerate(rows) if fold[r["id"]] != f]
        clf = KnnClassifier([e for e, _ in ex] + [msgs[i] for i in tr], ex_lab + [gold[i] for i in tr])
        out = {}
        for i, r in enumerate(rows):
            if fold[r["id"]] == f:
                rk = clf.rank(texts[i])
                out[i] = (rk[0][0], rk[0][1], rk[0][1] - rk[1][1])
        return out

    preds = {k: {} for k in ("tfidf", "tfidf_strip", "e5_raw", "e5_plain", "e5_strip", "e5_119")}
    stripped = [strip_accents(t) for t in msgs]
    for f in range(5):
        preds["tfidf"].update(tfidf_knn(f, msgs))
        preds["tfidf_strip"].update(tfidf_knn(f, stripped))
        preds["e5_raw"].update(emb_knn(E_raw, f, E_raw))
        preds["e5_plain"].update(emb_knn(E_plain, f, E_plain))
        preds["e5_strip"].update(emb_knn(E_strip, f, E_raw))   # train trên câu gốc, kiểm trên câu bị bỏ dấu
    # H3: e5 chỉ với 119 câu mẫu (như E3b)
    for i in range(len(rows)):
        s = E_ex @ E_raw[i]
        best = {}
        for v, l in zip(s, ex_lab):
            best[l] = max(best.get(l, -1), float(v))
        rk = sorted(best.items(), key=lambda x: -x[1])
        preds["e5_119"][i] = (rk[0][0], rk[0][1], rk[0][1] - rk[1][1])

    acc_idx = [i for i, t in enumerate(msgs) if has_accents(t)]
    res = {"n": len(rows), "n_co_dau": len(acc_idx), "model": MODEL}
    for k, p in preds.items():
        corr = [p[i][0] == gold[i] for i in range(len(rows))]
        sc = [p[i][1] for i in range(len(rows))]
        res[k] = {"intent_accuracy": round(float(np.mean(corr)), 4),
                  "acc_tren_cau_co_dau": round(float(np.mean([corr[i] for i in acc_idx])), 4),
                  "auroc_diem_top1": auroc([s for s, c in zip(sc, corr) if c], [s for s, c in zip(sc, corr) if not c]),
                  "diem_top1_p10_p50_p90": [round(float(np.percentile(sc, q)), 3) for q in (10, 50, 90)],
                  "khoang_cach_top1_top2_p50": round(float(np.median([p[i][2] for i in range(len(rows))])), 4),
                  "coverage_khi_chinh_xac_90": round(coverage_at(sc, corr, 0.9), 4)}
        print(k, res[k], flush=True)
    # H1: độ nhạy với dấu — so trên câu có dấu, bản gốc vs bản bỏ dấu
    res["H1_giam_khi_bo_dau"] = {
        "tfidf": round(res["tfidf"]["acc_tren_cau_co_dau"] - float(np.mean([preds["tfidf_strip"][i][0] == gold[i] for i in acc_idx])), 4),
        "e5": round(res["e5_raw"]["acc_tren_cau_co_dau"] - float(np.mean([preds["e5_strip"][i][0] == gold[i] for i in acc_idx])), 4)}
    # H4: theo độ trùng từ với câu train cùng intent trong fold
    ov = []
    for i, r in enumerate(rows):
        same = [e for e, l in ex if l == gold[i]] + [msgs[j] for j, q in enumerate(rows) if fold[q["id"]] != fold[r["id"]] and gold[j] == gold[i]]
        ov.append(max(jacc(norm_plain(msgs[i]), norm_plain(t)) for t in same))
    q1, q2 = np.percentile(ov, [33, 66])
    bins = {"trung_it": [i for i, v in enumerate(ov) if v < q1], "trung_vua": [i for i, v in enumerate(ov) if q1 <= v < q2],
            "trung_nhieu": [i for i, v in enumerate(ov) if v >= q2]}
    res["H4_theo_do_trung_tu"] = {b: {"n": len(ix), "nguong_jaccard": [round(float(q1), 3), round(float(q2), 3)],
                                      "tfidf": round(float(np.mean([preds["tfidf"][i][0] == gold[i] for i in ix])), 4),
                                      "e5": round(float(np.mean([preds["e5_raw"][i][0] == gold[i] for i in ix])), 4)}
                                  for b, ix in bins.items()}
    t_ok = [preds["tfidf"][i][0] == gold[i] for i in range(len(rows))]
    e_ok = [preds["e5_raw"][i][0] == gold[i] for i in range(len(rows))]
    res["H4_bo_tro"] = {"chi_tfidf_dung": int(sum(a and not b for a, b in zip(t_ok, e_ok))),
                        "chi_e5_dung": int(sum(b and not a for a, b in zip(t_ok, e_ok))),
                        "ca_hai_dung": int(sum(a and b for a, b in zip(t_ok, e_ok))),
                        "tran_neu_chon_dung_ben": round(float(np.mean([a or b for a, b in zip(t_ok, e_ok)])), 4)}
    # anisotropy: cosine trung bình giữa hai câu ngẫu nhiên
    rng = np.random.default_rng(20261210)
    a, b = rng.integers(0, len(rows), 2000), rng.integers(0, len(rows), 2000)
    res["H2_cosine_cap_ngau_nhien_e5"] = round(float(np.mean(np.sum(E_raw[a] * E_raw[b], 1))), 4)
    o = ROOT / "reports/M_mechanism"
    o.mkdir(parents=True, exist_ok=True)
    (o / "embedding.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    pr = ROOT / "data/private/runs/M_embedding"
    pr.mkdir(parents=True, exist_ok=True)
    (pr / "preds.json").write_text(json.dumps({k: {rows[i]["id"]: v for i, v in p.items()} for k, p in preds.items()},
                                              ensure_ascii=False), encoding="utf-8")
    print(json.dumps({k: res[k] for k in ("H1_giam_khi_bo_dau", "H4_theo_do_trung_tu", "H4_bo_tro", "H2_cosine_cap_ngau_nhien_e5")}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
