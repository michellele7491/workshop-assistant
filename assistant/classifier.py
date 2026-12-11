"""Bộ phân loại intent học từ dữ liệu có nhãn (T4). Thuần numpy, chạy CPU, không cần thư viện mới.

- KnnClassifier: như v1–v3 — cosine TF-IDF tới từng câu mẫu, điểm intent = cosine lớn nhất.
- LogRegClassifier: hồi quy logistic đa lớp (softmax, L2) trên đặc trưng TF-IDF của assistant.text; điểm = xác suất.
Cả hai trả về [(intent, điểm)] đã sắp xếp giảm dần.
"""
import math
from collections import Counter

import numpy as np

from .text import TfidfIndex, features


class KnnClassifier:
    def __init__(self, texts, labels):
        self.labels = list(labels)
        self.index = TfidfIndex(texts)

    def rank(self, text):
        best = {}
        for s, lab in zip(self.index.query(text), self.labels):
            best[lab] = max(best.get(lab, 0.0), s)
        return sorted(best.items(), key=lambda x: -x[1])


class LogRegClassifier:
    def __init__(self, texts, labels, l2=1e-3, epochs=300, lr=0.5, min_df=1, seed=0):
        feats = [features(t) for t in texts]
        df = Counter(k for f in feats for k in f)
        self.vocab = {k: i for i, k in enumerate(sorted(k for k, v in df.items() if v >= min_df))}
        n = len(texts)
        self.idf = np.ones(len(self.vocab), dtype=np.float32)
        for k, i in self.vocab.items():
            self.idf[i] = math.log((1 + n) / (1 + df[k])) + 1
        self.classes = sorted(set(labels))
        X = np.stack([self._vec(f) for f in feats])
        y = np.array([self.classes.index(l) for l in labels])
        Y = np.eye(len(self.classes), dtype=np.float32)[y]
        # cân bằng lớp: lớp hiếm có trọng số lớn hơn
        cnt = Y.sum(0)
        w = (n / (len(self.classes) * np.maximum(cnt, 1)))[y][:, None]
        rng = np.random.default_rng(seed)
        self.W = rng.normal(0, 0.01, (X.shape[1], len(self.classes))).astype(np.float32)
        self.b = np.zeros(len(self.classes), dtype=np.float32)
        m_w = np.zeros_like(self.W); v_w = np.zeros_like(self.W); m_b = np.zeros_like(self.b); v_b = np.zeros_like(self.b)
        for t in range(1, epochs + 1):   # Adam, full batch
            P = self._softmax(X @ self.W + self.b)
            G = (P - Y) * w / n
            gw = X.T @ G + l2 * self.W
            gb = G.sum(0)
            m_w = 0.9 * m_w + 0.1 * gw; v_w = 0.999 * v_w + 0.001 * gw * gw
            m_b = 0.9 * m_b + 0.1 * gb; v_b = 0.999 * v_b + 0.001 * gb * gb
            a = lr * 0.05 * math.sqrt(1 - 0.999 ** t) / (1 - 0.9 ** t)
            self.W -= a * m_w / (np.sqrt(v_w) + 1e-8)
            self.b -= a * m_b / (np.sqrt(v_b) + 1e-8)

    @staticmethod
    def _softmax(z):
        z = z - z.max(1, keepdims=True)
        e = np.exp(z)
        return e / e.sum(1, keepdims=True)

    def _vec(self, f):
        v = np.zeros(len(self.vocab), dtype=np.float32)
        for k, c in f.items():
            i = self.vocab.get(k)
            if i is not None:
                v[i] = (1 + math.log(c)) * self.idf[i]
        nrm = np.linalg.norm(v)
        return v / nrm if nrm else v

    def rank(self, text):
        p = self._softmax((self._vec(features(text)) @ self.W + self.b)[None])[0]
        return sorted(zip(self.classes, p.tolist()), key=lambda x: -x[1])
