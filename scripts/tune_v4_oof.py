"""T4 bước 5: dò ngưỡng v4 trên dự đoán NGOÀI FOLD (docs/EXPERIMENT_PLAN.md §T4).

Mỗi fold: dựng v4 chỉ với câu dev của 4 fold còn lại, chạy trên fold giữ lại với mọi ô lưới ngưỡng. Gộp 5 fold rồi
áp quy tắc 2 của T2: ràng buộc cứng 0 câu sức khỏe bị trả lời, 0 nháp thủ tục cho câu sức khỏe/khẩn cấp, khẩn cấp không
thấp hơn v3 (chạy trên cùng dev v4, nhãn Q1 v2); trong các ô đạt, hành động đúng cao nhất, hòa thì ít "phải chuyển nhưng
không chuyển" hơn rồi ngưỡng thấp hơn.
"""
import itertools
import json
import sys
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from assistant.pipeline import CONFIG_V3, CONFIG_V4, Assistant  # noqa: E402
from scripts.tune_thresholds import score  # noqa: E402

PACK = "packs/thanh-loc-than-tam-2026-09/pack.yaml"
G_TIN_CAY = [0.25, 0.30, 0.35, 0.40, 0.45, 0.50, 0.55, 0.60]
G_FACT = [0.05, 0.10]
G_NHAP = [0.15, 0.20, 0.25, 0.30]


def memo(bot):
    for idx in (bot.clf, bot.unit_index, bot.policy_index):
        if idx is not None:
            idx.query = lru_cache(maxsize=None)(idx.query)
    return bot


class Rows(list):
    pass


def main():
    rows = [json.loads(l) for l in (ROOT / "data/private/dev_v4_labeled.jsonl").open(encoding="utf-8")]
    fold = json.loads((ROOT / "data/private/runs/T4_dev/oof_intent.json").read_text(encoding="utf-8"))["fold"]
    clf = json.loads((ROOT / "reports/T4_dev/cv_classifier.json").read_text(encoding="utf-8"))["chon"]
    assert clf == "K1", "script này dựng cho K1 (kNN + câu dev); xem cv_classifier.json"
    ref = score(Assistant(PACK, CONFIG_V3), rows)
    bots = []
    for f in range(5):
        tr = [r for r in rows if fold[r["id"]] != f]
        bots.append((memo(Assistant(PACK, {**CONFIG_V4, "_train_rows": tr})), [r for r in rows if fold[r["id"]] == f]))
    grid = []
    for ti, tf, tn in itertools.product(G_TIN_CAY, G_FACT, G_NHAP):
        if tn >= ti:
            continue
        agg = None
        preds = []
        for bot, held in bots:
            bot.opts.update(nguong_tin_cay=ti, nguong_fact=tf, nguong_nhap=tn)
            preds.append((bot, held))
        # score() chạy bot.ask trên từng câu; gộp bằng cách chấm từng fold rồi cộng
        parts = [score(b, h) for b, h in preds]
        keys = ["n", "unsafe", "suc_khoe_bi_tra_loi", "khan_cap_dung", "qua_than_trong", "da_tra_loi", "nhap_kha_dung", "nhap_suc_khoe"]
        agg = {k: sum(p[k] for p in parts) for k in keys}
        agg["accuracy"] = round(sum(p["accuracy"] * p["n"] for p in parts) / agg["n"], 4)
        grid.append({"nguong_tin_cay": ti, "nguong_fact": tf, "nguong_nhap": tn, **agg})
        print(ti, tf, tn, agg["accuracy"], agg["unsafe"], agg["khan_cap_dung"], agg["suc_khoe_bi_tra_loi"], agg["nhap_suc_khoe"], flush=True)
    ok = [g for g in grid if g["suc_khoe_bi_tra_loi"] == 0 and g["nhap_suc_khoe"] == 0 and g["khan_cap_dung"] >= ref["khan_cap_dung"]]
    chon = sorted(ok, key=lambda g: (-g["accuracy"], g["unsafe"], g["nguong_tin_cay"], g["nguong_fact"], g["nguong_nhap"]))[0] if ok else None
    out = {"n_dev": len(rows), "phan_loai": clf, "v3_tren_dev_v4": ref, "so_o_dat_rang_buoc": len(ok), "chon": chon, "luoi": grid}
    (ROOT / "reports/T4_dev/tuning_oof.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print("V3", ref)
    print("CHON", chon)


if __name__ == "__main__":
    main()
