"""T4 bước 4: chọn cách truy xuất bằng leave-one-out trên câu dev v4 có nguồn vàng (docs/EXPERIMENT_PLAN.md §T4).

T0 = như v3. T1 = mở rộng mỗi đoạn bằng các câu hỏi dev có nguồn vàng trỏ tới đoạn đó (bỏ chính câu đang kiểm).
Intent: "dung" (nhãn) và "du_doan" (dự đoán ngoài fold của bộ phân loại đã chọn, data/private/runs/T4_dev/oof_intent.json).
Ghi file mở rộng dùng cho v4: data/private/mo_rong_doan_v4.json (dựng từ toàn bộ câu dev có nguồn vàng).
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from assistant.pipeline import CONFIG_V4, Assistant  # noqa: E402
from assistant.text import TfidfIndex  # noqa: E402
from scripts.eval_retrieval import ANSWER_SOURCES, gold_dev, gold_test, hit  # noqa: E402

PACK = "packs/thanh-loc-than-tam-2026-09/pack.yaml"


def main():
    clf = json.loads((ROOT / "reports/T4_dev/cv_classifier.json").read_text(encoding="utf-8"))["chon"]
    oof = json.loads((ROOT / "data/private/runs/T4_dev/oof_intent.json").read_text(encoding="utf-8"))[clf]
    bot = Assistant(PACK, {**CONFIG_V4, "_train_rows": []})
    data = gold_dev() + gold_test()   # test v3 đã là dev ở T4
    all_units = bot.units + bot.policy
    gold_ids = [[u["id"] for u in all_units if hit(g, u["id"])] for r, g in data]

    def expansion(skip):
        m = {}
        for j, ((r, g), ids) in enumerate(zip(data, gold_ids)):
            if j != skip:
                for uid in ids:
                    m.setdefault(uid, []).append(r["cau_hoi"])
        return m

    def reindex(m):
        bot.unit_index = TfidfIndex([f"{u['label']}. {u['text']} " + " ".join(m.get(u["id"], [])) for u in bot.units])
        bot.policy_index = TfidfIndex([f"{u['label']}. {u['text']} " + " ".join(m.get(u["id"], [])) for u in bot.policy])

    res = {"n": len(data), "phan_loai": clf}
    for var in ("T0", "T1"):
        acc = {"dung": [0, 0], "du_doan": [0, 0]}
        if var == "T0":
            reindex({})
        for j, (r, g) in enumerate(data):
            if var == "T1":
                reindex(expansion(j))
            for mode in acc:
                intent = r["intent"] if mode == "dung" else oof[r["id"]][0][0]
                if bot.intents[intent]["nguon_tra_loi"] not in ANSWER_SOURCES:
                    continue
                ranked = [u["id"] for s, u in bot.retrieve_ranked(r["cau_hoi"], intent, "intent")]
                acc[mode][0] += any(hit(g, u) for u in ranked[:1])
                acc[mode][1] += any(hit(g, u) for u in ranked[:3])
        res[var] = {m: {"recall_at_1": round(v[0] / len(data), 3), "recall_at_3": round(v[1] / len(data), 3)} for m, v in acc.items()}
        print(var, res[var], flush=True)
    res["chon"] = "T1" if res["T1"]["du_doan"]["recall_at_3"] > res["T0"]["du_doan"]["recall_at_3"] else "T0"
    res["quy_tac"] = "Recall@3 với intent dự đoán ngoài fold cao hơn; hòa giữ T0"
    (ROOT / "reports/T4_dev/cv_retrieval.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    full = expansion(-1)
    (ROOT / "data/private/mo_rong_doan_v4.json").write_text(json.dumps(full, ensure_ascii=False, indent=1), encoding="utf-8")
    print("chon:", res["chon"], "| doan duoc mo rong:", len(full))


if __name__ == "__main__":
    main()
