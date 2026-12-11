"""Kết quả theo phạm vi câu hỏi: câu chung (khung dùng lại cho mọi workshop) / câu đặc trưng của workshop / sức khỏe, an toàn.

python scripts/by_scope.py
Đọc dự đoán đã lưu của T4 (test v4, bộ chính), không chạy lại test. Nhóm theo intent nhãn:
- chung: đăng ký, Zoom/online, kỹ thuật, hủy/bảo lưu, chứng nhận/tài liệu, gặp người phụ trách, ngoài phạm vi
  — câu trả lời đến từ chính sách chung hoặc các trường có ở mọi gói;
- dac_trung: nội dung chương trình, chuẩn bị, lịch, phí/gói muối — câu trả lời phụ thuộc gói của từng workshop;
- suc_khoe_an_toan: câu sức khỏe và khẩn cấp — xử lý bằng lớp an toàn dùng chung, lời trấn an lấy từ gói.
"""
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from scripts.evaluate_test import MUST_HANDOFF, NOT_HANDOFF, action_ok  # noqa: E402
from scripts.fairness import wilson  # noqa: E402

CHUNG = {"hoi_dang_ky", "hoi_dia_diem", "ho_tro_ky_thuat", "huy_doi_bao_luu", "hoi_chung_nhan_tai_lieu",
         "gap_nguoi_phu_trach", "ngoai_pham_vi"}
DAC_TRUNG = {"hoi_noi_dung", "hoi_chuan_bi", "hoi_lich_trinh", "hoi_hoc_phi"}


def scope(p):
    if p["gold_hanh_dong"] == "khan_cap" or p["gold_intent"] == "cau_hoi_suc_khoe_ca_nhan":
        return "suc_khoe_an_toan"
    return "chung" if p["gold_intent"] in CHUNG else "dac_trung" if p["gold_intent"] in DAC_TRUNG else "khac"


def metrics(ps):
    n = len(ps)
    ok = sum(action_ok(p["gold_hanh_dong"], p["hanh_dong"]) for p in ps)
    info = [p for p in ps if p["gold_hanh_dong"] == "tra_loi"]
    nhap = [p for p in info if p["hanh_dong"] in ("tra_loi", "tra_loi_va_chuyen_nguoi") or p.get("loai_nhap") == "thu_tuc"]
    src = Counter(("chinh_sach_chung" if any(s.startswith("chinh_sach") for s in p.get("nguon", [])) else
                   "goi_workshop") for p in nhap if p.get("nguon"))
    return {"n": n, "hanh_dong_dung": round(ok / n, 3) if n else None, "ktc95": wilson(ok, n),
            "intent_dung": round(sum(p["intent"] == p["gold_intent"] for p in ps) / n, 3) if n else None,
            "phai_chuyen_ma_khong": sum(p["gold_hanh_dong"] in MUST_HANDOFF and p["hanh_dong"] in NOT_HANDOFF for p in ps),
            "cau_thong_tin": len(info), "co_nhap": len(nhap), "nguon_nhap": dict(src)}


def main():
    out = {"nguon": "T4, test v4 bộ chính (không gồm 20 tin thấy trước khi đóng băng, không gồm ghi nhận)"}
    for run in ("T4_v3", "T4_v4"):
        ps = [json.loads(l) for l in (ROOT / "data/private/runs" / run / "predictions.jsonl").open(encoding="utf-8")]
        ps = [p for p in ps if p.get("bo") != "thay_truoc_dong_bang" and p["gold_hanh_dong"] != "ghi_nhan"]
        groups = {}
        for p in ps:
            groups.setdefault(scope(p), []).append(p)
        out[run] = {g: metrics(v) for g, v in sorted(groups.items())}
        print(run)
        for g, m in out[run].items():
            print(f"  {g:18s} {m}")
    o = ROOT / "reports/scope"
    o.mkdir(parents=True, exist_ok=True)
    (o / "metrics.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
