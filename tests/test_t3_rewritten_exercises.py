"""Recalcula las respuestas de los ejercicios del T3 reescritos tras la auditoría.

Cada valor se obtiene de los datos del enunciado. Un ejercicio del T3 con
version >= 2 tiene que estar aquí: si se reescribe otro, hay que añadirlo.
"""

from __future__ import annotations

import math
from pathlib import Path

import pytest

from services.exercise_bank_loader import load_topic_bank

ROOT = Path(__file__).resolve().parents[1]
G = 9.81
SIN30, COS30 = math.sin(math.radians(30)), math.cos(math.radians(30))


def incline_and_hanging(m_incline: float, m_hanging: float) -> tuple[float, float]:
    a = (m_hanging - m_incline * SIN30) * G / (m_incline + m_hanging)
    return a, m_hanging * (G - a)


def cone_forces(mass: float, length: float, speed: float) -> tuple[float, float]:
    """Tensión y normal: resuelve el sistema vertical/horizontal por Cramer."""
    radial = mass * speed**2 / (length * SIN30)
    weight = mass * G
    # T cos30 + N sin30 = mg ; T sin30 - N cos30 = m v²/r ; determinante = -1
    tension = (weight * -COS30 - radial * SIN30) / -1
    normal = (COS30 * radial - SIN30 * weight) / -1
    return tension, normal


def conical_angle(length: float, speed: float) -> float:
    """Ángulo del péndulo cónico, por bisección sobre v² = g L sen²θ / cosθ."""
    low, high = 0.0, math.radians(89)
    for _ in range(80):
        mid = (low + high) / 2
        if G * length * math.sin(mid) ** 2 / math.cos(mid) < speed**2:
            low = mid
        else:
            high = mid
    return math.degrees(low)


ACCEL, TENSION = incline_and_hanging(3, 2)
CONE_T, CONE_N = cone_forces(0.5, 1.2, 1.0)

EXPECTED = {
    "t3_f_001": {"peso": 1.2 * G, "normal": 1.2 * G, "reaccion_peso": "tierra", "reaccion_normal": "mesa"},
    "t3_f_007": {"peso": 5 * G, "px": 5 * G * SIN30, "py": 5 * G * COS30, "normal": 5 * G * COS30},
    "t3_p_007": {"aceleracion": 20 / 5, "tension_1": 3 * 20 / 5, "tension_2": 2 * 20 / 5, "motivo": "masa"},
    "t3_p_011": {
        "aceleracion": ACCEL,
        "tension": TENSION,
        "rapidez": math.sqrt(2 * ACCEL * 0.8),
        "masa_equilibrio": 3 * SIN30,
    },
    "t3_p_012": {
        "f_desde_c": 6 * min(15 / (1 + 2), 15 / 1),
        "f_desde_a": 6 * min(15 / (2 + 3), 15 / 3),
        "tension_1": 1 * 15 / (1 + 2),
        "cuerda_rota": "cuerda_2",
    },
    "t3_c_006": {
        "v_min": math.sqrt(G * 6),
        "normal": 60 * ((1.5 * math.sqrt(G * 6)) ** 2 / 6 - G),
        "factor": math.sqrt(2 * G * 6) / math.sqrt(G * 6),
        "despegue": "parabola",
    },
    "t3_i_006": {
        "tension_reposo": 80 * G / 2,
        "normal": 60 * G - 80 * G / 2,
        "tension_subida": 80 * (G + 0.5) / 2,
        "masa_maxima": 60,
    },
    "t3_i_012": {
        "tension": CONE_T,
        "normal": CONE_N,
        "v_despegue": math.sqrt(G * 1.2 * SIN30 * math.tan(math.radians(30))),
        "angulo": conical_angle(1.2, 2.5),
    },
}


def rewritten() -> dict[str, dict]:
    bank = load_topic_bank(ROOT / "content" / "exercises" / "1bach" / "t3")
    return {e["id"]: e for e in bank["exercises"] if e["version"] >= 2}


def test_every_rewritten_exercise_is_recomputed():
    assert set(rewritten()) == set(EXPECTED)


@pytest.mark.parametrize("exercise_id", sorted(EXPECTED))
def test_recomputed_answers_match_the_bank(exercise_id):
    fields = {field["id"]: field for field in rewritten()[exercise_id]["response_fields"]}
    assert set(fields) == set(EXPECTED[exercise_id])
    for field_id, value in EXPECTED[exercise_id].items():
        field = fields[field_id]
        if field["type"] == "single_choice":
            assert field["correct_option_id"] == value
            continue
        assert field["expected_value"] == pytest.approx(value, rel=1e-5)
        assert abs(float(f"{value:.3g}") - field["expected_value"]) <= field["tolerance"], (exercise_id, field_id)
