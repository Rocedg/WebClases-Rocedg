"""Independent numerical checks for the rewritten T6 blocks (momentum and collisions).

Each value is recomputed from the statement data. The script fails if a field of a rewritten block is
left unchecked, and if the answer rounded to three significant figures would be graded as wrong.
Add a block letter to REWRITTEN_BLOCKS when its exercises are rewritten.
"""

from __future__ import annotations

import math
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from services.exercise_bank_loader import load_topic_bank

ROOT = Path(__file__).resolve().parents[1]
BANK_PATH = ROOT / "content" / "exercises" / "1bach" / "t6"
G = 9.81  # m/s², the value used in every lesson and exercise
REWRITTEN_BLOCKS = {"i", "s", "x", "c", "a"}


def three_sig_figs(value: float) -> float:
    if value == 0:
        return 0.0
    return round(value, 2 - int(math.floor(math.log10(abs(value)))))


def integrate(force, start: float, end: float, steps: int = 2000) -> float:
    """Midpoint rule: impulse as the area under F(t)."""
    dt = (end - start) / steps
    return sum(force(start + (k + 0.5) * dt) for k in range(steps)) * dt


def collide(m1: float, u1: float, m2: float, u2: float, e: float) -> tuple[float, float, float, float]:
    """1D collision: final velocities, kinetic energy before and kinetic energy lost."""
    common = (m1 * u1 + m2 * u2) / (m1 + m2)
    v1 = common - e * m2 * (u1 - u2) / (m1 + m2)
    v2 = common + e * m1 * (u1 - u2) / (m1 + m2)
    before = kinetic((m1, u1), (m2, u2))
    return v1, v2, before, before - kinetic((m1, v1), (m2, v2))


def kinetic(*bodies: tuple[float, float]) -> float:
    return sum(m * v * v / 2 for m, v in bodies)


def expected_values() -> dict[tuple[str, str], float | tuple[float, float]]:
    """Every checked numeric or vector answer: (exercise, field) -> independently computed value."""
    E: dict[tuple[str, str], float | tuple[float, float]] = {}

    def put(eid, **values):
        for fid, value in values.items():
            E[(eid, fid)] = value

    # i · impulse
    put("t6_i_001", p_antes=0.40 * 5, p_despues=0.40 * -3, dp=0.40 * (-3 - 5))
    put("t6_i_002", p_a=2 * 3, p_b=1 * -4, p_total=2 * 3 + 1 * -4)
    put("t6_i_003", dv=6 - (-2), impulso=0.50 * (6 - (-2)))
    put("t6_i_004", impulso=integrate(lambda t: 20, 0, 0.30), v=20 / 1.5 * 0.30)
    pulse = integrate(lambda t: 100 * (1 - abs(t - 0.020) / 0.020), 0, 0.040)
    put("t6_i_005", impulso=pulse, f_media=pulse / 0.040, v=pulse / 0.050)
    first, second = integrate(lambda t: 30, 0, 0.20), integrate(lambda t: -10, 0.20, 0.50)
    put("t6_i_006", i_1=first, i_2=second, i_total=first + second, v_f=1 + (first + second) / 1.5)
    speed = math.sqrt(2 * G * 1.20)
    put(
        "t6_i_007",
        v=speed,
        f_baldosa=0.060 * (speed / 0.0050 + G),
        f_espuma=0.060 * (speed / 0.080 + G),
        t_min=1000 * speed / (20 / 0.060 - G),
    )
    put("t6_i_008", impulso=4.5 * 14, f_volante=4.5 * 14 / 0.030, f_airbag=4.5 * 14 / 0.15)
    put("t6_i_009", dp=0.20 * (-6 - 8), i_pared=-0.20 * (-6 - 8), f_media=0.20 * (-6 - 8) / 0.010)
    deceleration = 0.20 * G
    put("t6_i_010", v_f=5 - 12 / 3, t_1=(5 - 1) / deceleration, t_parada=5 / deceleration)
    friction = 0.30 * 2 * G
    start = friction / 6
    net = integrate(lambda t: 6 * t - friction, start, 2)
    put("t6_i_011", t_0=start, impulso=net, v=net / 2)
    flow, jet, plate = 2.5, 12, 4
    put(
        "t6_i_012",
        f_a=flow * jet,
        f_b=flow * 2 * jet,
        m_c=flow / jet * (jet - plate),
        f_c=flow / jet * (jet - plate) ** 2,
    )

    # s · systems
    put("t6_s_001", p_f=0)
    put("t6_s_002", p_i=2 * 3, i_ext=2 * 0.050, pct=100 * 2 * 0.050 / (2 * 3))
    put("t6_s_003", d_barca=60 * 3 / (60 + 120), d_persona=120 * 3 / (60 + 120))
    put("t6_s_004", p_total=6 + 0, i_2=4 - 0, f_2=(4 - 0) / (0.20 - 0.10))
    put("t6_s_005", p_f=4 - 1.5, v_f=(4 - 1.5) / 2, dec=((4 - 1.5) ** 2 - 4**2) / (2 * 2))
    put("t6_s_006", v_b=((3 * 12 - 1 * 30) / 2, (3 * -15 - 1 * 0) / 2), i_peso=3 * G * 0.010)
    dp, weight = 0.50 * (5 - -6), 0.50 * G
    short, long = dp / 0.010 + weight, dp / 0.20 + weight
    put("t6_s_007", dp=dp, f_breve=short, f_largo=long, err_breve=100 * weight / short, err_largo=100 * weight / long)
    v, _, _, lost = collide(2, 4, 3, -1, 0)
    put("t6_s_008", p=2 * 4 + 3 * -1, v=v, perdida=lost)
    put("t6_s_009", v_1=5 * 4 / 60, v_2=5 * 4 / 60 + 5 * 4 / 55, v_junto=10 * 4 / 60)
    v = collide(1, 6, 2, 0, 0)[0]
    put("t6_s_010", v=v, i_a=1 * (v - 6), i_b=2 * v)

    # x · separations
    put("t6_x_001", p_1=50 * 3, p_2=-50 * 3, v_2=-50 * 3 / 75)
    put("t6_x_002", v=-5 * 100 / 500, e_canon=kinetic((500, 1)), e_bala=kinetic((5, 100)))
    put("t6_x_003", p=2 * 8, v=-2 * 8 / 4, e=kinetic((2, 8), (4, 4)))
    v = 10 * 4 / 6
    put("t6_x_004", v=v, e=kinetic((6, v)) - kinetic((10, 4)))
    third = (-(6 + 0), -(0 - 6))
    put("t6_x_005", v_3=third, modulo=math.hypot(*third), angulo=math.degrees(math.atan2(third[1], third[0])))
    a, b = math.radians(30), math.radians(-45)
    det = 2 * math.cos(a) * 3 * math.sin(b) - 3 * math.cos(b) * 2 * math.sin(a)
    v_a, v_b = 5 * 4 * 3 * math.sin(b) / det, -5 * 4 * 2 * math.sin(a) / det
    put("t6_x_006", v_a=v_a, v_b=v_b, e=kinetic((2, v_a), (3, v_b)) - kinetic((5, 4)))
    p = math.sqrt(2 * 96 / (1 / 1 + 1 / 3))
    put("t6_x_007", v_1=p / 1, v_2=-p / 3, pct=100 * kinetic((1, p)) / 96)
    put("t6_x_008", v_1=12 + 5, v_2=-4 + 5, e_i=kinetic((4, 5)), e_f=kinetic((1, 17), (3, 1)))

    # c · collisions
    v, _, before, lost = collide(2, 3, 1, 0, 0)
    put("t6_c_001", v=v, e_i=before, e_f=before - lost, perdida=lost)
    v, _, before, lost = collide(1, 4, 1, -2, 0)
    put("t6_c_002", v=v, perdida=lost, pct=100 * lost / before)
    v, _, before, lost = collide(0.010, 300, 1.49, 0, 0)
    put("t6_c_003", v=v, perdida=lost, pct=100 * lost / before)
    put("t6_c_004", v_a=(2 + 3) * 2 / 2, mu=2**2 / (2 * G * 1.25))
    put(
        "t6_c_005",
        p_i=0.20 * 3,
        e_i=kinetic((0.20, 3)),
        e_2=kinetic((0.20, 1.5), (0.20, 1.5)),
        e_3=kinetic((0.20, -1), (0.20, 4)),
    )
    v_1, v_2, before, lost = collide(1, 4, 3, 0, 1)
    put("t6_c_006", v_1=v_1, v_2=v_2, e_f=before - lost)
    v = math.sqrt(2 * G * 1)
    v_p = collide(0.600, v, 0.060, -v, 1)[1]
    put("t6_c_007", v=v, v_p=v_p, h=v_p**2 / (2 * G))
    put(
        "t6_c_008",
        p_i=0.30 * 2 + 0.10 * -2,
        p_f=0.30 * 0 + 0.10 * 4,
        e_i=kinetic((0.30, 2), (0.10, -2)),
        e_f=kinetic((0.30, 0), (0.10, 4)),
    )
    _, _, before, largest = collide(2, 5, 3, 0, 0)
    e = math.sqrt(1 - 0.40 * before / largest)
    v_1, v_2, _, lost = collide(2, 5, 3, 0, e)
    assert math.isclose(lost, 0.40 * before)
    put("t6_c_009", max=100 * largest / before, e=e, v_1=v_1, v_2=v_2)
    put("t6_c_010", acerca=5 - 1, separa=4 - 2, e=(4 - 2) / (5 - 1))
    v, _, _, lost = collide(3, 4, 1, -4, 0)
    put("t6_c_011", v=v, perdida=lost)
    v_a, v_b, _, _ = collide(0.50, 4, 0.30, -4, 1)
    put("t6_c_012", v_a=v_a, v_b=v_b)
    v_a, v_b, before, lost = collide(1, 6, 1, 0, 0.50)
    put("t6_c_013", v_a=v_a, v_b=v_b, pct=100 * lost / before)
    heights = [2 * 0.80 ** (2 * bounce) for bounce in range(12)]
    fall = math.sqrt(2 * 2 / G)
    put(
        "t6_c_014",
        h_1=heights[1],
        h_3=heights[3],
        n_bote=next(k for k, h in enumerate(heights) if h < 0.20),
        t_total=fall + sum(2 * fall * 0.80**k for k in range(1, 400)),
    )
    v_a, v_b, v = (0.40 - 0.10) / 0.10, (0.90 - 1.00) / 0.10, (0.88 - 0.82) / 0.10
    m_b = 0.40 * (v_a - v) / (v - v_b)
    put("t6_c_015", v_a=v_a, v_b=v_b, v=v, m_b=m_b, perdida=collide(0.40, v_a, m_b, v_b, 0)[3])
    joint = (1200 * 15 / 2800, 1600 * 10 / 2800)
    speed = math.hypot(*joint)
    put(
        "t6_c_016",
        v=joint,
        modulo=speed,
        angulo=math.degrees(math.atan2(joint[1], joint[0])),
        d=speed**2 / (2 * 0.70 * G),
    )
    # Elastic, equal masses: |u - vA|² + vA² = u² with vA at 30°, solved for vA; vB is what is left.
    v_a = 5 * math.cos(math.radians(30))
    b_x, b_y = 5 - v_a * math.cos(math.radians(30)), -v_a * math.sin(math.radians(30))
    assert math.isclose(v_a**2 + b_x**2 + b_y**2, 5**2)
    angle_b = math.degrees(math.atan2(b_y, b_x))
    put("t6_c_017", entre=30 - angle_b, v_a=v_a, v_b=math.hypot(b_x, b_y), angulo=angle_b)
    v, _, before, lost = collide(2, 6, 1, 0, 0)
    put("t6_c_018", v_alumno=math.sqrt(2 * before / 3), v=v, perdida=lost)

    # a · several laws together
    pulse = integrate(lambda t: 200 * min(1, t / 0.010, (0.040 - t) / 0.010), 0, 0.040, 4000)
    put("t6_a_001", impulso=pulse, f_media=pulse / 0.040, v_f=-5 + pulse / 0.80)
    put("t6_a_002", dp=5 * 6, f_1=5 * 6 / 0.0050, f_2=5 * 6 / 0.015)
    v, _, _, lost = collide(1000, 20, 1500, 0, 0)
    put("t6_a_003", v=v, perdida=lost / 1000, d=v**2 / (2 * 0.60 * G))
    joint_mass = 1.20 + 0.0120
    v = math.sqrt(G * 1.50 + 2 * G * 2 * 1.50)
    put(
        "t6_a_004",
        v_conjunto=v,
        v_bala=joint_mass * v / 0.0120,
        tension=joint_mass * (G + v**2 / 1.50),
    )
    v, _, before, lost = collide(1, 6, 2, 0, 0)
    put("t6_a_005", v=v, e_c=before - lost, x=math.sqrt(2 * (before - lost) / 300))
    v = math.sqrt(2 * G * 1.80)
    joint_speed = collide(1, v, 2, 0, 0)[0]
    put("t6_a_006", v=v, v_conjunto=joint_speed, h=joint_speed**2 / (2 * G))
    pulse = integrate(lambda t: 90000 * (1 - abs(t - 0.05) / 0.05), 0, 0.10)
    put("t6_a_007", impulso=pulse, v_coche=pulse / 1000, v_camion=5 - pulse / 3000)
    put(
        "t6_a_008",
        p_i=0.50 * 1.20,
        dp_i=0.50 * 0.02,
        p_f=0.80 * 0.73,
        dp_f=0.80 * 0.02,
        dif=0.50 * 1.20 - 0.80 * 0.73,
        d_dif=(0.50 + 0.80) * 0.02,
    )
    m_b = 0.50 * (4 - -1) / 2
    put("t6_a_009", m_b=m_b, e=(2 - -1) / 4, perdida=kinetic((0.50, 4)) - kinetic((0.50, -1), (m_b, 2)))
    put(
        "t6_a_010",
        p_i=0.50 * 4,
        p_f=0.50 * -2 + 1 * 3,
        e=(3 - -2) / 4,
        dec=kinetic((0.50, -2), (1, 3)) - kinetic((0.50, 4)),
    )
    rise = 40 * math.sin(math.radians(60)) / G
    v_x = 40 * math.cos(math.radians(60))
    put("t6_a_011", h=G * rise**2 / 2, v=4 * v_x / 2, x=v_x * rise + 4 * v_x / 2 * rise)

    def passed(m1, m2):
        return m2 * collide(m1, 1, m2, 0, 1)[1] ** 2 / m1

    best = max((k / 1000 for k in range(1000, 4001)), key=lambda m: passed(1, m) * passed(m, 4))
    put("t6_a_012", directo=100 * passed(1, 4), con=100 * passed(1, 2) * passed(2, 4), m_opt=best)
    return E


CHOICES = {
    ("t6_i_002", "sentido"): "derecha",
    ("t6_i_008", "motivo"): "tiempo",
    ("t6_s_001", "empuje"): "interna",
    ("t6_s_001", "peso"): "externa",
    ("t6_s_002", "modelo"): "aprox",
    ("t6_s_003", "barca"): "izquierda",
    ("t6_s_003", "rapido"): "igual",
    ("t6_s_006", "desprecia"): "si",
    ("t6_s_009", "motivo"): "masa",
    ("t6_s_010", "error"): "sistema",
    ("t6_x_002", "motivo"): "masa",
    ("t6_x_005", "dos"): "no",
    ("t6_x_007", "reparto"): "inversa",
    ("t6_x_008", "conclusion"): "igual_de",
    ("t6_c_004", "conserva"): "solo_p",
    ("t6_c_005", "cual"): "r1",
    ("t6_c_007", "origen"): "balon",
    ("t6_c_008", "tipo"): "elastico",
    ("t6_c_011", "tipo"): "perfecto",
    ("t6_c_012", "energia"): "igual",
    ("t6_c_017", "inelastico"): "menor",
    ("t6_a_001", "elastico"): "no",
    ("t6_a_002", "mejor"): "c2",
    ("t6_a_007", "motivo"): "masa",
    ("t6_a_008", "conclusion"): "compatible",
    ("t6_a_010", "posible"): "no",
    ("t6_a_011", "cm"): "entero",
    ("t6_a_012", "muchas"): "cien",
}


def validate_math() -> list[str]:
    errors: list[str] = []
    expected = expected_values()
    seen: set[tuple[str, str]] = set()
    for exercise in load_topic_bank(BANK_PATH)["exercises"]:
        if exercise["family"] not in REWRITTEN_BLOCKS or "_pau_" in exercise["id"]:
            continue
        for field in exercise["response_fields"]:
            key = (exercise["id"], field["id"])
            label = f"{key[0]}/{key[1]}"
            seen.add(key)
            if field["type"] in {"numeric", "vector"}:
                if key not in expected:
                    errors.append(f"{label}: field without an independent check")
                    continue
                value = expected[key]
                recomputed = value if field["type"] == "vector" else (value,)
                stored = field["expected_components"] if field["type"] == "vector" else [field["expected_value"]]
                for kept, wanted in zip(stored, recomputed, strict=True):
                    if abs(kept - wanted) > 1e-4 * max(1.0, abs(wanted)):
                        errors.append(f"{label}: stored {kept}, recomputed {wanted}")
                    if abs(three_sig_figs(wanted) - kept) > field["tolerance"]:
                        errors.append(f"{label}: the answer with three significant figures is graded as wrong")
            elif field["type"] == "single_choice":
                if CHOICES.get(key) != field["correct_option_id"]:
                    errors.append(f"{label}: correct option {field['correct_option_id']} not confirmed")
            else:
                errors.append(f"{label}: unexpected field type {field['type']}")
    missing = (set(expected) | set(CHOICES)) - seen
    if missing:
        errors.append(f"checks for fields that no longer exist: {sorted(missing)}")
    return errors


def main() -> int:
    errors = validate_math()
    if errors:
        print("T6 mathematical validation failed:")
        for error in errors:
            print(f"- {error}")
        return 1
    print(f"T6 mathematical validation passed ({len(expected_values()) + len(CHOICES)} fields checked).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
