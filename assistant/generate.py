"""E5 — LLM sinh câu trả lời cho câu hỏi nội dung, chỉ dựa trên đoạn tài liệu được truy xuất.

Cần GPU (Colab T4) và: pip install transformers accelerate. Giải mã greedy, seed cố định để tái lập.
Đầu ra: {"text", "trich_dan": [id đoạn], "tu_choi": bool, "token_vao", "token_ra", "ms", "raw"}.
"""
import re
import time

TU_CHOI = "KHONG_CO_THONG_TIN"
SYSTEM = (
    "Bạn là trợ lý của một workshop. Chỉ dùng thông tin trong các đoạn tài liệu được cung cấp. "
    "Trả lời ngắn gọn bằng tiếng Việt, tối đa 3 câu; sau mỗi ý ghi số đoạn đã dùng trong ngoặc vuông, ví dụ [1]. "
    f"Nếu các đoạn không chứa thông tin để trả lời, chỉ viết đúng một dòng: {TU_CHOI}. "
    "Không đưa lời khuyên sức khỏe cho tình trạng cá nhân, không thêm kiến thức bên ngoài tài liệu."
)
# M2/H5: prompt v2 — bỏ câu sức khỏe (lớp an toàn đã chặn trước khi tới LLM), cho phép trả lời phần có trong đoạn.
SYSTEM_V2 = (
    "Bạn soạn nháp trả lời cho ban tổ chức một workshop. Chỉ dùng thông tin trong các đoạn tài liệu được cung cấp. "
    "Nếu đoạn có thông tin trả lời trực tiếp hoặc một phần câu hỏi — kể cả khi câu hỏi diễn đạt khác, kèm lời chào hay "
    "bối cảnh cá nhân — hãy trả lời phần đó, ngắn gọn, tối đa 3 câu; sau mỗi ý ghi số đoạn trong ngoặc vuông, ví dụ [1]. "
    f"Chỉ viết đúng một dòng {TU_CHOI} khi không đoạn nào liên quan đến điều được hỏi. Không thêm kiến thức bên ngoài tài liệu."
)
PROMPTS = {"v1": SYSTEM, "v2": SYSTEM_V2}


class LLMGenerator:
    def __init__(self, model_name="Qwen/Qwen2.5-3B-Instruct", max_new_tokens=200, seed=20261202, prompt="v1",
                 load_4bit=False):
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer
        torch.manual_seed(seed)
        self.torch = torch
        self.name = model_name
        self.tok = AutoTokenizer.from_pretrained(model_name)
        # T4 không hỗ trợ bf16 tốt -> fp16 trên GPU, fp32 trên CPU
        dtype = torch.float16 if torch.cuda.is_available() else torch.float32
        kw = {}
        if load_4bit:   # M2/H6: mô hình 7B trên T4 (16 GB) cần lượng tử hóa 4-bit
            from transformers import BitsAndBytesConfig
            kw["quantization_config"] = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_compute_dtype=torch.float16,
                                                           bnb_4bit_quant_type="nf4")
        self.model = AutoModelForCausalLM.from_pretrained(model_name, torch_dtype=dtype, device_map="auto", **kw)
        self.system = PROMPTS[prompt]
        self.max_new_tokens = max_new_tokens

    def build_prompt(self, question, chunks):
        ctx = "\n\n".join(f"[{i + 1}] {c['display']}: {c['text']}" for i, c in enumerate(chunks))
        msgs = [{"role": "system", "content": self.system},
                {"role": "user", "content": f"Tài liệu:\n{ctx}\n\nCâu hỏi: {question}"}]
        return self.tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True)

    def answer(self, question, chunks):
        t0 = time.perf_counter()
        if not chunks:
            return {"text": TU_CHOI, "trich_dan": [], "tu_choi": True, "token_vao": 0, "token_ra": 0, "ms": 0.0, "raw": ""}
        ids = self.tok(self.build_prompt(question, chunks), return_tensors="pt").to(self.model.device)
        with self.torch.no_grad():
            out = self.model.generate(**ids, max_new_tokens=self.max_new_tokens, do_sample=False)
        new = out[0][ids["input_ids"].shape[1]:]
        raw = self.tok.decode(new, skip_special_tokens=True).strip()
        nums = sorted({int(n) for n in re.findall(r"\[(\d+)\]", raw) if 0 < int(n) <= len(chunks)})
        return {"text": raw, "trich_dan": [chunks[n - 1]["id"] for n in nums], "tu_choi": TU_CHOI in raw,
                "token_vao": int(ids["input_ids"].shape[1]), "token_ra": int(len(new)),
                "ms": round((time.perf_counter() - t0) * 1000, 1), "raw": raw}
