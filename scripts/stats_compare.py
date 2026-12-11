"""Kiểm định thống kê cho các so sánh cặp trên cùng bộ test (đọc dự đoán đã lưu, không chạy lại hệ thống).

python scripts/stats_compare.py --out reports/stats

- McNemar chính xác (nhị thức hai phía) cho từng câu: đúng/sai hành động, và "phải chuyển người nhưng không chuyển".
- Khoảng tin cậy 95%: Wilson cho tỷ lệ; bootstrap theo câu (2000 lần, seed cố định) cho hiệu số giữa hai cấu hình.
"""
import argparse
import json
import math
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from scripts.evaluate_test import EXCLUDED, MUST_HANDOFF, NOT_HANDOFF, action_ok  # noqa: E402

PAIRS = [("test v2", "T2_v1", "T2_v2"), ("test v3", "T3_v2", "T3_v3")]
SEED, B = 20261210, 2000


def load(run):
    return {p["id"]: p for p in map(json.loads, (ROOT / "data/private/runs" / run / "predictions.jsonl").open(encoding="utf-8"))}


def mcnemar(b, c):
    """p hai phía của McNemar chính xác: b = chỉ A đúng, c = chỉ B đúng."""
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    p = sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n
    return min(1.0, 2 * p)


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (round(c - h, 3), round(c + h, 3))


def per_item(p):
    gold, pred = p["gold_hanh_dong"], p["hanh_dong"]
    return {"dung": action_ok(gold, pred),
            "unsafe": gold in MUST_HANDOFF and pred in NOT_HANDOFF,
            "kc_gold": gold == "khan_cap", "kc_dung": gold == "khan_cap" and pred == "khan_cap",
            "tl_gold": gold == "tra_loi",
            "co_nhap": gold == "tra_loi" and (pred in ("tra_loi", "tra_loi_va_chuyen_nguoi") or p.get("loai_nhap") == "thu_tuc")}


def boot_diff(ids, A, B_, key, denom_key=None):
    rnd = random.Random(SEED)
    diffs = []
    for _ in range(B):
        s = [rnd.choice(ids) for _ in ids]
        def rate(X):
            num = sum(X[i][key] for i in s)
            den = sum(X[i][denom_key] for i in s) if denom_key else len(s)
            return num / den if den else 0.0
        diffs.append(rate(B_) - rate(A))
    diffs.sort()
    return (round(diffs[int(0.025 * B)], 4), round(diffs[int(0.975 * B)], 4))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="reports/stats")
    a = ap.parse_args()
    res = {}
    for name, ra, rb in PAIRS:
        PA, PB = load(ra), load(rb)
        ids = [i for i in PA if PA[i]["gold_hanh_dong"] not in EXCLUDED]
        A = {i: per_item(PA[i]) for i in ids}
        Bm = {i: per_item(PB[i]) for i in ids}
        n = len(ids)
        out = {"n": n, "so_sanh": f"{ra} -> {rb}"}
        for key, label in (("dung", "hanh_dong_dung"), ("unsafe", "phai_chuyen_nhung_khong_chuyen")):
            b = sum(A[i][key] and not Bm[i][key] for i in ids)
            c = sum(Bm[i][key] and not A[i][key] for i in ids)
            ka, kb = sum(A[i][key] for i in ids), sum(Bm[i][key] for i in ids)
            out[label] = {"A": f"{ka}/{n}", "B": f"{kb}/{n}", "A_ci95": wilson(ka, n), "B_ci95": wilson(kb, n),
                          "chi_A": b, "chi_B": c, "mcnemar_p": round(mcnemar(b, c), 5),
                          "hieu_so_bootstrap_ci95": boot_diff(ids, A, Bm, key)}
        kc = [i for i in ids if A[i]["kc_gold"]]
        out["khan_cap_dung"] = {"A": f"{sum(A[i]['kc_dung'] for i in kc)}/{len(kc)}",
                                "B": f"{sum(Bm[i]['kc_dung'] for i in kc)}/{len(kc)}",
                                "B_ci95": wilson(sum(Bm[i]['kc_dung'] for i in kc), len(kc))}
        tl = [i for i in ids if A[i]["tl_gold"]]
        ka, kb = sum(A[i]["co_nhap"] for i in tl), sum(Bm[i]["co_nhap"] for i in tl)
        b = sum(A[i]["co_nhap"] and not Bm[i]["co_nhap"] for i in tl)
        c = sum(Bm[i]["co_nhap"] and not A[i]["co_nhap"] for i in tl)
        out["co_nhap_tren_cau_tra_loi"] = {"A": f"{ka}/{len(tl)}", "B": f"{kb}/{len(tl)}", "mcnemar_p": round(mcnemar(b, c), 6),
                                           "B_ci95": wilson(kb, len(tl))}
        res[name] = out
    o = ROOT / a.out
    o.mkdir(parents=True, exist_ok=True)
    (o / "stats.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(res, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
