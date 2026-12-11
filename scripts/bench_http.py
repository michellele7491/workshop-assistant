"""Đo latency qua HTTP loopback: 5 request khởi động + N request tuần tự, 3 câu cố định.

python scripts/bench_http.py --pack packs/demo-ngu-ngon/pack.yaml --n 50 --run latency_http
"""
import argparse
import json
import platform
import statistics
import sys
import threading
import time
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import app.server as srv  # noqa: E402
from assistant.pipeline import Assistant  # noqa: E402

CAU = ["Học phí bao nhiêu ạ?", "Em bị tiểu đường có học được không?", "Ngày 2 học những gì?"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pack", default="packs/demo-ngu-ngon/pack.yaml")
    ap.add_argument("--n", type=int, default=50)
    ap.add_argument("--run", default="latency_http")
    ap.add_argument("--opt", action="append")
    a = ap.parse_args()
    opts = dict(o.split("=", 1) for o in (a.opt or []))
    opts = {k: (v.lower() == "true") if v.lower() in ("true", "false") else v for k, v in opts.items()}
    t0 = time.perf_counter()
    srv.BOT = Assistant(str(ROOT / a.pack), opts)
    startup_ms = (time.perf_counter() - t0) * 1000
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), srv.Handler)
    url = f"http://127.0.0.1:{httpd.server_address[1]}/api/ask"
    threading.Thread(target=httpd.serve_forever, daemon=True).start()

    def call(q):
        req = urllib.request.Request(url, data=json.dumps({"message": q}).encode(), headers={"Content-Type": "application/json"})
        s = time.perf_counter()
        with urllib.request.urlopen(req) as r:
            r.read()
        return (time.perf_counter() - s) * 1000

    for i in range(5):
        call(CAU[i % 3])
    lat = sorted(call(CAU[i % 3]) for i in range(a.n))
    httpd.shutdown()
    m = {"run": a.run, "pack": a.pack, "options": opts, "n": a.n, "khoi_dong_ms": round(startup_ms, 1),
         "p50_ms": round(statistics.median(lat), 2), "p95_ms": round(lat[int(0.95 * (len(lat) - 1))], 2),
         "max_ms": round(lat[-1], 2), "may": f"{platform.system()} {platform.machine()}, Python {platform.python_version()}",
         "ghi_chu": "HTTP loopback, tuần tự, không gồm mạng thật; máy đo là máy ảo phát triển, không phải máy chủ triển khai"}
    out = ROOT / "reports" / a.run
    out.mkdir(parents=True, exist_ok=True)
    (out / "metrics.json").write_text(json.dumps(m, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(m, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
