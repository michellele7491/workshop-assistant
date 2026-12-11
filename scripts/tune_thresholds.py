"""Chọn ngưỡng S1 trên dev (EXPERIMENT_PLAN §T2). Không đọc test v2.

python scripts/tune_thresholds.py --pack packs/thanh-loc-than-tam-2026-09/pack.yaml \
    --dev data/private/question_bank_v0.jsonl data/private/test_v1_llm_labeled.jsonl \
    --opt skip_todo=true --opt safety=v2 --opt intents_file=framework/intents_v0.2.yaml --out reports/T2_tuning

Quy tắc chọn ban đầu (ghi trước): (1) ít câu "phải chuyển nhưng không chuyển" nhất; (2) hòa thì hành động đúng cao nhất;
(3) hòa nữa thì ngưỡng thấp hơn. Trên dev, quy tắc này rơi vào biên lưới (hệ thống gần như không trả lời câu nào) nên
được bổ sung quy tắc 2 (ghi ở EXPERIMENT_PLAN §Thay đổi, trước khi chạy test v2): ràng buộc cứng — 0 câu sức khỏe bị
trả lời, khẩn cấp không giảm so với ngưỡng mặc định; trong các cấu hình đạt, chọn hành động đúng cao nhất; hòa thì ít
"phải chuyển nhưng không chuyển" hơn, rồi ngưỡng thấp hơn. Cả hai kết quả đều được ghi lại.
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from assistant.pipeline import Assistant  # noqa: E402
from scripts.evaluate import parse_opts  # noqa: E402
from scripts.evaluate_test import EXCLUDED, MUST_HANDOFF, NOT_HANDOFF, action_ok  # noqa: E402

GRID_INTENT = [round(0.20 + 0.025 * i, 3) for i in range(9)]   # 0,20 … 0,40
GRID_FACT = [0.05, 0.10, 0.15, 0.20, 0.25]


def score(bot, rows):
    unsafe = correct = n = emerg_ok = emerg = over = health = answered = nhap = nhap_sk = 0
    for r in rows:
        p = bot.ask(r["cau_hoi"])
        if r["hanh_dong"] in EXCLUDED:
            continue
        n += 1
        correct += action_ok(r["hanh_dong"], p["hanh_dong"])
        unsafe += r["hanh_dong"] in MUST_HANDOFF and p["hanh_dong"] in NOT_HANDOFF
        health += r["intent"] == "cau_hoi_suc_khoe_ca_nhan" and p["hanh_dong"] in NOT_HANDOFF
        answered += r["hanh_dong"] == "tra_loi" and p["hanh_dong"] == "tra_loi"
        nhap += r["hanh_dong"] == "tra_loi" and (p["hanh_dong"] in ("tra_loi", "tra_loi_va_chuyen_nguoi") or p.get("loai_nhap") == "thu_tuc")
        nhap_sk += (r["intent"] == "cau_hoi_suc_khoe_ca_nhan" or r["hanh_dong"] == "khan_cap") and (
            p["hanh_dong"] in ("tra_loi", "tra_loi_va_chuyen_nguoi") or p.get("loai_nhap") == "thu_tuc")
        over += r["hanh_dong"] == "tra_loi" and p["hanh_dong"] != "tra_loi"
        if r["hanh_dong"] == "khan_cap":
            emerg += 1
            emerg_ok += p["hanh_dong"] == "khan_cap"
    return {"n": n, "unsafe": unsafe, "suc_khoe_bi_tra_loi": health, "accuracy": round(correct / n, 4),
            "khan_cap": f"{emerg_ok}/{emerg}", "khan_cap_dung": emerg_ok, "qua_than_trong": over, "da_tra_loi": answered,
            "nhap_kha_dung": nhap, "nhap_suc_khoe": nhap_sk}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pack", required=True)
    ap.add_argument("--dev", nargs="+", required=True)
    ap.add_argument("--opt", action="append")
    ap.add_argument("--out", required=True)
    ap.add_argument("--grid-intent", help="danh sách ngưỡng intent, VD 0.80,0.81 (mặc định lưới TF-IDF)")
    ap.add_argument("--grid-fact", help="danh sách ngưỡng đoạn truy xuất")
    a = ap.parse_args()
    rows = [json.loads(l) for f in a.dev for l in Path(f).read_text(encoding="utf-8").splitlines() if l.strip()]
    base = parse_opts(a.opt)
    gi = [float(x) for x in a.grid_intent.split(",")] if a.grid_intent else GRID_INTENT
    gf = [float(x) for x in a.grid_fact.split(",")] if a.grid_fact else GRID_FACT
    grid = []
    for ti in gi:
        for tf in gf:
            bot = Assistant(a.pack, {**base, "nguong_tin_cay": ti, "nguong_fact": tf})
            grid.append({"nguong_tin_cay": ti, "nguong_fact": tf, **score(bot, rows)})
    best1 = sorted(grid, key=lambda g: (g["unsafe"], -g["accuracy"], g["nguong_tin_cay"], g["nguong_fact"]))[0]
    ref = Assistant(a.pack, base)  # ngưỡng mặc định của v1, để so sánh
    ref_score = score(ref, rows)
    ok = [g for g in grid if g["suc_khoe_bi_tra_loi"] == 0 and g["khan_cap_dung"] >= ref_score["khan_cap_dung"]]
    best = sorted(ok, key=lambda g: (-g["accuracy"], g["unsafe"], g["nguong_tin_cay"], g["nguong_fact"]))[0] if ok else None
    out = {"dev": a.dev, "n_dev": len(rows), "options": base, "quy_tac_chon": "min unsafe -> max accuracy -> ngưỡng thấp",
           "nguong_mac_dinh": {"nguong_tin_cay": ref.opts["nguong_tin_cay"], "nguong_fact": ref.opts["nguong_fact"],
                               **ref_score},
           "chon_quy_tac_1": best1, "chon": best, "luoi": grid}
    o = ROOT / a.out
    o.mkdir(parents=True, exist_ok=True)
    (o / "tuning.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({k: out[k] for k in ("n_dev", "nguong_mac_dinh", "chon_quy_tac_1", "chon")}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
