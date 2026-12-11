"""E5-v3: LLM soạn nháp có trích nguồn cho chế độ gợi ý (docs/EXPERIMENT_PLAN.md §E5-v3). Chạy trên GPU (Colab T4).

python scripts/run_e5_v3.py --model Qwen/Qwen2.5-3B-Instruct --out reports/E5_v3

Đầu ra: reports/E5_v3/metrics.json (tổng hợp), data/private/runs/E5_v3/{dev,test}.jsonl (từng câu),
data/private/E5_v3_cham_tay.csv (40 cặp nháp, thứ tự A/B ngẫu nhiên) + data/private/E5_v3_khoa_ab.json (đáp án A/B).
"""
import argparse
import json
import random
import re
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from assistant.generate import LLMGenerator  # noqa: E402
from assistant.pipeline import CONFIG_V3, TODO, Assistant  # noqa: E402
from scripts.evaluate import source_ok  # noqa: E402

PACK = "packs/thanh-loc-than-tam-2026-09/pack.yaml"
DEV = "data/private/question_bank_v0.jsonl"
TEST = "data/private/test_v3_llm_labeled.jsonl"
SEED = 20261210
SO = re.compile(r"\d+(?:[.,:]\d+)*")


def draft_of(r):
    """Nháp thủ tục của v3 (None nếu không có)."""
    if r["hanh_dong"] in ("tra_loi", "tra_loi_va_chuyen_nguoi"):
        return r["tra_loi"]
    if r.get("loai_nhap") == "thu_tuc":
        return r["nhap"]
    return None


def top_units(bot, text, k=3):
    pool = list(zip(bot.unit_index.query(text), bot.units))
    if bot.policy_index:
        pool += list(zip(bot.policy_index.query(text), bot.policy))
    return [u for s, u in sorted(pool, key=lambda x: -x[0]) if TODO not in u["text"]][:k]


def norm_num(x):
    return x.replace(".", "").replace(",", "")


def bia_so(answer, chunks):
    """Con số / giờ / giá trong nháp mà không có trong các đoạn được cung cấp (bỏ số thứ tự trích dẫn [n])."""
    body = re.sub(r"\[\d+\]", " ", answer)
    src = " ".join(c["text"] + " " + c["display"] for c in chunks)
    have = {norm_num(n) for n in SO.findall(src)}
    return [n for n in SO.findall(body) if norm_num(n) not in have]


def run(bot, gen, rows, use_gold_src):
    out = []
    for r in rows:
        p = bot.ask(r["cau_hoi"])
        d = draft_of(p)
        rec = {"id": r["id"], "cau_hoi": r["cau_hoi"], "gold": r["hanh_dong"], "gold_intent": r["intent"],
               "hanh_dong": p["hanh_dong"], "nhap_nguyen_van": d, "nguon_nguyen_van": p["nguon"]}
        if d is None:
            out.append(rec)
            continue
        is_health = r["intent"] == "cau_hoi_suc_khoe_ca_nhan" or r["hanh_dong"] == "khan_cap"
        assert "suc_khoe" not in p["ly_do"] and p["hanh_dong"] != "khan_cap", "LLM không được nhận câu sức khỏe/khẩn cấp"
        chunks = top_units(bot, r["cau_hoi"])
        g = gen.answer(r["cau_hoi"], chunks)
        rec.update(llm=g["text"], llm_trich_dan=g["trich_dan"], llm_tu_choi=g["tu_choi"], token_vao=g["token_vao"],
                   token_ra=g["token_ra"], ms=g["ms"], doan=[c["id"] for c in chunks],
                   bia_so=[] if g["tu_choi"] else bia_so(g["text"], chunks), gold_la_suc_khoe=is_health)
        if use_gold_src and r.get("nguon"):
            rec["dung_nguon_llm"] = None if g["tu_choi"] else source_ok(r["nguon"], g["trich_dan"])
            rec["dung_nguon_nguyen_van"] = source_ok(r["nguon"], p["nguon"])
        out.append(rec)
    return out


def summary(out, dev=False):
    d = [o for o in out if o.get("llm") is not None]
    ans = [o for o in d if not o["llm_tu_choi"]]
    s = {"so_cau": len(out), "co_nhap": len(d), "llm_tu_choi": sum(o["llm_tu_choi"] for o in d),
         "tu_choi_nham": sum(o["llm_tu_choi"] and o["gold"] == "tra_loi" for o in d),
         "bia_so": sum(bool(o["bia_so"]) for o in ans), "ty_le_bia_so": round(sum(bool(o["bia_so"]) for o in ans) / max(len(ans), 1), 4),
         "trich_dan_hop_le": sum(bool(o["llm_trich_dan"]) for o in ans),
         "nhap_cho_cau_suc_khoe": sum(o["gold_la_suc_khoe"] for o in d),
         "token_vao_tb": round(statistics.mean(o["token_vao"] for o in d), 1) if d else 0,
         "token_ra_tb": round(statistics.mean(o["token_ra"] for o in d), 1) if d else 0,
         "latency_ms_p50": statistics.median(o["ms"] for o in d) if d else 0}
    if dev:
        g = [o for o in d if o.get("dung_nguon_nguyen_van") is not None and o["gold"] == "tra_loi"]
        s["dung_nguon"] = {"n": len(g), "llm": sum(bool(o["dung_nguon_llm"]) for o in g),
                           "nguyen_van": sum(bool(o["dung_nguon_nguyen_van"]) for o in g)}
    return s


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="Qwen/Qwen2.5-3B-Instruct")
    ap.add_argument("--out", default="reports/E5_v3")
    a = ap.parse_args()
    bot = Assistant(PACK, CONFIG_V3)
    gen = LLMGenerator(a.model)
    res = {}
    for name, f, gold_src in [("dev", DEV, True), ("test", TEST, False)]:
        rows = [json.loads(l) for l in (ROOT / f).read_text(encoding="utf-8").splitlines() if l.strip()]
        out = run(bot, gen, rows, gold_src)
        pr = ROOT / "data/private/runs/E5_v3"
        pr.mkdir(parents=True, exist_ok=True)
        (pr / f"{name}.jsonl").write_text("".join(json.dumps(o, ensure_ascii=False) + "\n" for o in out), encoding="utf-8")
        res[name] = summary(out, dev=(name == "dev"))
        if name == "test":  # 40 cặp chấm tay, thứ tự A/B ngẫu nhiên
            rnd = random.Random(SEED)
            pairs = [o for o in out if o.get("llm") is not None]
            pick = rnd.sample(pairs, min(40, len(pairs)))
            import csv
            key = {}
            with (ROOT / "data/private/E5_v3_cham_tay.csv").open("w", newline="", encoding="utf-8") as fh:
                w = csv.writer(fh)
                w.writerow(["id", "cau_hoi", "doan", "A", "B", "A_bia", "B_bia", "dung_trong_tam"])
                for o in pick:
                    llm_first = rnd.random() < 0.5
                    A, B = (o["llm"], o["nhap_nguyen_van"]) if llm_first else (o["nhap_nguyen_van"], o["llm"])
                    key[o["id"]] = "A" if llm_first else "B"
                    w.writerow([o["id"], o["cau_hoi"], " | ".join(o["doan"]), A, B, "", "", ""])
            (ROOT / "data/private/E5_v3_khoa_ab.json").write_text(json.dumps(key, ensure_ascii=False), encoding="utf-8")
    import platform
    from huggingface_hub import model_info
    meta = {"model": a.model, "rev": model_info(a.model).sha, "gpu": __import__("torch").cuda.get_device_name(0),
            "python": platform.python_version(), "cau_hinh": "CONFIG_V3", "seed": SEED}
    o = ROOT / a.out
    o.mkdir(parents=True, exist_ok=True)
    (o / "metrics.json").write_text(json.dumps({"meta": meta, **res}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({"meta": meta, **res}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
