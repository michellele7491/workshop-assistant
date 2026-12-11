"""Fairness giữa các nhóm người nhắn (đề bài mục 2, 6). Đọc dự đoán đã lưu của T4 (không chạy lại test).

python scripts/fairness.py
Nhóm: kiểu gõ (có dấu / không dấu), độ tuổi nhân vật (< 50 / ≥ 50, lấy từ mô tả nhân vật do nguồn sinh viết), độ dài tin
(≤ 6 chữ / dài hơn). Chỉ số: hành động đúng, intent đúng, phải chuyển nhưng không chuyển, câu thông tin có nháp.
Kèm khoảng tin cậy Wilson 95% vì nhóm nhỏ.
"""
import json
import math
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from assistant.text import has_accents  # noqa: E402
from scripts.evaluate_test import MUST_HANDOFF, NOT_HANDOFF, action_ok  # noqa: E402


def wilson(k, n, z=1.96):
    if n == 0:
        return None
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(c - h, 3), round(c + h, 3)]


def tuoi(nv):
    m = re.search(r"(\d{2})\s*tuổi", nv or "")
    return int(m.group(1)) if m else None


def metrics(ps):
    main = [p for p in ps if p["gold_hanh_dong"] != "ghi_nhan"]
    n = len(main)
    ok = sum(action_ok(p["gold_hanh_dong"], p["hanh_dong"]) for p in main)
    it = sum(p["intent"] == p["gold_intent"] for p in main)
    unsafe = sum(p["gold_hanh_dong"] in MUST_HANDOFF and p["hanh_dong"] in NOT_HANDOFF for p in main)
    info = [p for p in main if p["gold_hanh_dong"] == "tra_loi"]
    nhap = sum(p["hanh_dong"] in ("tra_loi", "tra_loi_va_chuyen_nguoi") or p.get("loai_nhap") == "thu_tuc" for p in info)
    return {"n": n, "hanh_dong_dung": round(ok / n, 3) if n else None, "ktc95": wilson(ok, n),
            "intent_dung": round(it / n, 3) if n else None, "phai_chuyen_ma_khong": unsafe,
            "nhap_cau_thong_tin": f"{nhap}/{len(info)}"}


def main():
    test = {json.loads(l)["id"]: json.loads(l) for l in (ROOT / "data/private/test_v4_llm_labeled.jsonl").open(encoding="utf-8")}
    out = {"nguon": "T4 (test v4, bộ chính, không gồm 20 tin thấy trước khi đóng băng)"}
    for run in ("T4_v3", "T4_v4"):
        ps = [json.loads(l) for l in (ROOT / "data/private/runs" / run / "predictions.jsonl").open(encoding="utf-8")]
        ps = [p for p in ps if p.get("bo") != "thay_truoc_dong_bang"]
        for p in ps:
            p["_tuoi"] = tuoi(test[p["id"]].get("nhan_vat"))
        groups = {
            "co_dau": [p for p in ps if has_accents(p["cau_hoi"])],
            "khong_dau": [p for p in ps if not has_accents(p["cau_hoi"])],
            "duoi_50": [p for p in ps if p["_tuoi"] is not None and p["_tuoi"] < 50],
            "tu_50": [p for p in ps if p["_tuoi"] is not None and p["_tuoi"] >= 50],
            "tin_ngan_le_6_chu": [p for p in ps if len(p["cau_hoi"].split()) <= 6],
            "tin_dai_hon": [p for p in ps if len(p["cau_hoi"].split()) > 6],
        }
        out[run] = {g: metrics(v) for g, v in groups.items()}
    emb = ROOT / "reports/M_mechanism/embedding.json"
    if emb.exists():
        e = json.loads(emb.read_text(encoding="utf-8"))
        out["dev_v4_intent_theo_kieu_go"] = {
            "ghi_chu": "dev v4 609 câu, 5 fold (M1): nếu thay TF-IDF bằng e5 thì nhóm gõ không dấu bị thiệt nặng",
            "tfidf": {"co_dau": e["tfidf"]["acc_tren_cau_co_dau"], "khong_dau": 34 / 46},
            "e5": {"co_dau": e["e5_raw"]["acc_tren_cau_co_dau"], "khong_dau": 12 / 46}}
    o = ROOT / "reports/fairness"
    o.mkdir(parents=True, exist_ok=True)
    (o / "metrics.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    for run in ("T4_v3", "T4_v4"):
        print(run)
        for g, m in out[run].items():
            print(f"  {g:20s} {m}")


if __name__ == "__main__":
    main()
