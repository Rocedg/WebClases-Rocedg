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


# Resto del tema: un valor por campo, a partir de los datos del enunciado.


def sin(deg: float) -> float:
    return math.sin(math.radians(deg))


def cos(deg: float) -> float:
    return math.cos(math.radians(deg))


def tan(deg: float) -> float:
    return math.tan(math.radians(deg))


def two_cables(load: float, left: float, right: float) -> tuple[float, float]:
    """Teorema de Lami: cada tensión es proporcional al seno del ángulo opuesto."""
    return tuple(load * sin(90 + other) / sin(180 - left - right) for other in (right, left))


CABLE_1, CABLE_2 = two_cables(100, 30, 45)
ATWOOD_A = 0.02 * G / 1.02
A_B = 3 * G / (3 + 4 * 2)  # energía: 3·v²/2 + 2·(2v)²/2 = 3·g·d
SLOPE_T = 5 / 6
DOUBLE_A = (6 * sin(30) - 4 * sin(45)) * G / 10

EXPECTED |= {
    "t3_f_002": {"peso": 3 * G, "tension": 3 * G, "reaccion": "b"},
    "t3_f_003": {"peso": 6 * G, "normal": 6 * G, "aceleracion": 18 / 6},
    "t3_f_004": {"aceleracion": 0, "normal": 60 * G, "bajada": "c"},
    "t3_f_005": {"peso": 60 * G, "resultante": 60 * 1.5, "normal": 60 * (G + 1.5)},
    "t3_f_006": {
        "normal_1": 70 * (G + 3 / 2),
        "normal_2": 70 * G,
        "normal_3": 70 * (G - 3 / 1.5),
        "altura": (7.5 + 4) / 2 * 3,
    },
    "t3_f_008": {"fuerza_mutua": "b", "a_a": 80 / 50, "a_b": 80 / 80, "separacion": (80 / 50 + 80 / 80) * 0.5},
    "t3_f_009": {"tension": 150 + 300 * 0.4, "suelo": 150 + 800 * 0.4, "reaccion": "c", "paradoja": "a"},
    "t3_f_010": {"subiendo": "a", "arriba": "a", "aceleracion": G},
    "t3_f_011": {"fuerza_a": "c", "velocidad_a": "a", "aceleracion_b": "b", "velocidad_b": "c"},
    "t3_f_012": {"sobran": "c", "numero": 2, "resultante": 0, "velocidad": "b"},
    "t3_n_001": {"resultante": 14 - 8, "sentido": "a", "aceleracion": (14 - 8) / 2},
    "t3_n_002": {
        "resultante": (6, 8),
        "modulo": math.hypot(6, 8),
        "angulo": math.degrees(math.atan2(8, 6)),
        "aceleracion": math.hypot(6, 8) / 5,
    },
    "t3_n_003": {"aceleracion": (8 - 2) / 3, "resultante": 4 * (8 - 2) / 3, "aceleracion_2": 2 * (8 - 2) / 3},
    "t3_n_004": {
        "aceleracion": -12 / 3,
        "tiempo": 10 / (12 / 3),
        "distancia": 10**2 / (2 * 12 / 3),
        "velocidad": 10 - 12 / 3 * 4,
    },
    "t3_n_005": {"masa_1": 10 / 5, "masa_2": 10 / 2, "cociente": 5 / 2, "aceleracion": 14 / (10 / 5 + 10 / 2)},
    "t3_n_006": {
        "masa": (5 - 2) / (1.75 - 0.25),
        "resistencia": 2 - 2 * 0.25,
        "aceleracion": (8 - 1.5) / 2,
        "fuerza": 1.5 + 3 * 1,
    },
    "t3_n_007": {
        "resultante": 0,
        "resistencia": 500,
        "aceleracion": 500 / 1200,
        "tiempo": (90 - 72) / 3.6 / (500 / 1200),
    },
    "t3_n_008": {"resistencia": 60 - 20 * 2, "fuerza": 60 - 20 * 2, "aceleracion": (100 - 20) / 20, "movimiento": "b"},
    "t3_n_009": {
        "resultante": (3 * 2, 3 * -1),
        "f2": (3 * 2 - 1, 3 * -1 - 4),
        "modulo": math.hypot(3 * 2 - 1, 3 * -1 - 4),
        "f3": (-3 * 2, 3 * 1),
    },
    "t3_n_010": {
        "v3": 4 / 2 * 3,
        "v8": 4 / 2 * 3 - 2 / 2 * 3,
        "distancia": 6 * 3 / 2 + 6 * 2 + (6 + 3) / 2 * 3,
        "parada": 5 + 6 / (2 / 2),
    },
    "t3_n_011": {"aceleracion": 735 / 70 - G, "movimiento": "b", "lectura": 2 * 70 * G - 735, "caida": 0},
    "t3_n_012": {"compatibles": "b", "contraejemplo": "b", "velocidad": (14 - 2) / 6},
    "t3_p_001": {"px": 4 * G * sin(30), "aceleracion": G * sin(30), "normal": 4 * G * cos(30), "doble_masa": "c"},
    "t3_p_002": {
        "aceleracion": 30 / 4 - G * sin(30),
        "velocidad": 2 * (30 / 4 - G * sin(30)),
        "distancia": (2 * (30 / 4 - G * sin(30))) ** 2 / (2 * G * sin(30)),
        "equilibrio": 4 * G * sin(30),
    },
    "t3_p_003": {
        "fuerza": 5 * G * tan(30),
        "normal_1": 5 * G / cos(30),
        "aceleracion": 40 * cos(30) / 5 - G * sin(30),
        "normal_2": 5 * G * cos(30) + 40 * sin(30),
    },
    "t3_p_004": {"tension_45": 12 * G / (2 * sin(45)), "tension_10": 12 * G / (2 * sin(10)), "horizontal": "c"},
    "t3_p_005": {
        "tension_1": CABLE_1,
        "tension_2": CABLE_2,
        "carga": 100 * 200 / max(CABLE_1, CABLE_2),
        "rotura": "b",
    },
    "t3_p_006": {
        "aceleracion": 20 * cos(30) / 5,
        "tension": 2 * 20 * cos(30) / 5,
        "normal": 3 * G - 20 * sin(30),
        "fuerza_maxima": 3 * G / sin(30),
    },
    "t3_p_008": {
        "aceleracion": (3 - 2) * G / 5,
        "tension": 2 * (G + G / 5),
        "rapidez": math.sqrt(2 * G / 5 * 1.5),
        "soporte": 2 * 2 * (G + G / 5),
    },
    "t3_p_009": {"aceleracion": ATWOOD_A, "rapidez": math.sqrt(2 * ATWOOD_A * 1), "despues": "a", "tension": 0.5 * G},
    "t3_p_010": {
        "aceleracion": G / 5,
        "tension": 4 * G / 5,
        "tiempo": math.sqrt(2 * 0.9 / (G / 5)),
        "rapidez": math.sqrt(2 * 0.9 * G / 5),
    },
    "t3_p_013": {"cociente": 2, "a_b": A_B, "a_a": 2 * A_B, "tension": 3 * (G - A_B) / 2},
    "t3_p_014": {"paso": "b", "error": "a", "tension": 6 * 50 / 10, "resultante": 4 * 50 / 10},
    "t3_c_001": {"aceleracion": 4**2 / 2, "fuerza": 0.5 * 4**2 / 2, "sentido": "c", "rotura": "b"},
    "t3_c_002": {
        "aceleracion": G * tan(12),
        "rapidez": math.sqrt(400 * G * tan(12)),
        "normal": 1200 * G / cos(12),
        "deslizar": "b",
    },
    "t3_c_003": {
        "aceleracion": 6**2 / 0.8,
        "tension": 0.2 * 6**2 / 0.8,
        "v_max": math.sqrt(16 * 0.8 / 0.2),
        "factor": 2**2,
    },
    "t3_c_004": {"aceleracion": 6**2 / 2, "tension": G + 6**2 / 2, "reposo": G, "aumenta": "b"},
    "t3_c_005": {
        "v_min": math.sqrt(G * 0.9),
        "omega": math.sqrt(G / 0.9),
        "fuerza": 0.8 * (4**2 / 0.9 - G),
        "motivo": "c",
    },
    "t3_c_007": {
        "normal_valle": 60 * (G + 12**2 / 10),
        "factor": 1 + 12**2 / 10 / G,
        "normal_cima": 60 * (G - 6**2 / 10),
        "v_limite": math.sqrt(G * 10),
    },
    "t3_c_008": {
        "radio": 1.2 * sin(30),
        "tension": 0.5 * G / cos(30),
        "horizontal": 0.5 * G * tan(30),
        "rapidez": math.sqrt(1.2 * sin(30) * G * tan(30)),
    },
    "t3_c_009": {
        "a_t": 2,
        "a_n": (2 * 5) ** 2 / 50,
        "resultante": 1000 * math.hypot(2, (2 * 5) ** 2 / 50),
        "instante": math.sqrt(2 * 2 * 50) / 2,
    },
    "t3_c_010": {"sobra": "c", "causa": "a", "tension": 0.3 * G / cos(40), "resultante": 0.3 * G * tan(40)},
    "t3_i_001": {"aceleracion": 36 / 6, "f_bc": 3 * 36 / 6, "sistema": "b", "f_ab": 5 * 36 / 6},
    "t3_i_002": {"aceleracion": 2 * 0.75, "resultante": 2 * 2 * 0.75, "velocidad": 2 * 0.75 * 4, "oposicion": 5 - 3},
    "t3_i_003": {"sospechosa": 8, "masa": 10 / 5, "aceleracion": 8 / (10 / 5), "pesa": 8 / 2 - 10 / 5},
    "t3_i_004": {
        "aceleracion": G * tan(30),
        "normal": 2 * G / cos(30),
        "fuerza": (2 + 4) * G * tan(30),
        "mas_fuerza": "a",
    },
    "t3_i_005": {
        "bola": "b",
        "angulo": math.degrees(math.atan2(3, G)),
        "globo": "a",
        "aceleracion": G * tan(25),
    },
    "t3_i_007": {
        "tiempo": SLOPE_T,
        "distancia": 5 - G * sin(25) * SLOPE_T**2 / 2,
        "velocidad": 6 - G * sin(25) * SLOPE_T,
        "inclinacion": "b",
    },
    "t3_i_008": {
        "fuerza_1": 4 * 1,
        "fuerza_2": 4 * -0.5,
        "velocidad": 1 * 2 - 0.5 * 2,
        "distancia": 2 * 2 / 2 + (2 + 1) / 2 * 2 + 1 * 2,
    },
    "t3_i_009": {
        "aceleracion": 2 * 8 / 4**2,
        "fuerza": 5 * 2 * 8 / 4**2,
        "velocidad": 2 * 8 / 4,
        "frenado": 5 * (2 * 8 / 4) ** 2 / (2 * 2),
    },
    "t3_i_010": {"reaccion_1": "c", "reaccion_2": "b", "libro_mesa": 2 * G, "suelo": 12 * G},
    "t3_i_011": {
        "sentido": "a",
        "aceleracion": DOUBLE_A,
        "tension": 4 * (G * sin(45) + DOUBLE_A),
        "equilibrio": 6 * sin(30) / sin(45),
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
        if field["type"] == "vector":
            assert field["expected_components"] == pytest.approx(list(value), rel=1e-5)
            continue
        assert field["expected_value"] == pytest.approx(value, rel=1e-5, abs=1e-6)
        assert abs(float(f"{value:.3g}") - field["expected_value"]) <= field["tolerance"], (exercise_id, field_id)
