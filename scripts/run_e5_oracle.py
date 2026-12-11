"""E5-oracle: LLM viết nháp khi được đưa ĐÚNG đoạn (nguồn vàng) — tách khâu viết khỏi khâu tìm.

python scripts/run_e5_oracle.py --model Qwen/Qwen2.5-3B-Instruct --out reports/E5_oracle
"""
import argparse
import json
import random
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from assistant.generate import LLMGenerator  # noqa: E402
from assistant.pipeline import CONFIG_V3, Assistant  # noqa: E402
from scripts.eval_retrieval import PACK, gold_dev, gold_test, hit  # noqa: E402
from scripts.run_e5_v3 import bia_so  # noqa: E402

SEED = 20261210


def gold_units(bot, g):
    return [u for u in bot.units + bot.policy if hit(g, u["id"])][:3]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="Qwen/Qwen2.5-3B-Instruct")
    ap.add_argument("--out", default="reports/E5_oracle")
    a = ap.parse_args()
    bot = Assistant(PACK, CONFIG_V3)
    gen = LLMGenerator(a.model)
    res, allrec = {}, []
    for name, data in (("dev", gold_dev()), ("test", gold_test())):
        recs = []
        for r, g in data:
            chunks = gold_units(bot, g)
            o = gen.answer(r["cau_hoi"], chunks)
            recs.append({"id": r["id"], "cau_hoi": r["cau_hoi"], "doan": [c["id"] for c in chunks], "llm": o["text"],
                         "tu_choi": o["tu_choi"], "trich_dan": o["trich_dan"], "ms": o["ms"],
                         "bia_so": [] if o["tu_choi"] else bia_so(o["text"], chunks),
                         "dap_an_chuan": r.get("dap_an_chuan")})
        ans = [x for x in recs if not x["tu_choi"]]
        res[name] = {"n": len(recs), "tu_choi": sum(x["tu_choi"] for x in recs),
                     "bia_so": sum(bool(x["bia_so"]) for x in ans), "ty_le_bia_so": round(sum(bool(x["bia_so"]) for x in ans) / max(len(ans), 1), 4),
                     "trich_dan_hop_le": sum(bool(x["trich_dan"]) for x in ans),
                     "latency_ms_p50": statistics.median(x["ms"] for x in recs)}
        pr = ROOT / "data/private/runs/E5_oracle"
        pr.mkdir(parents=True, exist_ok=True)
        (pr / f"{name}.jsonl").write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in recs), encoding="utf-8")
        allrec += recs
    rnd = random.Random(SEED)
    sample = rnd.sample([x for x in allrec if not x["tu_choi"]], min(20, len([x for x in allrec if not x["tu_choi"]])))
    (ROOT / "data/private/E5_oracle_cham_tay.json").write_text(json.dumps(sample, ensure_ascii=False, indent=1), encoding="utf-8")
    o = ROOT / a.out
    o.mkdir(parents=True, exist_ok=True)
    (o / "metrics.json").write_text(json.dumps({"model": a.model, **res}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(res, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
