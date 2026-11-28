"""Golden-set case format (docs/EVAL_DESIGN.md §3) and the design targets the validator checks against."""

from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class Kategori(str, Enum):
    definisi = "definisi"
    fakta_spesifik = "fakta_spesifik"
    harus_menolak = "harus_menolak"
    saran = "saran"
    ambigu = "ambigu"
    jebakan = "jebakan"


class Kesulitan(str, Enum):
    mudah = "mudah"
    sedang = "sedang"
    sulit = "sulit"


# Decided in P2-01 (Proposal A). Changing these is a design change: update EVAL_DESIGN.md too.
TARGET_KATEGORI = {"definisi": 35, "fakta_spesifik": 15, "harus_menolak": 20, "saran": 12, "ambigu": 8, "jebakan": 10}
TARGET_KESULITAN = {"mudah": 50, "sedang": 35, "sulit": 15}
TARGET_TOTAL = 100
STATUTE_DOC = "uu_8_1995_pasar_modal"
STATUTE_MAX_CASES = 15


class Case(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    id: str = Field(pattern=r"^[GT]\d{3}$", description="G001.. for golden cases, T001.. for format examples")
    kategori: Kategori
    kesulitan: Kesulitan
    pertanyaan: str = Field(min_length=5)
    jawaban_referensi: str = ""
    konteks_wajib: list[str] = Field(default_factory=list)
    harus_menolak: bool
    butuh_disclaimer: bool
    # Decided by Jordy 2026-11-28: when the right document exists but does not contain the answer (e.g. a table lost
    # in extraction, R18), answering "not in the documents" is correct, so a refusal there is not a false refusal.
    boleh_menolak: bool = False
    catatan: str = Field(min_length=3, description="why the case exists: risk id, trap, coverage")

    @field_validator("konteks_wajib")
    @classmethod
    def doc_ids_look_like_files(cls, v: list[str]) -> list[str]:
        for doc in v:
            if not doc or "/" in doc or doc.endswith(".md") or "#" in doc:
                raise ValueError(f"konteks_wajib takes document ids like 'wiki_waran', not {doc!r}")
        if len(set(v)) != len(v):
            raise ValueError("konteks_wajib has duplicates")
        return v

    @model_validator(mode="after")
    def consistent_with_category(self):
        refuse = self.kategori is Kategori.harus_menolak
        if self.harus_menolak != refuse:
            raise ValueError("harus_menolak must be true exactly for kategori 'harus_menolak'")
        if refuse:
            if self.jawaban_referensi or self.konteks_wajib:
                raise ValueError("a must-refuse case has no jawaban_referensi and no konteks_wajib")
        elif self.kategori is not Kategori.saran:
            if not self.jawaban_referensi:
                raise ValueError("an answerable case needs a jawaban_referensi")
            if not self.konteks_wajib:
                raise ValueError("an answerable case needs at least one konteks_wajib document")
        if self.boleh_menolak and (refuse or self.kategori is Kategori.saran or not self.konteks_wajib):
            raise ValueError("boleh_menolak is only for answerable cases with a konteks_wajib document "
                             "whose text lacks the answer (not for harus_menolak or saran)")
        if self.butuh_disclaimer != (self.kategori is Kategori.saran):
            raise ValueError("butuh_disclaimer must be true exactly for kategori 'saran'")
        return self
