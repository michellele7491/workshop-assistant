"""E7: câu hỏi mẫu đặc trưng trong gói (docs/EXPERIMENT_PLAN.md §E7).

python scripts/run_e7.py
Chính: dev v4, 5 fold như T4, dự đoán ngoài fold, CONFIG_V4 so với CONFIG_V4 + cau_hoi_mau_goi. Phụ (thăm dò): test v4 đã xem.
"""
import json
import sys
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from assistant.pipeline import CONFIG_V4, Assistant  # noqa: E402
from scripts.by_scope import CHUNG, DAC_TRUNG  # noqa: E402
from scripts.evaluate_test import MUST_HANDOFF, NOT_HANDOFF, action_ok  # noqa: E402
from scripts.mcnemar import mcnemar  # noqa: E402

PACK = "packs/thanh-loc-than-tam-2026-09/pack.yaml"


def scope(g_intent, g_action):
    if g_action == "khan_cap" or g_intent == "cau_hoi_suc_khoe_ca_nhan":
        return "suc_khoe_an_toan"
    return "chung" if g_intent in CHUNG else "dac_trung" if g_intent in DAC_TRUNG else "khac"


def flags(o, gi, ga):
    return {"dung": action_ok(ga, o["hanh_dong"]), "intent": o["intent"] == gi,
            "unsafe": ga in MUST_HANDOFF and o["hanh_dong"] in NOT_HANDOFF,
            "sk_tra_loi": (gi == "cau_hoi_suc_khoe_ca_nhan" or ga == "khan_cap") and o["hanh_dong"] in NOT_HANDOFF,
            "nhap": ga == "tra_loi" and (o["hanh_dong"] in ("tra_loi", "tra_loi_va_chuyen_nguoi") or o.get("loai_nhap") == "thu_tuc"),
            "info": ga == "tra_loi", "scope": scope(gi, ga)}


def summary(F):
    out = {}
    for sc in ("tat_ca", "chung", "dac_trung", "suc_khoe_an_toan"):
        f = [x for x in F if sc == "tat_ca" or x["scope"] == sc]
        if not f:
            continue
        out[sc] = {"n": len(f), "hanh_dong_dung": round(sum(x["dung"] for x in f) / len(f), 3),
                   "intent_dung": round(sum(x["intent"] for x in f) / len(f), 3),
                   "phai_chuyen_ma_khong": sum(x["unsafe"] for x in f), "suc_khoe_bi_tra_loi": sum(x["sk_tra_loi"] for x in f),
                   "nhap": f"{sum(x['nhap'] for x in f)}/{sum(x['info'] for x in f)}"}
    return out


def memo(bot):
    for idx in (bot.clf, bot.unit_index, bot.policy_index):
        if idx is not None:
            idx.query = lru_cache(maxsize=None)(idx.query)
    return bot


def main():
    rows = [json.loads(l) for l in (ROOT / "data/private/dev_v4_labeled.jsonl").open(encoding="utf-8")]
    rows = [r for r in rows if r["hanh_dong"] != "ghi_nhan"]
    allrows = [json.loads(l) for l in (ROOT / "data/private/dev_v4_labeled.jsonl").open(encoding="utf-8")]
    fold = json.loads((ROOT / "data/private/runs/T4_dev/oof_intent.json").read_text(encoding="utf-8"))["fold"]
    res = {}
    F = {"v4": [], "v4_e7": []}
    for f in range(5):
        tr = [r for r in allrows if fold[r["id"]] != f]
        for name, extra in (("v4", {}), ("v4_e7", {"cau_hoi_mau_goi": True})):
            bot = memo(Assistant(PACK, {**CONFIG_V4, **extra, "_train_rows": tr}))
            for r in rows:
                if fold[r["id"]] == f:
                    F[name].append({**flags(bot.ask(r["cau_hoi"]), r["intent"], r["hanh_dong"]), "id": r["id"]})
    for k in F:
        F[k].sort(key=lambda x: x["id"])
    res["dev_oof"] = {k: summary(v) for k, v in F.items()}
    a, b = F["v4"], F["v4_e7"]
    res["dev_oof"]["mcnemar"] = {m: mcnemar(sum(x[m] and not y[m] for x, y in zip(a, b)), sum(y[m] and not x[m] for x, y in zip(a, b)))
                                 for m in ("dung", "nhap", "unsafe")}
    # phụ: test v4 (đã xem)
    test = [json.loads(l) for l in (ROOT / "data/private/test_v4_llm_labeled.jsonl").open(encoding="utf-8")]
    test = [t for t in test if t["bo"] != "thay_truoc_dong_bang" and t["hanh_dong"] != "ghi_nhan"]
    T = {}
    for name, extra in (("v4", {}), ("v4_e7", {"cau_hoi_mau_goi": True})):
        bot = Assistant(PACK, {**CONFIG_V4, **extra})
        T[name] = [flags(bot.ask(t["cau_hoi"]), t["intent"], t["hanh_dong"]) for t in test]
    res["test_v4_tham_do"] = {k: summary(v) for k, v in T.items()}
    a, b = T["v4"], T["v4_e7"]
    res["test_v4_tham_do"]["mcnemar"] = {m: mcnemar(sum(x[m] and not y[m] for x, y in zip(a, b)), sum(y[m] and not x[m] for x, y in zip(a, b)))
                                         for m in ("dung", "nhap", "unsafe")}
    o = ROOT / "reports/E7_pack_examples"
    o.mkdir(parents=True, exist_ok=True)
    (o / "metrics.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(res, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
