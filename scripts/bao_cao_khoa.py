"""Báo cáo sau mỗi khóa và học thêm cho phiên bản kế tiếp.

python scripts/bao_cao_khoa.py --log data/private/phan_hoi/<workshop_id>.jsonl [--ten "Khóa 09/2026"]

1. Đọc phản hồi người duyệt đã ghi trong khóa (loại câu đúng, câu trả lời chuẩn).
2. Đo **máy đoán đúng loại câu bao nhiêu trên chính khóa này** — mô hình lúc đó chưa từng thấy các tin này, nên đây là một
   lần kiểm tra trên dữ liệu thật, mới, sau mỗi khóa.
3. Ghi cặp (câu hỏi, loại câu) vào data/private/hoc_them/<id>.jsonl và câu trả lời chuẩn vào data/private/cau_tra_loi_chuan/<id>.jsonl
   → phiên bản kế tiếp tự học thêm (CONFIG_V4 đọc mọi file trong hoc_them/).
4. Kiểm nhanh trước khi dùng: intent đúng (CV 5 fold) của dữ liệu cũ so với dữ liệu cũ + cặp mới; lớp an toàn không tự học.
5. Ghi một dòng vào reports/khoa/lich_su.json (chỉ số liệu, không có nội dung tin) và reports/khoa/<id>.md.
Khóa sau, "máy đoán đúng" của khóa mới cho biết việc học thêm có hiệu quả thật hay không.
"""
import argparse
import json
import random
import sys
import time
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from assistant.classifier import KnnClassifier  # noqa: E402
from assistant.pipeline import chuong_trinh_id  # noqa: E402
from scripts.cv_classifier import load  # noqa: E402


def cv_acc(rows, ex_t, ex_l, k=5, seed=20261210):
    idx = list(range(len(rows)))
    random.Random(seed).shuffle(idx)
    ok = 0
    for f in range(k):
        test = set(idx[f::k])
        tr = [rows[i] for i in idx if i not in test]
        clf = KnnClassifier(ex_t + [r["cau_hoi"] for r in tr], ex_l + [r["intent"] for r in tr])
        ok += sum(clf.rank(rows[i]["cau_hoi"])[0][0] == rows[i]["intent"] for i in test)
    return round(ok / len(rows), 3)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--log", required=True)
    ap.add_argument("--ten", default="")
    a = ap.parse_args()
    log = Path(a.log)
    recs = {}
    for l in log.open(encoding="utf-8"):
        if l.strip():
            r = json.loads(l)
            recs[r["cau_hoi"].strip().lower()] = r          # một câu hỏi nhận phản hồi nhiều lần: giữ lần cuối
    recs = list(recs.values())
    wid = recs[0].get("workshop") or log.stem
    co_loai = [r for r in recs if r.get("intent")]
    n = len(co_loai)
    by = Counter()
    for r in co_loai:
        by[(r["nhom"], not r["sua_loai"])] += 1
    nhom = sorted({r["nhom"] for r in co_loai})
    khoa = {"khoa": a.ten or wid, "workshop": wid, "ngay": time.strftime("%Y-%m-%d"),
            "so_tin_co_phan_hoi": n,
            "may_doan_dung_loai_cau": round(sum(not r["sua_loai"] for r in co_loai) / n, 3) if n else None,
            "theo_nhom": {g: f"{by[(g, True)]}/{by[(g, True)] + by[(g, False)]}" for g in nhom},
            "nhap_bi_sua": sum(bool(r.get("nhap_da_sua")) for r in recs),
            "cau_tra_loi_chuan_moi": sum(bool(r.get("luu_chuan")) for r in recs)}
    # cặp học thêm + câu trả lời chuẩn cho phiên bản kế tiếp
    out = ROOT / "data/private/hoc_them" / f"{wid}.jsonl"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("".join(json.dumps({"cau_hoi": r["cau_hoi"], "intent": r["intent"], "workshop": wid, "nguon": f"phan_hoi_{wid}"},
                                      ensure_ascii=False) + "\n" for r in co_loai), encoding="utf-8")
    ch = ROOT / "data/private/cau_tra_loi_chuan" / f"{wid}.jsonl"
    ch.parent.mkdir(parents=True, exist_ok=True)
    ch.write_text("".join(json.dumps({"workshop": wid, "chuong_trinh": chuong_trinh_id(wid), "cau_hoi": r["cau_hoi"], "tra_loi": r["tra_loi_chuan"], "intent": r["intent"],
                                      "nguon": f"phan_hoi_btc#{wid}"}, ensure_ascii=False) + "\n"
                          for r in recs if r.get("luu_chuan")), encoding="utf-8")
    # kiểm nhanh: dữ liệu cũ so với dữ liệu cũ + cặp mới (CV intent, kNN như v4)
    rows, ex_t, ex_l = load()
    others = [json.loads(l) for f in sorted((ROOT / "data/private/hoc_them").glob("*.jsonl")) if f != out
              for l in f.open(encoding="utf-8") if l.strip()]
    cu = rows + others
    khoa.update(cap_cau_hoi_moi=len(co_loai), du_lieu_hoc_truoc=len(cu) + len(ex_t), du_lieu_hoc_sau=len(cu) + len(co_loai) + len(ex_t),
                intent_cv_du_lieu_cu=cv_acc(cu, ex_t, ex_l), intent_cv_sau_khi_them=cv_acc(cu + co_loai, ex_t, ex_l))
    hist_p = ROOT / "reports/khoa/lich_su.json"
    hist_p.parent.mkdir(parents=True, exist_ok=True)
    hist = json.loads(hist_p.read_text(encoding="utf-8")) if hist_p.exists() else []
    hist = [h for h in hist if h["workshop"] != wid] + [khoa]
    hist_p.write_text(json.dumps(hist, ensure_ascii=False, indent=1), encoding="utf-8")
    md = [f"# Báo cáo {khoa['khoa']}", "", f"Ngày {khoa['ngay']}. Sinh bởi `scripts/bao_cao_khoa.py` (chỉ số liệu, không có nội dung tin).", "",
          "| Chỉ số | Giá trị |", "|---|---|",
          f"| Tin có phản hồi của người duyệt | {n} |",
          f"| Máy đoán đúng loại câu (trên tin mới của khóa) | {khoa['may_doan_dung_loai_cau']:.0%} |" if n else "| Máy đoán đúng loại câu | — |",
          *[f"| — nhóm {g} | {v} |" for g, v in khoa["theo_nhom"].items()],
          f"| Nháp bị người duyệt sửa | {khoa['nhap_bi_sua']} |",
          f"| Cặp câu hỏi mới để học | {khoa['cap_cau_hoi_moi']} |",
          f"| Câu trả lời chuẩn mới | {khoa['cau_tra_loi_chuan_moi']} |",
          f"| Dữ liệu học: trước → sau | {khoa['du_lieu_hoc_truoc']} → {khoa['du_lieu_hoc_sau']} |",
          f"| Intent đúng (CV): dữ liệu cũ → sau khi thêm | {khoa['intent_cv_du_lieu_cu']:.0%} → {khoa['intent_cv_sau_khi_them']:.0%} |", "",
          "Trước khi dùng phiên bản mới: chạy lại dò ngưỡng ngoài fold và kiểm 0 câu sức khỏe bị trả lời (như T4). "
          "Lớp an toàn không tự học: từ điển tầng khẩn cấp do người có chuyên môn duyệt."]
    (hist_p.parent / f"{wid}.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(json.dumps(khoa, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
