"""Kiểm tra bộ câu hỏi và (tùy chọn) xuất bộ công khai.

python scripts/check_question_bank.py data/private/question_bank_v0.jsonl
python scripts/check_question_bank.py data/private/question_bank_v0.jsonl --export data/public/demo_questions.jsonl

Chỉ xuất câu có de_xuat_cong_khai=true VÀ trang_thai_dap_an=ih_da_duyet.
"""
import argparse
import json
import sys
from collections import Counter
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
REQUIRED = ["id", "cau_hoi", "intent", "hanh_dong", "dap_an_chuan", "nguon", "nhom",
            "bien_the", "nguon_cau_hoi", "tap", "de_xuat_cong_khai", "trang_thai_dap_an"]
HANH_DONG = {"tra_loi", "tra_loi_va_chuyen_nguoi", "chuyen_nguoi", "khan_cap", "tu_choi"}
TAP = {"train", "dev", "test"}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("bank")
    ap.add_argument("--export")
    a = ap.parse_args()

    intents = {i["id"]: i for i in yaml.safe_load((ROOT / "framework/intents.yaml").read_text(encoding="utf-8"))["intents"]}
    rows = [json.loads(l) for l in Path(a.bank).read_text(encoding="utf-8").splitlines() if l.strip()]
    errors = []
    seen_id, seen_q = set(), {}
    for r in rows:
        rid = r.get("id", "?")
        for k in REQUIRED:
            if k not in r or r[k] in (None, ""):
                errors.append(f"{rid}: thiếu {k}")
        for it in [r.get("intent")] + r.get("intent_phu", []):
            if it not in intents:
                errors.append(f"{rid}: intent không có trong intents.yaml: {it}")
        if r.get("hanh_dong") not in HANH_DONG:
            errors.append(f"{rid}: hanh_dong không hợp lệ")
        if r.get("tap") not in TAP:
            errors.append(f"{rid}: tap không hợp lệ")
        if r.get("tap") == "test" and r.get("nguon_cau_hoi") == "tu_viet":
            errors.append(f"{rid}: câu tự viết không được nằm trong tập test")
        if rid in seen_id:
            errors.append(f"{rid}: trùng id")
        seen_id.add(rid)
        key = " ".join(r.get("cau_hoi", "").lower().split())
        if key in seen_q:
            errors.append(f"{rid}: trùng câu hỏi với {seen_q[key]}")
        seen_q[key] = rid
        if intents.get(r.get("intent"), {}).get("nguon_tra_loi") == "handoff" and r.get("hanh_dong") == "tra_loi":
            errors.append(f"{rid}: intent {r['intent']} luôn chuyển người nhưng hanh_dong=tra_loi")

    print(f"Tổng: {len(rows)} câu | lỗi: {len(errors)}")
    for e in errors:
        print("  - " + e)
    for field in ["nhom", "hanh_dong", "intent", "bien_the", "tap", "nguon_cau_hoi"]:
        print(f"\n{field}: " + ", ".join(f"{k}={v}" for k, v in Counter(r.get(field) for r in rows).most_common()))
    missing = [i for i in intents if i not in {r["intent"] for r in rows}]
    print("\nIntent chưa có câu nào:", missing or "không")
    flagged = [r["id"] for r in rows if r.get("ghi_chu") and "MÂU THUẪN" in r["ghi_chu"]]
    print("Câu có mâu thuẫn nguồn cần IH chốt:", flagged or "không")
    pub = [r for r in rows if r.get("de_xuat_cong_khai") and r.get("trang_thai_dap_an") == "ih_da_duyet"]
    print(f"Đề xuất công khai: {sum(bool(r.get('de_xuat_cong_khai')) for r in rows)} | đủ điều kiện xuất (IH đã duyệt): {len(pub)}")

    if a.export:
        if errors:
            print("Không xuất vì còn lỗi.")
            return 1
        out = Path(a.export)
        out.parent.mkdir(parents=True, exist_ok=True)
        with out.open("w", encoding="utf-8") as f:
            for r in pub:
                f.write(json.dumps({k: v for k, v in r.items() if k != "ghi_chu"}, ensure_ascii=False) + "\n")
        print(f"Đã xuất {len(pub)} câu -> {out}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
