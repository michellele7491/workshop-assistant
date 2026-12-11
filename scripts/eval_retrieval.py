"""R1: đánh giá thành phần truy xuất (docs/EXPERIMENT_PLAN.md §R1).

python scripts/eval_retrieval.py --split dev            # chọn biến thể (32 câu dev có nguồn chuẩn trong gói)
python scripts/eval_retrieval.py --split test           # đánh giá trên test v3 (nguồn vàng gán trước)
python scripts/eval_retrieval.py --split test --opt retriever=embedding   # biến thể embedding (Colab)

Recall@k = có ít nhất một mục đúng trong k mục đầu. Hai chế độ intent: "dung" (intent nhãn — đo riêng truy xuất) và
"du_doan" (intent hệ thống đoán — gần với end-to-end).
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from assistant.pipeline import CONFIG_V3, Assistant  # noqa: E402
from scripts.evaluate import _norm_src, parse_opts  # noqa: E402

PACK = "packs/thanh-loc-than-tam-2026-09/pack.yaml"
SCOPES = ("intent", "toan_bo", "lai")
ANSWER_SOURCES = ("pack_field", "policy_rag", "content_rag")


def gold_dev():
    rows = [json.loads(l) for l in (ROOT / "data/private/question_bank_v0.jsonl").open(encoding="utf-8")]
    out = []
    for r in rows:
        if r["hanh_dong"] != "tra_loi":
            continue
        g = [x for x in (_norm_src(s) for s in r["nguon"].split(";")) if x and x[0] == "pack.yaml"]
        if g:
            out.append((r, g))
    return out


def gold_test():
    gold = json.loads((ROOT / "data/private/test_v3_nguon_vang.json").read_text(encoding="utf-8"))
    rows = {r["id"]: r for r in map(json.loads, (ROOT / "data/private/test_v3_llm_labeled.jsonl").open(encoding="utf-8"))}
    return [(rows[i], [_norm_src(s) for s in g]) for i, g in gold.items() if g]


def hit(gold, uid):
    f, a = _norm_src(uid)
    return any(gf == f and (a.startswith(ga) or ga.startswith(a)) for gf, ga in gold)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", choices=["dev", "test"], required=True)
    ap.add_argument("--opt", action="append")
    ap.add_argument("--out", default="reports/R1_retrieval")
    a = ap.parse_args()
    bot = Assistant(PACK, {**CONFIG_V3, **parse_opts(a.opt)})
    data = gold_dev() if a.split == "dev" else gold_test()
    res = {"split": a.split, "n": len(data), "retriever": bot.opts["retriever"]}
    for mode in ("dung", "du_doan"):
        for scope in SCOPES:
            r1 = r3 = n = 0
            for r, g in data:
                intent = r["intent"] if mode == "dung" else bot.classify(r["cau_hoi"])[0]
                n += 1
                if bot.intents[intent]["nguon_tra_loi"] not in ANSWER_SOURCES:
                    continue  # intent không có bước truy xuất (chuyển người, ghi nhận...) -> tính là trượt
                ranked = [u["id"] for s, u in bot.retrieve_ranked(r["cau_hoi"], intent, scope)]
                r1 += any(hit(g, u) for u in ranked[:1])
                r3 += any(hit(g, u) for u in ranked[:3])
            res[f"{mode}/{scope}"] = {"recall_at_1": round(r1 / n, 3), "recall_at_3": round(r3 / n, 3), "n": n}
    o = ROOT / a.out
    o.mkdir(parents=True, exist_ok=True)
    tag = f"{a.split}_{bot.opts['retriever']}"
    (o / f"{tag}.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(res, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
