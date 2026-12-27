"""Checks for the rewritten T4 horizontal friction block (r.json)."""

from __future__ import annotations

import json
import math
from pathlib import Path

from app import app as flask_app
from services.exercise_attempt_service import GRADE_CORRECT, start_or_resume_attempt, submit_attempt


ROOT = Path(__file__).resolve().parents[1]
EXERCISES = json.loads((ROOT / "content/exercises/1bach/t4/r.json").read_text(encoding="utf-8"))["exercises"]
G = 9.81


def expected_values():
    """Recompute every numeric answer from the statement data."""
    cos, sin = math.cos, math.sin
    a25, a30, a45 = (math.radians(d) for d in (25, 30, 45))
    values = {
        "t4_r_001": {"normal": 10 * G, "fmax": 0.4 * 10 * G, "fs": 20},
        "t4_r_002": {"fmax": 0.4 * 10 * G, "fk": 0.3 * 10 * G, "a": 4.5 - 0.3 * G},
        "t4_r_003": {"mus": 40 / (10 * G), "muk": 30 / (10 * G), "f25": 25, "a50": (50 - 30) / 10},
        "t4_r_006": {"normal": 60 * G, "farr": 0.35 * 60 * G, "fcte": 0.25 * 60 * G},
        "t4_r_009": {"a": 20**2 / (2 * 28), "muk": 20**2 / (2 * 28 * G), "d": 20**2 / (2 * 0.4 * G)},
        "t4_r_010": {"f": 40 * 2, "fmax": 0.25 * 40 * G},
        "t4_r_014": {"f1": 0.6 * 2.5 * G, "f2": 0.6 * 2 * 2.5 * G},
        "t4_r_016": {"fs": 12, "a": 0},
    }
    normal = 15 * G - 60 * sin(a25)
    values["t4_r_004"] = {"normal": normal, "fk": 0.25 * normal, "a": (60 * cos(a25) - 0.25 * normal) / 15}
    stop = 6 / (0.25 * G)
    values["t4_r_008"] = {"a": -0.25 * G, "t": stop, "d": 6 * stop - 0.25 * G * stop**2 / 2}
    measures = {20: 6.1, 40: 11.8, 60: 18.2, 80: 23.9}
    slope = sum(n * f for n, f in measures.items()) / sum(n * n for n in measures)
    values["t4_r_015"] = {"muk": slope, "f50": 50 * slope}
    pull_normal = 20 * G - 90 * sin(a30)
    values["t4_r_005"] = {
        "a": (90 * cos(a30) - 0.3 * pull_normal) / 20,
        "f": 90 * cos(a30),
        "fmin": 0.4 * 20 * G / (cos(a30) - 0.4 * sin(a30)),
    }
    relative = 4 - 0.25 * G
    values["t4_r_011"] = {
        "amax": 0.3 * G,
        "ac": 0.25 * G,
        "t": math.sqrt(2 * 1.5 / relative),
        "v": math.sqrt(2 * 1.5 * relative),
    }
    values["t4_r_013"] = {"fmin": 1.2 * G / 0.5, "f40": 1.2 * G, "finc": 1.2 * G - 20 * sin(a30)}
    values["t4_r_012"] = {
        "amax": 0.4 * G,
        "fmax": 8 * 0.4 * G + 0.1 * 8 * G,
        "aa": 0.3 * G,
        "ab": (60 - 0.3 * 2 * G - 0.1 * 8 * G) / 6,
    }

    def force(angle):
        return 0.4 * 20 * G / (cos(angle) + 0.4 * sin(angle))

    # Search for the minimum instead of reusing tan(theta) = mu_s.
    best = min((i / 10000 for i in range(900001)), key=lambda degrees: force(math.radians(degrees)))
    values["t4_r_007"] = {"ang": best, "fmin": force(math.radians(best)), "f45": force(a45)}
    return values


def test_block_keeps_its_16_exercises_ordered_by_difficulty():
    assert {e["id"] for e in EXERCISES} == {f"t4_r_{i:03d}" for i in range(1, 17)}
    difficulties = [e["difficulty"] for e in EXERCISES]
    assert difficulties == sorted(difficulties)


def test_statements_are_self_contained_and_parts_match_fields():
    for exercise in EXERCISES:
        statement = exercise["statement_source"]
        assert not any(text in statement for text in ("Calcula:", "Selecciona:", "caja anterior", "Misma caja"))
        parts = {line[1] for line in statement.splitlines() if line[:1] == "(" and line[2:3] == ")"}
        assert parts == {f["part"] for f in exercise["response_fields"]}, exercise["id"]
        assert exercise["parts_count"] == len(parts), exercise["id"]


def test_each_exercise_has_its_own_drawing():
    drawings = [(ROOT / e["assets"][0]["path"]).read_text(encoding="utf-8").split("</desc>")[1] for e in EXERCISES]
    assert len(set(drawings)) == len(EXERCISES)


def test_recomputed_answers_rounded_to_three_figures_are_correct():
    values = expected_values()
    with flask_app.app_context():
        for exercise in EXERCISES:
            expected = values[exercise["id"]]
            numeric = {f["id"] for f in exercise["response_fields"] if f["type"] == "numeric"}
            assert numeric == set(expected), exercise["id"]
            answers = {
                f["id"]: f["correct_option_id"] if f["type"] == "single_choice" else f"{expected[f['id']]:.3g}"
                for f in exercise["response_fields"]
            }
            attempt, _ = start_or_resume_attempt("Guest", exercise)
            submit_attempt("Guest", attempt.id, exercise, answers)
            wrong = [r.field_id for r in attempt.responses if r.grading_status != GRADE_CORRECT]
            assert not wrong, (exercise["id"], wrong)
