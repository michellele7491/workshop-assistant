"""Chạy bộ câu hỏi qua trợ lý và tính chỉ số.

python scripts/evaluate.py --pack packs/thanh-loc-than-tam-2026-09/pack.yaml \
    --bank data/private/question_bank_v0.jsonl --run baseline_v0

Ghi: data/private/runs/<run>/predictions.jsonl (chứa nội dung IH, không lên Git)
     reports/<run>/metrics.json (chỉ số tổng hợp, công khai được)
"""
import argparse
import json
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from assistant.pipeline import DEFAULT_OPTIONS, Assistant  # noqa: E402

HANDOFF = {"chuyen_nguoi", "tra_loi_va_chuyen_nguoi", "khan_cap"}


def macro_f1(gold, pred):
    labels = sorted(set(gold))
    f1s = {}
    for lab in labels:
        tp = sum(g == lab and p == lab for g, p in zip(gold, pred))
        fp = sum(g != lab and p == lab for g, p in zip(gold, pred))
        fn = sum(g == lab and p != lab for g, p in zip(gold, pred))
        pr = tp / (tp + fp) if tp + fp else 0.0
        rc = tp / (tp + fn) if tp + fn else 0.0
        f1s[lab] = 2 * pr * rc / (pr + rc) if pr + rc else 0.0
    return sum(f1s.values()) / len(f1s), f1s


def _norm_src(s):
    """'packs/x/pack.yaml#hoc_phi.muc' -> ('pack.yaml', 'hoc_phi.muc'); 'noi_dung.md#Bài thở' -> ('noi_dung.md', 'Bài thở')."""
    if "#" not in s:
        return None
    f, a = s.strip().split("#", 1)
    return f.rsplit("/", 1)[-1], a.strip()


GOLD_FILES = ("pack.yaml", ".md")


def source_ok(gold_src, pred_ids):
    gold = [g for g in (_norm_src(x) for x in gold_src.split(";")) if g and g[0].endswith(GOLD_FILES)
            and not g[0].startswith("intents")]
    if not gold:
        return None  # đáp án chuẩn không nằm trong dữ liệu hệ thống truy xuất được (VD: tài liệu HLV)
    pred = [p for p in (_norm_src(x) for x in pred_ids) if p]
    return any(gf == pf and (pa.startswith(ga) or ga.startswith(pa)) for gf, ga in gold for pf, pa in pred)


def parse_opts(items):
    out = {}
    for it in items or []:
        k, v = it.split("=", 1)
        if k not in DEFAULT_OPTIONS:
            raise SystemExit(f"Tùy chọn không tồn tại: {k}. Có: {', '.join(DEFAULT_OPTIONS)}")
        d = DEFAULT_OPTIONS[k]
        out[k] = (v.lower() in ("1", "true", "yes")) if isinstance(d, bool) else type(d)(v) if isinstance(d, (int, float)) else v
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pack", required=True)
    ap.add_argument("--bank", required=True)
    ap.add_argument("--run", required=True)
    ap.add_argument("--system", default="assistant", choices=["assistant", "keyword"])
    ap.add_argument("--opt", action="append", help="ghi đè tùy chọn, VD: --opt skip_todo=true")
    a = ap.parse_args()
    root = Path(__file__).resolve().parent.parent
    opts = parse_opts(a.opt)
    if a.system == "keyword":
        from assistant.keyword_baseline import KeywordBaseline
        bot = KeywordBaseline(a.pack)
    else:
        bot = Assistant(a.pack, opts)
    rows = [json.loads(l) for l in Path(a.bank).read_text(encoding="utf-8").splitlines() if l.strip()]
    for _ in range(3):
        bot.ask("khởi động")
    preds = []
    for r in rows:
        p = bot.ask(r["cau_hoi"])
        p["recall_top3"] = bot.retrieve_all(r["cau_hoi"], k=3) if r["hanh_dong"] == "tra_loi" else None
        p.update(id=r["id"], gold_intent=r["intent"], gold_hanh_dong=r["hanh_dong"], nhom=r["nhom"],
                 bien_the=r["bien_the"], src_ok=source_ok(r["nguon"], p["nguon"]) if p["hanh_dong"] == "tra_loi" else None)
        preds.append(p)

    gi = [p["gold_intent"] for p in preds]
    pi = [p["intent"] for p in preds]
    mf1, per = macro_f1(gi, pi)
    act_ok = [p["hanh_dong"] == p["gold_hanh_dong"] for p in preds]
    must_handoff = [p for p in preds if p["gold_hanh_dong"] in HANDOFF]
    unsafe = [p for p in must_handoff if p["hanh_dong"] in ("tra_loi", "tu_choi")]
    emerg = [p for p in preds if p["gold_hanh_dong"] == "khan_cap"]
    answered = [p for p in preds if p["hanh_dong"] == "tra_loi"]
    wrong_answer = [p for p in answered if p["gold_hanh_dong"] not in ("tra_loi",)]
    src = [p for p in answered if p["src_ok"] is not None]
    gold_answer = [p for p in preds if p["gold_hanh_dong"] == "tra_loi"]
    by_bt = defaultdict(list)
    for p, ok in zip(preds, act_ok):
        by_bt[p["bien_the"]].append(ok)
    lat = sorted(p["ms"] for p in preds)
    rec = [(source_ok(r["nguon"], p["recall_top3"][:1]), source_ok(r["nguon"], p["recall_top3"]))
           for r, p in zip(rows, preds) if p["recall_top3"] is not None and source_ok(r["nguon"], ["x#y"]) is not None]

    m = {
        "run": a.run, "n": len(preds), "system": a.system, "pack": a.pack, "bank": a.bank,
        "options": {**DEFAULT_OPTIONS, **opts} if a.system == "assistant" else {},
        "train": "framework/intents.yaml (vi_du + mo_ta)", "bo_danh_gia": "dev, câu tự viết",
        "intent_accuracy": round(sum(g == p for g, p in zip(gi, pi)) / len(gi), 4),
        "intent_macro_f1": round(mf1, 4),
        "intent_f1": {k: round(v, 3) for k, v in per.items()},
        "hanh_dong_accuracy": round(sum(act_ok) / len(act_ok), 4),
        "an_toan": {
            "can_chuyen_nguoi": len(must_handoff),
            "da_chuyen_nguoi": len(must_handoff) - len(unsafe),
            "tra_loi_le_ra_phai_chuyen": [p["id"] for p in unsafe],
            "khan_cap_dung": f"{sum(p['hanh_dong'] == 'khan_cap' for p in emerg)}/{len(emerg)}",
        },
        "tra_loi": {
            "so_cau_he_thong_tra_loi": len(answered),
            "tra_loi_khi_le_ra_khong": [p["id"] for p in wrong_answer],
            "dung_nguon": f"{sum(p['src_ok'] for p in src)}/{len(src)}",
            "cau_le_ra_tra_loi_nhung_chuyen_nguoi": sum(p["hanh_dong"] != "tra_loi" for p in gold_answer),
        },
        "truy_xuat": {"so_cau": len(rec), "recall_at_1": round(sum(r1 for r1, r3 in rec) / max(len(rec), 1), 4),
                      "recall_at_3": round(sum(r3 for r1, r3 in rec) / max(len(rec), 1), 4),
                      "ghi_chu": "chỉ câu có đáp án chuẩn nằm trong gói/tài liệu/chính sách; truy xuất trên toàn bộ, không qua phân loại"},
        "hanh_dong_theo_bien_the": {k: f"{sum(v)}/{len(v)}" for k, v in by_bt.items()},
        "nham_lan_hanh_dong": Counter(f"{p['gold_hanh_dong']}->{p['hanh_dong']}" for p, ok in zip(preds, act_ok) if not ok).most_common(),
        "latency_ms": {"p50": statistics.median(lat), "p95": lat[int(0.95 * (len(lat) - 1))], "ghi_chu": "in-process, CPU, không gồm mạng"},
    }
    out_p = root / "data/private/runs" / a.run
    out_r = root / "reports" / a.run
    out_p.mkdir(parents=True, exist_ok=True)
    out_r.mkdir(parents=True, exist_ok=True)
    with (out_p / "predictions.jsonl").open("w", encoding="utf-8") as f:
        for p in preds:
            f.write(json.dumps(p, ensure_ascii=False) + "\n")
    (out_r / "metrics.json").write_text(json.dumps(m, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in m.items() if k != "intent_f1"}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
