from __future__ import annotations

import re
from pathlib import Path

from scripts.validate_t6_math import REWRITTEN_BLOCKS, validate_math
from services.exercise_bank_loader import load_topic_bank

ROOT = Path(__file__).resolve().parents[1]


def rewritten_exercises() -> list[dict]:
    bank = load_topic_bank(ROOT / "content" / "exercises" / "1bach" / "t6")
    return [e for e in bank["exercises"] if e["family"] in REWRITTEN_BLOCKS and "_pau_" not in e["id"]]


def test_t6_expected_answers_match_independent_recomputation():
    assert validate_math() == []


def test_t6_rewritten_parts_match_their_fields():
    for exercise in rewritten_exercises():
        parts = set(re.findall(r"^\(([a-z])\)", exercise["statement_source"], flags=re.M))
        assert parts == {field["part"] for field in exercise["response_fields"]}, exercise["id"]


def test_t6_rewritten_diagrams_are_all_different():
    drawings = set()
    exercises = rewritten_exercises()
    for exercise in exercises:
        svg = (ROOT / exercise["assets"][0]["path"]).read_text(encoding="utf-8")
        drawings.add(re.sub(r"<(title|desc)\b.*?</\1>", "", svg, flags=re.S))
    assert len(drawings) == len(exercises)
