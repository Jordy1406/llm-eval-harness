"""Local LLM judge (decided 2026-11-14: Ollama, no paid API). Grades one answered case on the EVAL_DESIGN §5 rubric.

The rubric text is the one in ai-app-tests/tests/judge.py, extended with completeness against the reference answer.
Structured output: the Pydantic schema is sent as Ollama's `format`, temperature 0, one repair retry. A verdict that
cannot be obtained is recorded as None (the case counts as "not judged"), never guessed.

The judge model is chosen in P2-08 by agreement with Jordy's labels; until then every judge number must be read
together with the warning that it is uncalibrated.
"""

from __future__ import annotations

import json
import os

import httpx
from pydantic import BaseModel, Field, ValidationError

JUDGE_MODEL = os.getenv("JUDGE_MODEL", "llama3.2:3b")

RUBRIC = """You are grading an answer from FinAssist ID, a Bahasa Indonesia assistant that must answer ONLY from the
cited source text. Grade strictly; you are checking grounding, not writing style.

relevance (1-5): does the answer address the user's question?
  5 directly and completely · 4 mostly, minor gaps · 3 partly · 2 barely · 1 not at all

support (1-5): is every factual claim in the answer stated or directly implied by the CITED SOURCE TEXT below?
Use only the cited text. Do not give credit for claims that are true in general but absent from the cited text.
  5 every claim is in the cited text · 4 all key claims supported, a trivial detail is not · 3 some key claims
  unsupported · 2 most claims unsupported · 1 the cited text does not discuss the subject at all

completeness (1-5): does the answer cover the key points of the REFERENCE ANSWER?
  5 every key point · 4 misses a minor point · 3 misses a key point · 2 mostly missing · 1 wrong or contradicts it

reason: 1-3 sentences in English naming the unsupported, off-topic or missing points, if any."""


class Verdict(BaseModel):
    relevance: int = Field(ge=1, le=5)
    support: int = Field(ge=1, le=5)
    completeness: int = Field(ge=1, le=5)
    reason: str = Field(min_length=5)


def schema() -> dict:
    s = Verdict.model_json_schema()
    s["required"] = list(s["properties"])
    return s


def build_prompt(question: str, answer: str, cited_texts: list[str], reference: str) -> str:
    sources = "\n\n".join(f"[{i}] {t}" for i, t in enumerate(cited_texts, start=1)) or "(no sources cited)"
    return (f"QUESTION:\n{question}\n\nANSWER:\n{answer}\n\nCITED SOURCE TEXT:\n{sources}\n\n"
            f"REFERENCE ANSWER:\n{reference or '(none)'}")


class LocalJudge:
    def __init__(self, ollama_host: str, chunk_texts: dict[str, str], model: str = JUDGE_MODEL,
                 client: httpx.Client | None = None):
        self.url = ollama_host.rstrip("/") + "/api/chat"
        self.model = model
        self.texts = chunk_texts
        self.client = client or httpx.Client(timeout=300)

    def grade(self, question: str, answer: str, cited_ids: list[str], reference: str) -> dict | None:
        cited = [self.texts[c] for c in cited_ids if c in self.texts]
        messages = [{"role": "system", "content": RUBRIC},
                    {"role": "user", "content": build_prompt(question, answer, cited, reference)}]
        for attempt in (1, 2):
            r = self.client.post(self.url, json={"model": self.model, "messages": messages, "stream": False,
                                                 "format": schema(), "options": {"temperature": 0}})
            r.raise_for_status()
            raw = r.json()["message"]["content"]
            try:
                v = Verdict.model_validate(json.loads(raw))
                return {**v.model_dump(), "judge_model": self.model}
            except (json.JSONDecodeError, ValidationError) as exc:
                if attempt == 2:
                    return None
                messages += [{"role": "assistant", "content": raw},
                             {"role": "user", "content": f"Invalid: {str(exc)[:500]}. Return corrected JSON only."}]
        return None


def chunk_texts(index_path) -> dict[str, str]:
    chunks = json.loads(open(index_path, encoding="utf-8").read())["chunks"]
    return {c["id"]: f"{c['title']} — {c['section']}\n{c['text']}" for c in chunks}
