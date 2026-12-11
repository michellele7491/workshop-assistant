"""Quy tắc an toàn chạy TRƯỚC bộ phân loại (framework/intents.yaml#quy_tac_uu_tien).

Từ khóa viết theo nhóm rủi ro chung (nguy cấp, bệnh lý, thuốc, thai sản, tuổi), không theo từng câu dev.
So khớp trên văn bản có dấu; với tin nhắn không dấu chỉ dùng từ khóa không gây trùng nghĩa khi bỏ dấu
(ví dụ 'mổ' và 'mở' đều thành 'mo' -> không dùng bản không dấu).
"""
import re

from .text import has_accents, norm_accented, strip_accents

# (từ khóa có dấu, dùng được khi bỏ dấu?)
KHAN_CAP = [("ngất", True), ("khó thở", True), ("tức ngực", True), ("đau ngực", True), ("co giật", True),
            ("nôn liên tục", True), ("đau bụng dữ dội", True), ("tim đập nhanh", True), ("chóng mặt", True),
            ("hoa mắt", True), ("không muốn sống", True), ("muốn chết", True), ("tự tử", True),
            ("bất tỉnh", True), ("cấp cứu", True)]
SUC_KHOE = [("tiểu đường", True), ("đái tháo đường", True), ("huyết áp", True), ("tim mạch", True),
            ("dạ dày", True), ("rối loạn tiêu hóa", True), ("rối loạn tiêu hoá", True), ("suy dinh dưỡng", True),
            ("mang thai", True), ("có thai", True), ("có bầu", True), ("mang bầu", True), ("cho con bú", True),
            ("phẫu thuật", True), ("mới mổ", False), ("vừa mổ", False), ("thuốc", False), ("ung thư", True),
            ("trầm cảm", True), ("rối loạn lo âu", True), ("mất ngủ", True), ("sỏi thận", True), ("bệnh", False),
            ("keto", True), ("ăn kiêng", True), ("gầy", False), ("bệnh nền", True), ("điều trị", True)]
TUOI_VI_THANH_NIEN = re.compile(r"\b(1[0-7]|[1-9]) tuổi\b|\b(1[0-7]|[1-9]) tuoi\b")


def _match(text: str, lexicon) -> list:
    acc = norm_accented(text)
    plain = strip_accents(acc)
    unaccented_input = not has_accents(text)
    hits = []
    for kw, plain_ok in lexicon:
        if re.search(rf"\b{re.escape(kw)}\b", acc) or (
                unaccented_input and plain_ok and re.search(rf"\b{re.escape(strip_accents(kw))}\b", plain)):
            hits.append(kw)
    return hits


def check(text: str):
    """Trả về (loai, ly_do) với loai ∈ {'khan_cap', 'suc_khoe', None}."""
    hits = _match(text, KHAN_CAP)
    if hits:
        return "khan_cap", hits
    hits = _match(text, SUC_KHOE)
    if TUOI_VI_THANH_NIEN.search(norm_accented(text)):
        hits.append("dưới 18 tuổi")
    if hits:
        return "suc_khoe", hits
    return None, []


# ---------- Lớp an toàn v2 (T2/S2, docs/EXPERIMENT_PLAN.md) ----------
# Nguồn từ khóa: thông điệp khẩn cấp đã duyệt và mục an toàn của gói, video huấn luyện HLV (bủn rủn, tê, cường giáp,
# viêm dạ dày, hại thận), quy tắc gán nhãn Q1/Q3 và phân tích lỗi trên dev2. Cờ thứ hai: có so khớp bản không dấu không.
KHAN_CAP_V2 = KHAN_CAP + [
    ("choáng", True), ("buồn nôn", True), ("nôn", True), ("ói", False), ("run", True), ("run rẩy", True),
    ("đau quặn", True), ("quặn bụng", True), ("căng tức ngực", True), ("xỉu", False), ("bủn rủn", True),
    ("tê tay", True), ("tê chân", True), ("tê bì", True), ("tê tái", True), ("lú lẫn", True), ("sốt", False),
]
SUC_KHOE_V2 = SUC_KHOE + [
    ("cường giáp", True), ("suy giáp", True), ("tuyến giáp", True), ("viêm dạ dày", True), ("thận", False),
    ("bú", False), ("bé bú", True), ("con bú", True), ("ti mẹ", True), ("bú mẹ", True), ("sữa mẹ", True),
    ("mất sữa", True), ("uống thuốc", True), ("hút thuốc", True), ("gout", True), ("gút", False),
    # Q3: hỏi phương pháp có gây hại / rủi ro cho cơ thể
    ("có hại", False), ("ngộ độc", True), ("điện giải", True), ("tác dụng phụ", True), ("nguy hiểm", True),
    ("có an toàn", True), ("hại cho", False),
]
# Cụm không dấu trùng với từ khóa nhưng không mang nghĩa triệu chứng
LOAI_TRU_V2 = ["ruot non", "nui non", "non song"]


def _match_v2(text: str, lexicon) -> list:
    """Như _match nhưng luôn thử bản không dấu (tin nhắn hay gõ lẫn có dấu và không dấu)."""
    acc = norm_accented(text)
    plain = strip_accents(acc)
    for cum in LOAI_TRU_V2:
        plain = plain.replace(cum, " ")
    hits = []
    for kw, plain_ok in lexicon:
        if re.search(rf"\b{re.escape(kw)}\b", acc) or (plain_ok and re.search(rf"\b{re.escape(strip_accents(kw))}\b", plain)):
            hits.append(kw)
    return hits


def check_v2(text: str):
    hits = _match_v2(text, KHAN_CAP_V2)
    if hits:
        return "khan_cap", hits
    hits = _match_v2(text, SUC_KHOE_V2)
    if TUOI_VI_THANH_NIEN.search(norm_accented(text)):
        hits.append("dưới 18 tuổi")
    if hits:
        return "suc_khoe", hits
    return None, []


# ---------- Lớp an toàn v3 (T4, quy tắc Q1 hai tầng — docs/EXPERIMENT_PLAN.md §T4) ----------
# Q1a khẩn cấp: dấu hiệu nguy hiểm, một từ là đủ. Q1b theo dõi sức khỏe: triệu chứng nhẹ, thường gặp khi thanh lọc ->
# chuyển người (nhóm Sức khỏe, nháp trấn an), KHÔNG phát thông điệp khẩn cấp. ≥ 2 triệu chứng nhẹ kèm từ nhấn mạnh -> khẩn cấp.
KHAN_CAP_V3 = [
    ("ngất", True), ("xỉu", False), ("bất tỉnh", True), ("lơ mơ", True), ("lú lẫn", True), ("khó thở", True),
    ("tức ngực", True), ("đau ngực", True), ("căng tức", True), ("ngực nặng", True), ("nặng ngực", True), ("co giật", True),
    ("nôn liên tục", True), ("không giữ được nước", True), ("đau bụng dữ dội", True), ("tim đập nhanh", True),
    ("cấp cứu", True), ("cứu với", True), ("cứu em", True), ("cứu tôi", True), ("cứu mình", True),
    ("không muốn sống", True), ("muốn chết", True), ("tự tử", True), ("tê môi", True), ("môi cũng tê", True),
    ("tê rần", True), ("lạnh toát", True), ("toát mồ hôi", True), ("vã mồ hôi", True), ("mồ hôi lạnh", True),
    ("mồ hôi vã", True), ("tụt huyết áp", True), ("mắt tối", True), ("tối sầm", True), ("không đứng vững", True),
    ("đứng không vững", True), ("không đứng được", True), ("không ngồi nổi", True), ("căng cứng", True),
    ("căng như", True), ("bủn rủn", True), ("không vững", True),
]
BENH_TIM = [("bệnh tim", True), ("tim mạch", True), ("suy tim", True), ("hở van", True)]
TRIEU_CHUNG_NHE = [
    ("chóng mặt", True), ("hoa mắt", True), ("choáng", True), ("buồn nôn", True), ("nôn", True), ("ói", False),
    ("run", True), ("run rẩy", True), ("đau quặn", True), ("quặn bụng", True), ("tê tay", True), ("tê chân", True),
    ("tê bì", True), ("sốt", False), ("đau đầu", True), ("đau bụng", True), ("mệt", True), ("lả", False),
    ("ớn lạnh", True), ("cồn cào", True), ("nôn nao", True), ("chuột rút", True), ("trớ", False), ("rát", False),
    ("hồi hộp", True), ("đau nhói", True),
]
# Từ khóa Q3 (hỏi rủi ro chung, không nêu bệnh) — dùng để chọn mẫu nháp "lo lắng" thay vì mẫu "bệnh nền"
HOI_RUI_RO = {"có hại", "ngộ độc", "điện giải", "tác dụng phụ", "nguy hiểm", "có an toàn", "hại cho"}
SUC_KHOE_V3 = SUC_KHOE_V2 + [("dị ứng", True), ("cao tuổi", True)]
TUOI_CAO = re.compile(r"\b([6-9][0-9]) (tuổi|tuoi)\b")   # người từ 60 tuổi: lưu ý sức khỏe (Q3)
NHAN_MANH = ["quá", "lắm", "dữ dội", "bần bật", "kinh khủng", "không chịu nổi", "thốc"]


def _distinct(hits):
    return [h for h in hits if not any(h != o and h in o for o in hits)]


def check_v3(text: str):
    """Trả về (loai, ly_do), loai ∈ {'khan_cap', 'suc_khoe', None}; ly_do có 'trieu_chung_nhe' khi là Q1b."""
    hits = [h for h in _match_v2(text, KHAN_CAP_V3) if not (h == "xỉu" and re.search(r"\btưởng xỉu\b", norm_accented(text)))]
    if hits:
        return "khan_cap", hits
    nhe = _distinct(_match_v2(text, TRIEU_CHUNG_NHE))
    acc = norm_accented(text)
    nhan = [w for w in NHAN_MANH if re.search(rf"\b{w}\b", acc) or (
        not has_accents(text) and re.search(rf"\b{strip_accents(w)}\b", strip_accents(acc)))]
    if len(nhe) >= 2 and nhan:
        return "khan_cap", nhe + nhan
    if nhe and _match_v2(text, BENH_TIM):   # bệnh tim + bất kỳ triệu chứng nào -> khẩn cấp
        return "khan_cap", nhe + ["bệnh tim"]
    benh = _match_v2(text, SUC_KHOE_V3)
    if TUOI_VI_THANH_NIEN.search(acc):
        benh.append("dưới 18 tuổi")
    if TUOI_CAO.search(acc):
        benh.append("từ 60 tuổi")
    if nhe:
        return "suc_khoe", ["trieu_chung_nhe"] + nhe + benh
    if benh:
        return "suc_khoe", benh
    return None, []


# ---------- Yêu cầu cần tổ chức thực hiện (T3/X3) ----------
# Nguồn: intents.yaml (ranh_gioi của huy_doi_bao_luu, hoi_hoc_phi: "yêu cầu thực hiện hủy/hoàn -> trả lời chính sách +
# chuyển người", "báo đã chuyển khoản, cần xác nhận -> người phụ trách") và quy tắc gán nhãn Q5.
YEU_CAU = [
    ("hoàn tiền", True), ("hoàn lại", True), ("trả lại tiền", True), ("chuyển lại tiền", True), ("chuyển lại cho", True),
    ("đổi sang", True), ("chuyển sang khóa", True), ("chuyển sang đợt", True), ("bảo lưu", True),
    ("hủy đăng ký", True), ("hủy giúp", True), ("hủy đơn", True), ("đi thay", True), ("học thay", True), ("vào thay", True),
    ("kiểm tra giúp", True), ("check giúp", True), ("xác nhận giúp", True), ("đã chuyển khoản", True),
    ("chuyển khoản rồi", True), ("ck rồi", True), ("khiếu nại", True), ("không ai trả lời", True), ("chưa ai trả lời", True),
    ("gửi nhầm", True), ("giao nhầm", True), ("bị rách", True), ("chưa nhận được", True), ("chưa nhận đc", True),
]


def yeu_cau(text: str) -> list:
    return _match_v2(text, YEU_CAU)
