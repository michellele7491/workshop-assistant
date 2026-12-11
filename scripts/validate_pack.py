"""Kiểm tra gói workshop trước khi chạy.

Cách dùng:  python scripts/validate_pack.py packs/<workshop_id>/pack.yaml
Mã thoát:   0 = sẵn sàng chạy cho học viên; 1 = còn lỗi hoặc còn thiếu thông tin.
"""
import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
TODO = "TODO_IH"
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
TIME = re.compile(r"^\d{2}:\d{2}$")


def find_todos(node, path=""):
    if isinstance(node, dict):
        for k, v in node.items():
            yield from find_todos(v, f"{path}.{k}" if path else k)
    elif isinstance(node, list):
        for i, v in enumerate(node):
            yield from find_todos(v, f"{path}[{i}]")
    elif isinstance(node, str) and TODO in node:
        yield path


def main(pack_path: str) -> int:
    pack = yaml.safe_load(Path(pack_path).read_text(encoding="utf-8"))
    intents = yaml.safe_load((ROOT / "framework/intents.yaml").read_text(encoding="utf-8"))
    errors, missing = [], list(find_todos(pack))

    meta = pack.get("meta", {})
    if str(meta.get("phien_ban_intent")) != str(intents.get("phien_ban")):
        errors.append(f"phien_ban_intent {meta.get('phien_ban_intent')} khác intents.yaml {intents.get('phien_ban')}")

    ngay = pack.get("thoi_gian", {}).get("ngay", [])
    if len(ngay) != 3:
        errors.append(f"thoi_gian.ngay cần 3 ngày, đang có {len(ngay)}")
    for i, d in enumerate(ngay):
        if TODO in str(d):
            continue
        if not DATE.match(str(d.get("ngay", ""))):
            errors.append(f"thoi_gian.ngay[{i}].ngay phải dạng YYYY-MM-DD")
        for key in ("bat_dau", "ket_thuc"):
            if not TIME.match(str(d.get(key, ""))):
                errors.append(f"thoi_gian.ngay[{i}].{key} phải dạng HH:MM")
    if not missing and len(ngay) == 3 and [d["ngay"] for d in ngay] != sorted(d["ngay"] for d in ngay):
        errors.append("thoi_gian.ngay chưa theo thứ tự tăng dần")

    hinh_thuc = pack.get("hinh_thuc")
    if hinh_thuc not in (TODO, "offline", "online", "hybrid"):
        errors.append("hinh_thuc phải là offline | online | hybrid")
    skip = {"offline": "online", "online": "dia_diem"}.get(hinh_thuc)
    if skip:
        missing = [m for m in missing if not m.startswith(skip + ".")]

    an_toan = pack.get("an_toan", {})
    if an_toan.get("chu_de_nhay_cam") and not (an_toan.get("tuyen_bo") and an_toan.get("thong_diep_khan_cap")):
        errors.append("chu_de_nhay_cam=true nhưng thiếu tuyen_bo hoặc thong_diep_khan_cap")

    pack_dir = Path(pack_path).parent
    for f in pack.get("tai_lieu_noi_dung", []):
        if not (pack_dir / "docs" / f).exists():
            errors.append(f"tai_lieu_noi_dung: không thấy docs/{f}")

    ready = not errors and not missing and meta.get("trang_thai") == "da_duyet"
    print(f"Gói: {meta.get('workshop_id')}  |  trạng thái: {meta.get('trang_thai')}")
    print(f"Lỗi định dạng: {len(errors)}")
    for e in errors:
        print("  - " + e)
    print(f"Còn chờ IH cung cấp: {len(missing)} trường")
    for m in missing:
        print("  - " + m)
    print("=> SẴN SÀNG CHẠY" if ready else "=> CHƯA SẴN SÀNG (trợ lý sẽ chuyển người cho các trường còn thiếu)")
    return 0 if ready else 1


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    sys.exit(main(sys.argv[1]))
