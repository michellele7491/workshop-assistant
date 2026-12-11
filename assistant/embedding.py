"""Chỉ mục embedding cho E3 (thay TF-IDF) và E4 (ONNX / INT8).

Backend: "torch" (sentence-transformers), "onnx"/"onnx-int8" (sentence-transformers + optimum), "ort" (onnxruntime
trực tiếp, file ONNX tự xuất — dùng khi optimum không tương thích với phiên bản transformers của môi trường).

Giao diện giống TfidfIndex: EmbeddingIndex(texts).query(text) -> danh sách cosine theo thứ tự texts.
Mô hình e5 cần tiền tố: 'query: ' cho câu hỏi và câu mẫu phân loại, 'passage: ' cho đoạn tài liệu.
"""
from functools import lru_cache

import numpy as np


class OrtEncoder:
    """Mã hóa bằng onnxruntime: tokenizer của mô hình gốc + mean pooling + chuẩn hóa L2 (giống pipeline e5 của
    sentence-transformers). model_dir chứa tokenizer và file ONNX xuất ra last_hidden_state."""

    def __init__(self, model_dir: str, onnx_file: str = "model.onnx", max_length: int = 512):
        import onnxruntime as ort
        from transformers import AutoTokenizer
        self.tok = AutoTokenizer.from_pretrained(model_dir)
        self.sess = ort.InferenceSession(f"{model_dir}/{onnx_file}", providers=["CPUExecutionProvider"])
        self.inputs = {i.name for i in self.sess.get_inputs()}
        self.max_length = max_length

    def encode(self, texts, normalize_embeddings=True, batch_size=32):
        out = []
        for i in range(0, len(texts), batch_size):
            enc = self.tok(texts[i:i + batch_size], padding=True, truncation=True, max_length=self.max_length,
                           return_tensors="np")
            feed = {k: v.astype(np.int64) for k, v in enc.items() if k in self.inputs}
            h = self.sess.run(None, feed)[0]
            m = enc["attention_mask"][..., None].astype(h.dtype)
            e = (h * m).sum(1) / np.clip(m.sum(1), 1e-9, None)
            if normalize_embeddings:
                e = e / np.linalg.norm(e, axis=1, keepdims=True)
            out.append(e)
        return np.concatenate(out)


@lru_cache(maxsize=4)
def load_model(model: str, backend: str = "torch", onnx_file: str = ""):
    if backend == "ort":
        return OrtEncoder(model, onnx_file or "model.onnx")
    from sentence_transformers import SentenceTransformer
    if backend == "torch":
        return SentenceTransformer(model, device="cpu")
    kwargs = {"file_name": onnx_file} if onnx_file else {}
    return SentenceTransformer(model, backend="onnx", model_kwargs=kwargs, device="cpu")


def encode(model, texts, prefix):
    return np.asarray(model.encode([prefix + t for t in texts], normalize_embeddings=True, batch_size=32))


class EmbeddingIndex:
    def __init__(self, texts, model="intfloat/multilingual-e5-small", role="passage", backend="torch", onnx_file=""):
        self.model = load_model(model, backend, onnx_file)
        self.doc_prefix = "passage: " if role == "passage" else "query: "
        self.mat = encode(self.model, texts, self.doc_prefix)

    def query(self, text):
        q = encode(self.model, [text], "query: ")[0]
        return (self.mat @ q).tolist()


def loo_threshold(texts, labels, model="intfloat/multilingual-e5-small", q=0.05, backend="torch", onnx_file=""):
    """Ngưỡng tin cậy cho bộ phân loại embedding, tính CHỈ trên câu train (leave-one-out):
    phân vị q của điểm top-1 ở những câu được phân loại đúng khi bỏ chính nó ra. Không nhìn bộ dev."""
    m = load_model(model, backend, onnx_file)
    X = encode(m, texts, "query: ")
    S = X @ X.T
    np.fill_diagonal(S, -1.0)
    ok_scores = []
    for i in range(len(texts)):
        best = {}
        for j, lab in enumerate(labels):
            best[lab] = max(best.get(lab, -1.0), S[i, j])
        lab, score = max(best.items(), key=lambda x: x[1])
        if lab == labels[i]:
            ok_scores.append(score)
    return float(np.quantile(ok_scores, q)), len(ok_scores), len(texts)
