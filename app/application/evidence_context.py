"""Deterministic clause context; this is a bounded rule set, not a language model."""

from __future__ import annotations

import re
import unicodedata


def fold(value: str) -> str:
    value = unicodedata.normalize("NFKC", value).casefold().replace("đ", "d")
    return "".join(c for c in unicodedata.normalize("NFD", value)
                   if unicodedata.category(c) != "Mn")


def clauses(text: str) -> list[str]:
    # A contrast starts a new scope: "no Docker, but deployed Kubernetes".
    return [part.strip(" •–—-\t") for part in re.split(
        r"\n+|(?<=[.!?;])\s+|\s+(?:nhưng|nhung|tuy nhiên|tuy nhien|but|however)\s+",
        text, flags=re.IGNORECASE,
    ) if part.strip(" •–—-\t")]


def evidence_level(text: str) -> float:
    """1 = affirmative claim; .35 = exposure/course; 0 = explicit denial.

    The caller must pass an individual clause, not the whole resume. These
    rules intentionally do not assert that an affirmative claim is truthful.
    """
    value = fold(text)
    value = re.sub(r"\b(?:not only|khong chi)\b", "", value)
    value = re.sub(r"\b(?:no downtime|without downtime|khong (?:co )?(?:loi|gian doan))\b",
                   "", value)
    if re.search(
        r"\b(?:chua|chang|khong|never|without|no experience|no hands.on|"
        r"(?:did|do|does|have|has|can|could|would)\s+not|not (?:used|using|deployed|"
        r"implemented|experienced|familiar|worked)|(?:haven|hasn|didn|don|doesn)['’]t)\b",
        value,
    ):
        return 0.0
    if re.search(
        r"\b(?:learned|studied|learning|familiar with|knowledge of|tutorial|course|"
        r"classroom|tim hieu|duoc hoc|da hoc|dang hoc|khoa hoc|bai tap mon)\b", value,
    ):
        return 0.35
    return 1.0


def affirmative_text(text: str) -> list[str]:
    return [clause for clause in clauses(text) if evidence_level(clause) > 0]
