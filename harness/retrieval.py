"""Recompute FinAssist ID's top-k retrieval for a question.

`/chat` returns only the chunks the model *cited*, not everything it *retrieved*, and the harness must not change the
system under test. So the runner repeats the target's retrieval: same index file, same embedding model, same cosine
top-k. If the target's settings change, pass the matching --top-k / --embed-model; the runner also flags any cited
chunk that is missing from the recomputed top-k (`retrieval_mismatch`) so drift is visible instead of silent.
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass
from pathlib import Path

import httpx


@dataclass(frozen=True)
class Retrieved:
    id: str
    doc_id: str
    score: float


class Retriever:
    def __init__(self, index_path: Path, ollama_host: str, embed_model: str, top_k: int,
                 client: httpx.Client | None = None):
        chunks = json.loads(Path(index_path).read_text(encoding="utf-8"))["chunks"]
        self.chunks = [(c["id"], c["doc_id"], c["embedding"], math.sqrt(sum(x * x for x in c["embedding"])) or 1.0)
                       for c in chunks]
        self.ollama_host = ollama_host.rstrip("/")
        self.embed_model = embed_model
        self.top_k = top_k
        self.client = client or httpx.Client(timeout=120)

    def embed(self, text: str) -> list[float]:
        resp = self.client.post(f"{self.ollama_host}/api/embed", json={"model": self.embed_model, "input": [text]})
        resp.raise_for_status()
        return resp.json()["embeddings"][0]

    def search(self, question: str) -> list[Retrieved]:
        q = self.embed(question)
        qn = math.sqrt(sum(x * x for x in q)) or 1.0
        scored = sorted(((sum(a * b for a, b in zip(q, emb)) / (qn * n), cid, did) for cid, did, emb, n in self.chunks),
                        reverse=True)[: self.top_k]
        return [Retrieved(cid, did, round(s, 4)) for s, cid, did in scored]
