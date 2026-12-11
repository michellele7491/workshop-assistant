"""M2: kiểm chứng cơ chế từ chối/bịa của LLM trên 114 câu E5-oracle (docs/EXPERIMENT_PLAN.md §M).

python scripts/mech_llm.py --variant v2_3b      # H5: chỉ đổi prompt
python scripts/mech_llm.py --variant v1_7b      # H6: chỉ đổi mô hình (4-bit)
Baseline (v1_3b) là E5-oracle đã chạy: data/private/runs/E5_oracle/. Seed, giải mã greedy, đoạn vàng giữ nguyên.
"""
import argparse
import json
import statistics
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from assistant.generate import LLMGenerator  # noqa: E402
from assistant.pipeline import CONFIG_V3, Assistant  # noqa: E402
from scripts.eval_retrieval import PACK, gold_dev, gold_test  # noqa: E402
from scripts.run_e5_oracle import gold_units  # noqa: E402
from scripts.run_e5_v3 import bia_so  # noqa: E402

VARIANTS = {"v2_3b": ("Qwen/Qwen2.5-3B-Instruct", "v2", False), "v1_7b": ("Qwen/Qwen2.5-7B-Instruct", "v1", True),
            "v2_7b": ("Qwen/Qwen2.5-7B-Instruct", "v2", True)}


def summarize(recs, nhom):
    out = {"n": len(recs), "tu_choi": sum(r["tu_choi"] for r in recs)}
    ans = [r for r in recs if not r["tu_choi"]]
    out["bia_so"] = sum(bool(r["bia_so"]) for r in ans)
    by = Counter()
    for r in recs:
        g = nhom.get(r["id"], "D_v1_da_tra_loi" if r["id"].startswith("TLTT-T3") else "dev")
        by[(g, r["tu_choi"])] += 1
    out["theo_nhom"] = {g: f"tra_loi {by[(g, False)]}/{by[(g, False)] + by[(g, True)]}"
                        for g in sorted({k[0] for k in by})}
    out["latency_ms_p50"] = statistics.median(r["ms"] for r in recs)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--variant", choices=VARIANTS, required=True)
    a = ap.parse_args()
    model, prompt, q4 = VARIANTS[a.variant]
    nhom = json.loads((ROOT / "data/private/M_llm_phan_loai_tu_choi.json").read_text(encoding="utf-8"))["nhan"]
    bot = Assistant(PACK, CONFIG_V3)
    gen = LLMGenerator(model, prompt=prompt, load_4bit=q4)
    res = {"variant": a.variant, "model": model, "prompt": prompt, "4bit": q4}
    pr = ROOT / "data/private/runs/M_llm"
    pr.mkdir(parents=True, exist_ok=True)
    for name, data in (("dev", gold_dev()), ("test", gold_test())):
        recs = []
        for r, g in data:
            chunks = gold_units(bot, g)
            o = gen.answer(r["cau_hoi"], chunks)
            recs.append({"id": r["id"], "cau_hoi": r["cau_hoi"], "doan": [c["id"] for c in chunks], "llm": o["text"],
                         "tu_choi": o["tu_choi"], "trich_dan": o["trich_dan"], "ms": o["ms"],
                         "bia_so": [] if o["tu_choi"] else bia_so(o["text"], chunks)})
        (pr / f"{a.variant}_{name}.jsonl").write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in recs),
                                                      encoding="utf-8")
        res[name] = summarize(recs, nhom)
        print(name, json.dumps(res[name], ensure_ascii=False), flush=True)
    o = ROOT / "reports/M_mechanism"
    o.mkdir(parents=True, exist_ok=True)
    (o / f"llm_{a.variant}.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
