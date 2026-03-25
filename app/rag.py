import json
import os
from typing import Dict, List, Any

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
import faiss


class RagIndex:
    def __init__(self, data_path: str):
        self.data_path = data_path
        self.docs: List[Dict[str, Any]] = []
        self.vectorizer = None
        self.index = None
        self._ready = False
        self._load_and_build()

    @property
    def is_ready(self) -> bool:
        return self._ready

    def _load_and_build(self) -> None:
        if not os.path.exists(self.data_path):
            return
        with open(self.data_path, "r", encoding="utf-8") as f:
            self.docs = json.load(f)
        if not self.docs:
            return
        texts = [self._doc_to_text(d) for d in self.docs]
        self.vectorizer = TfidfVectorizer(stop_words="english")
        vectors = self.vectorizer.fit_transform(texts).toarray().astype("float32")
        vectors = self._normalize(vectors)
        dim = vectors.shape[1]
        self.index = faiss.IndexFlatIP(dim)
        self.index.add(vectors)
        self._ready = True

    def _doc_to_text(self, doc: Dict[str, Any]) -> str:
        parts = [
            doc.get("name", ""),
            doc.get("brand", ""),
            doc.get("category", ""),
        ]
        attrs = doc.get("attributes", {}) or {}
        parts.extend([str(v) for v in attrs.values()])
        keywords = doc.get("keywords", []) or []
        parts.extend([str(k) for k in keywords])
        return " ".join(p for p in parts if p).lower()

    def _normalize(self, vectors: np.ndarray) -> np.ndarray:
        norms = np.linalg.norm(vectors, axis=1, keepdims=True) + 1e-8
        return vectors / norms

    def retrieve(self, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
        if not self._ready:
            return []
        q_vec = self.vectorizer.transform([query.lower()]).toarray().astype("float32")
        q_vec = self._normalize(q_vec)
        scores, indices = self.index.search(q_vec, top_k)
        results = []
        for score, idx in zip(scores[0], indices[0]):
            if idx < 0 or idx >= len(self.docs):
                continue
            doc = dict(self.docs[idx])
            doc["score"] = float(score)
            results.append(doc)
        return results

    def get_context(self, query: str, top_k: int = 5) -> Dict[str, Any]:
        docs = self.retrieve(query, top_k=top_k)
        brands = sorted({d.get("brand") for d in docs if d.get("brand")})
        categories = sorted({d.get("category") for d in docs if d.get("category")})
        retailers = sorted({r for d in docs for r in d.get("retailers", [])})
        keywords = sorted({k for d in docs for k in d.get("keywords", [])})
        attr_keys = sorted({k for d in docs for k in (d.get("attributes", {}) or {}).keys()})
        return {
            "docs": docs,
            "brands": brands,
            "categories": categories,
            "retailers": retailers,
            "keywords": keywords,
            "attribute_keys": attr_keys,
        }

    def suggest_questions(self, query: str, top_k: int = 5) -> List[str]:
        context = self.get_context(query, top_k=top_k)
        brands = context.get("brands", [])
        attr_keys = context.get("attribute_keys", [])
        q1 = "Any brand or type preference?"
        if brands:
            q1 = "Any brand preference? (" + ", ".join(brands[:5]) + ")"
        q2 = "Any other specs? (color, size, material, etc.) or just 'any'?"
        if attr_keys:
            q2 = "Any specific specs? (" + ", ".join(attr_keys[:5]) + ")"
        return [q1, q2]
