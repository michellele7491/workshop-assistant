"""O1: tối ưu suy luận cho chính cấu hình sản phẩm (v4). Chỉ mục đảo ngược cho TF-IDF thay vì duyệt mọi câu đã học.

python scripts/bench_o1.py
Kiểm (1) quyết định giống hệt lần chạy T4_v4 đã lưu, (2) latency trước/sau trên 609 câu dev v4 + 216 câu test v4.
"""
import json
import statistics
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from assistant.pipeline import CONFIG_V4, Assistant  # noqa: E402
from assistant.text import TfidfIndex  # noqa: E402

PACK = "packs/thanh-loc-than-tam-2026-09/pack.yaml"


def run(bot, texts):
    lat, outs = [], []
    for t in texts:
        t0 = time.perf_counter()
        o = bot.ask(t)
        lat.append((time.perf_counter() - t0) * 1000)
        outs.append(o)
    lat.sort()
    return outs, {"p50": round(statistics.median(lat), 2), "p95": round(lat[int(0.95 * (len(lat) - 1))], 2)}


def main():
    dev = [json.loads(l)["cau_hoi"] for l in (ROOT / "data/private/dev_v4_labeled.jsonl").open(encoding="utf-8")]
    saved = [json.loads(l) for l in (ROOT / "data/private/runs/T4_v4/predictions.jsonl").open(encoding="utf-8")]
    texts = dev + [p["cau_hoi"] for p in saved]
    bot = Assistant(PACK, CONFIG_V4)
    for _ in range(3):
        bot.ask("khởi động")
    new, lat_new = run(bot, texts)
    TfidfIndex.query, TfidfIndex._q = TfidfIndex.query_brute, TfidfIndex.query   # đổi về cách gốc
    old, lat_old = run(bot, texts)
    TfidfIndex.query = TfidfIndex._q
    keys = ("intent", "hanh_dong", "nguon", "nhap", "loai_nhap", "ly_do")
    diff_old_new = sum(any(a.get(k) != b.get(k) for k in keys) for a, b in zip(old, new))
    t4 = new[len(dev):]
    diff_saved = sum(any(a.get(k) != b.get(k) for k in ("intent", "hanh_dong", "nguon", "nhap")) for a, b in zip(t4, saved))
    diem = max(abs((a["diem"] or 0) - (b["diem"] or 0)) for a, b in zip(old, new))
    res = {"n": len(texts), "truoc_duyet_moi_cau": lat_old, "sau_chi_muc_dao": lat_new,
           "tang_toc_p50": round(lat_old["p50"] / lat_new["p50"], 2), "quyet_dinh_khac_nhau": diff_old_new,
           "khac_lan_chay_T4_v4_da_luu": diff_saved, "chenh_diem_lon_nhat": diem,
           "ghi_chu": "in-process, CPU máy phát triển; cùng tiến trình, cùng thứ tự câu"}
    o = ROOT / "reports/O1_inverted_index"
    o.mkdir(parents=True, exist_ok=True)
    (o / "metrics.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(res, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
