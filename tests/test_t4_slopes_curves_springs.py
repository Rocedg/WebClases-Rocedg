"""Checks for the rewritten T4 slope, curve, spring and mixed blocks (p, c, m, i)."""

from __future__ import annotations

import json
import math
from pathlib import Path

import pytest

from app import app as flask_app
from services.exercise_attempt_service import GRADE_CORRECT, start_or_resume_attempt, submit_attempt


ROOT = Path(__file__).resolve().parents[1]
BLOCK_SIZES = {"p": 12, "c": 10, "m": 12, "i": 10}
BLOCKS = {
    block: json.loads((ROOT / f"content/exercises/1bach/t4/{block}.json").read_text(encoding="utf-8"))["exercises"]
    for block in BLOCK_SIZES
}
EXERCISES = [exercise for block in BLOCKS.values() for exercise in block]
G = 9.81


def sin(degrees):
    return math.sin(math.radians(degrees))


def cos(degrees):
    return math.cos(math.radians(degrees))


def bisect(function, low, high):
    """Root of a function that changes sign once between low and high."""
    sign = function(low) > 0
    for _ in range(80):
        middle = (low + high) / 2
        if (function(middle) > 0) == sign:
            low = middle
        else:
            high = middle
    return (low + high) / 2


def needed_friction(angle, horizontal_acceleration):
    """Friction (positive up the slope) and normal, per unit mass, that give a horizontal acceleration.

    The acceleration points to the low side of the slope, as in a banked curve.
    """
    friction = G * sin(angle) - horizontal_acceleration * cos(angle)
    normal = G * cos(angle) + horizontal_acceleration * sin(angle)
    return friction, normal


def limit_acceleration(angle, mu, direction):
    """Acceleration at which the needed friction reaches its limit up (+1) or down (-1) the slope."""

    def margin(acceleration):
        friction, normal = needed_friction(angle, acceleration)
        return friction - direction * mu * normal

    return bisect(margin, 0, 3 * G)


def slope_values():
    values = {
        "t4_p_001": {"par": 5 * G * sin(20), "normal": 5 * G * cos(20), "fmax": 0.4 * 5 * G * cos(20), "fs": 5 * G * sin(20)},
        "t4_p_005": {"ang": bisect(lambda t: sin(t) - 0.4 * cos(t), 0, 80), "fs": 2 * G * sin(15)},
        "t4_p_012": {},
    }
    normal = 4 * G * cos(30)
    values["t4_p_003"] = {"par": 4 * G * sin(30), "normal": normal, "fk": 0.2 * normal, "a": (4 * G * sin(30) - 0.2 * normal) / 4}
    acceleration = 2 * 0.6 / 0.9**2
    values["t4_p_002"] = {
        "mus": sin(22) / cos(22),
        "a": acceleration,
        "muk": (G * sin(22) - acceleration) / (G * cos(22)),
    }
    pull, friction = 8 * G * sin(25), 0.15 * 8 * G * cos(25)
    values["t4_p_006"] = {"normal": 8 * G * cos(25), "sub": pull + friction, "baj": pull - friction}
    up, down = G * sin(30) + 0.2 * G * cos(30), G * sin(30) - 0.2 * G * cos(30)
    distance = 5**2 / (2 * up)
    values["t4_p_004"] = {"as": up, "d": distance, "v": math.sqrt(2 * down * distance)}
    a = (3 * G - 4 * G * sin(30) - 0.1 * 4 * G * cos(30)) / (3 + 4)
    values["t4_p_008"] = {
        "fmax": 0.15 * 4 * G * cos(30),
        "a": a,
        "T": 4 * a + 4 * G * sin(30) + 0.1 * 4 * G * cos(30),
        "v": math.sqrt(2 * a),
    }
    values["t4_p_009"] = {
        "marr": (5 * G * sin(25) + 0.3 * 5 * G * cos(25)) / G,
        "mcte": (5 * G * sin(25) + 0.2 * 5 * G * cos(25)) / G,
        "a": (4 * G - 5 * G * sin(25) - 0.2 * 5 * G * cos(25)) / 9,
    }

    def excess(force, direction):
        normal = 10 * G * cos(30) + force * sin(30)
        return force * cos(30) - 10 * G * sin(30) - direction * normal

    values["t4_p_007"] = {
        "f0": bisect(lambda f: excess(f, 0), 0, 500),
        "fmin": bisect(lambda f: excess(f, -0.3), 0, 500),
        "fmax": bisect(lambda f: excess(f, 0.3), 0, 500),
    }
    parallel, limit = 5 * G * sin(30), 0.3 * 5 * G * cos(30)
    values["t4_p_010"] = {
        "mmin": (parallel - limit) / G,
        "mmax": (parallel + limit) / G,
        "f3": abs(3 * G - parallel),
        "f25": abs(2.5 * G - parallel),
    }
    # Same distance in twice the time, for any length: compare the two times directly.
    mu = bisect(lambda m: math.sqrt(sin(30) / (sin(30) - m * cos(30))) - 2, 0, 0.57)
    values["t4_p_011"] = {
        "muk": mu,
        "ratio": math.sqrt((sin(30) - mu * cos(30)) / sin(30)),
        "ang": bisect(lambda t: sin(t) - mu * cos(t), 0, 80),
    }
    return values


def curve_values():
    values = {
        "t4_c_001": {"ac": 10**2 / 50, "f": 1000 * 10**2 / 50, "fmax": 0.5 * 1000 * G},
        "t4_c_010": {"f": 800 * 15**2 / 60},
        "t4_c_002": {"v": math.sqrt(0.5 * G * 80), "vk": 3.6 * math.sqrt(0.5 * G * 80)},
        "t4_c_005": {
            "t1": bisect(lambda t: needed_friction(t, 20**2 / 120)[0], 0, 80),
            "t2": bisect(lambda t: needed_friction(t, 20**2 / 240)[0], 0, 80),
        },
        "t4_c_006": {"v": math.sqrt(60 * limit_acceleration(15, 0, 1))},
        "t4_c_009": {
            "w": math.sqrt(0.4 * G / 0.15),
            "rpm": math.sqrt(0.4 * G / 0.15) * 60 / (2 * math.pi),
            "ac": 0.4 * G / 0.15 * 0.05,
        },
    }
    radius = 25**2 / (0.6 * G)
    values["t4_c_003"] = {"r": radius, "v": 3.6 * math.sqrt(0.3 * G * radius), "r2": 25**2 / (0.3 * G)}
    a = limit_acceleration(12, 0, 1)
    values["t4_c_004"] = {"N": 1200 * needed_friction(12, a)[1], "fc": 1200 * a, "v": math.sqrt(100 * a)}
    side = 80 * 8**2 / 20
    values["t4_c_008"] = {
        "f": side,
        "mu": side / (80 * G),
        "ang": math.degrees(math.atan2(side, 80 * G)),
        "v": math.sqrt(0.25 * G * 20),
    }
    friction, normal = needed_friction(15, 20**2 / 80)
    values["t4_c_007"] = {"f": -1000 * friction, "N": 1000 * normal, "mu": -friction / normal, "mup": 20**2 / 80 / G}
    return values


def spring_values():
    k = 0.2 * G / 0.02
    masses = {0.1: 0.039, 0.2: 0.080, 0.3: 0.117, 0.4: 0.158, 0.5: 0.196}
    mean_k = sum(m * G / x for m, x in masses.items()) / len(masses)
    series = 1 / (1 / 100 + 1 / 150)
    return {
        "t4_m_001": {"x": 3 / 100, "F": 200 * 0.03, "x2": 10 / 200},
        "t4_m_002": {"x": -5 / 100, "F": -200 * -0.05, "F2": -200 * 0.02},
        "t4_m_003": {"P": 0.5 * G, "x": 0.5 * G / 100, "L": 0.2 + 0.5 * G / 100},
        "t4_m_012": {"x": 0.27 - 0.2, "F": 80 * (0.27 - 0.2), "L": 0.2 + 4 / 80},
        "t4_m_004": {"k": k, "L0": 0.26 - 0.5 * G / k, "m": k * (0.3 - (0.26 - 0.5 * G / k)) / G},
        "t4_m_005": {"ka": 12 / 0.08, "kb": 4 / 0.08, "xa": 3 * 0.08 / 12, "xb": 3 * 0.08 / 4},
        "t4_m_008": {"F": -75 * 0.08, "a": -75 * 0.08 / 2, "a2": -75 * 0.04 / 2},
        "t4_m_010": {"k": mean_k, "m": mean_k * 0.1 / G},
        "t4_m_009": {"xeq": 0.4 * G / 50, "a0": G, "a12": G - 50 * 0.12 / 0.4, "aeq": 0},
        "t4_m_011": {"k": (6.4 - 1.6) / (0.08 - 0.02), "dif": 80 * 0.12 - 7.6},
        "t4_m_006": {"F1": 100 * 0.04, "F2": 150 * 0.04, "k": (4 + 6) / 0.04, "x": 15 / 250, "F1b": 100 * 15 / 250},
        "t4_m_007": {"ks": series, "F": (series + 90) * 0.05, "km": 2 * 100},
    }


def mixed_values():
    critical = bisect(lambda t: sin(t) - 0.3 * cos(t), 0, 80)

    def sliding(angle):
        return G * sin(angle) - 0.2 * G * cos(angle)

    return {
        "t4_i_002": {"p": 19.62 / 0.4, "m": 19.62 / 0.4 / G, "p2": (19.62 / 0.4 / G + 2) * G},
        "t4_i_006": {},
        "t4_i_001": {"mus": 60 / (15 * G), "muk": 45 / (15 * G), "f1": 60 * 1 / 2, "a": (60 - 45) / 15},
        "t4_i_003": {"x1": 0.4 * 2 * G / 150, "a": (0.4 - 0.25) * G, "x2": 0.25 * 2 * G / 150},
        "t4_i_007": {"k": (11 - 6.5) / 0.03, "F0": 6.5 - 150 * 0.01, "x4": 0},
        "t4_i_010": {"tc": critical, "a20": sliding(20), "a45": sliding(45), "ac": sliding(critical)},
        "t4_i_004": {"a": (120 * 0.08 - 0.2 * 1.5 * G) / 1.5, "x": 0.2 * 1.5 * G / 120, "f": 120 * 0.03},
        "t4_i_005": {
            "ac": 15**2 / 60,
            "at": bisect(lambda a: math.hypot(a, 15**2 / 60) - 0.7 * G, 0, 10),
            "v": math.sqrt(0.7 * G * 60),
        },
        "t4_i_008": {
            "a0": limit_acceleration(30, 0, 1),
            "amin": limit_acceleration(30, 0.3, 1),
            "amax": limit_acceleration(30, 0.3, -1),
        },
        "t4_i_009": {
            "vd": math.sqrt(80 * limit_acceleration(15, 0, 1)),
            "vmax": math.sqrt(80 * limit_acceleration(15, 0.25, -1)),
            "vmin": math.sqrt(80 * limit_acceleration(15, 0.25, 1)),
        },
    }


EXPECTED = {**slope_values(), **curve_values(), **spring_values(), **mixed_values()}


@pytest.mark.parametrize("block", BLOCK_SIZES)
def test_block_keeps_its_exercises_ordered_by_difficulty(block):
    exercises = BLOCKS[block]
    assert {e["id"] for e in exercises} == {f"t4_{block}_{i:03d}" for i in range(1, BLOCK_SIZES[block] + 1)}
    difficulties = [e["difficulty"] for e in exercises]
    assert difficulties == sorted(difficulties)


def test_statements_are_self_contained_and_parts_match_fields():
    for exercise in EXERCISES:
        statement = exercise["statement_source"]
        assert not any(text in statement for text in ("Calcula:", "Selecciona:", "anterior", "Misma caja"))
        parts = {line[1] for line in statement.splitlines() if line[:1] == "(" and line[2:3] == ")"}
        assert parts == {f["part"] for f in exercise["response_fields"]}, exercise["id"]
        assert exercise["parts_count"] == len(parts), exercise["id"]


def test_each_exercise_has_its_own_drawing():
    drawings = [(ROOT / e["assets"][0]["path"]).read_text(encoding="utf-8").split("</desc>")[1] for e in EXERCISES]
    assert len(set(drawings)) == len(EXERCISES)


def test_recomputed_answers_rounded_to_three_figures_are_correct():
    assert set(EXPECTED) == {e["id"] for e in EXERCISES}
    with flask_app.app_context():
        for exercise in EXERCISES:
            expected = EXPECTED[exercise["id"]]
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
