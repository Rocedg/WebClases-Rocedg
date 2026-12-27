"""Independent numerical checks for every T5 (work and energy) expected answer.

Each value is recomputed from the statement data, by another route than the written solution when there
is one: numerical integration for variable forces, Newton's equations and kinematics for energy balances,
and numerical maxima and roots for extreme values. The script also fails if a numeric, function or choice
field is left unchecked, and checks that the answer rounded to three significant figures is graded as correct.
"""

from __future__ import annotations

import math
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from services.exercise_attempt_service import _functions_equivalent
from services.exercise_bank_loader import load_topic_bank

ROOT = Path(__file__).resolve().parents[1]
BANK_PATH = ROOT / "content" / "exercises" / "1bach" / "t5"
G = 9.81  # m/s², the value used in every lesson and exercise


def three_sig_figs(value: float) -> float:
    if value == 0:
        return 0.0
    return round(value, 2 - int(math.floor(math.log10(abs(value)))))


def integral(function, start: float, end: float, steps: int = 2000) -> float:
    """Simpson's rule; exact for the straight stretches and parabolas of the bank."""
    h = (end - start) / steps
    total = function(start) + function(end)
    for i in range(1, steps):
        total += (4 if i % 2 else 2) * function(start + i * h)
    return total * h / 3


def root(function, low: float, high: float) -> float:
    """Bisection; the function must change sign between low and high."""
    sign = function(low) > 0
    for _ in range(200):
        middle = (low + high) / 2
        if (function(middle) > 0) == sign:
            low = middle
        else:
            high = middle
    return (low + high) / 2


def slope(function, x: float, h: float = 1e-5) -> float:
    return (function(x + h) - function(x - h)) / (2 * h)


def final_speed(acceleration: float, distance: float, v0: float = 0.0) -> float:
    """Speed after a distance with constant acceleration (kinematics, not energy)."""
    return math.sqrt(v0 * v0 + 2 * acceleration * distance)


def speed(kinetic: float, mass: float) -> float:
    return math.sqrt(2 * kinetic / mass)


# Every checked numeric answer: (exercise, field) -> independently computed value, in the unit of the field.
def expected_values() -> dict[tuple[str, str], float]:
    E: dict[tuple[str, str], float] = {}

    def put(eid, **values):
        for fid, value in values.items():
            E[(f"t5_{eid}", fid)] = value

    cos = lambda degrees: math.cos(math.radians(degrees))
    sin = lambda degrees: math.sin(math.radians(degrees))

    # w · work and variable forces
    put("w_001", w_f=20 * 5 * cos(0), w_r=8 * 5 * cos(180), w_t=(20 - 8) * 5)
    put("w_002", fx=30 * cos(60), w=30 * 4 * cos(60), wy=30 * sin(60) * 4 * cos(90))
    put("w_003", w=12 * 7 * cos(180), k0=12 * 7)
    put("w_004", w_h=0)
    put("w_005", p=3 * G, w_p=3 * G * 2 * cos(180), w_c=3 * G * 2, w_t=0)
    force, move = (4, 3), (5, -2)
    angle = math.degrees(math.atan2(3, 4) - math.atan2(-2, 5))
    put("w_006", w=math.hypot(*force) * math.hypot(*move) * cos(angle), f=math.hypot(*force), d=math.hypot(*move), ang=angle)
    f1, f2 = (lambda x: 10), (lambda x: 10 * (5 - x) / 2)
    put("w_007", w1=integral(f1, 0, 3), w2=integral(f2, 3, 5), v=speed(integral(f1, 0, 3) + integral(f2, 3, 5), 5))
    work = integral(lambda x: 12 * x / 4, 0, 4)
    put("w_008", w=work, fm=work / 4, v=speed(work, 3))
    vmax = final_speed(8 / 2, 2)
    put("w_009", w1=8 * 2, w2=-4 * 3, vmax=vmax, vf=final_speed(-4 / 2, 3, vmax))
    parts = [integral(lambda x: 3 * x, 0, 2), integral(lambda x: 6, 2, 5), integral(lambda x: 6 * (6 - x), 5, 6)]
    put("w_011", w1=parts[0], w2=parts[1], w3=parts[2], wt=sum(parts), v=speed(sum(parts), 6))
    # Track A is a straight ramp with sin = 5/10, so Newton's equation gives the final speed.
    put("w_012", wp=2 * G * 0.5 * 10, wa=-3 * 10, wb=-3 * 16, va=final_speed(G * 5 / 10 - 3 / 2, 10), vb=speed(2 * G * 5 - 3 * 16, 2))
    put("w_010", w2=integral(lambda x: 3 * x * x, 0, 2), x64=root(lambda x: integral(lambda s: 3 * s * s, 0, x, 20) - 64, 0, 10))
    stop = 3**2 / (2 * 0.1 * G)
    put("w_013", wt=0, wr=-0.1 * 0.2 * G * 2 * math.pi * 0.5, d=stop, n=stop / (2 * math.pi * 0.5))

    def box_energy(theta):
        normal = 10 * G - 50 * sin(theta)
        return (50 * cos(theta) - 0.3 * normal) * 3

    best = root(lambda theta: slope(box_energy, theta, 1e-3), 0, 60)
    put("w_014", k60=box_energy(60), ang=best, kmax=box_energy(best))

    # k · kinetic energy and power
    put("k_001", v2=3**2, k1=0.5 * 2 * 3**2, k2=0.5 * 2 * (-3) ** 2)
    put("k_002", k1=0.5 * 80 * 5**2, k2=0.5 * 80 * 10**2, razon=(10 / 5) ** 2, w=0.5 * 80 * (10 - 5) * (10 + 5))
    put("k_003", v1=speed(50, 4), k2=50 + 50, v2=speed(100, 4))
    put("k_007", w=12 * 1000, p=12000 / 8, e=12000 / 8 * 3600 / 3.6e6)
    braking = (20**2 - 10**2) / (2 * 25)
    put("k_004", w=-1000 * braking * 25 / 1000, f=1000 * braking, d=10**2 / (2 * braking))
    put("k_005", d1=20**2 / (2 * 6000 / 1000), d2=40**2 / (2 * 6000 / 1000))
    work = integral(lambda x: 4 * x, 0, 2) + integral(lambda x: 8, 2, 5)
    put("k_006", w=work, v=math.sqrt(2**2 + 2 * work / 2))
    put("k_010", p=100 * 4 * cos(60), w=100 * cos(60) * (4 * 30), p0=100 * 4)
    useful = 500 * G * (2 * 10)
    put("k_008", pu=useful / 10 / 1000, pe=useful / 0.75 / 10 / 1000, ee=useful / 0.75 / 1000, ep=useful * (1 / 0.75 - 1) / 1000)
    uphill = 800 + 1000 * G * 5 / 100
    put("k_009", p1=800 * 15 / 1000, p2=uphill * 15 / 1000, v=800 * 15 / uphill)
    put("k_011", w=500 * 4 + 200 * 6, pm=(500 * 4 + 200 * 6) / 10, v4=speed(500 * 4, 100), v10=speed(500 * 4 + 200 * 6, 100))
    v_power = lambda t: speed(40000 * t, 1000)
    # t = s² removes the square root, so the integral of v(t) is exact.
    put("k_012", v=v_power(5), f=40000 / v_power(5), a=slope(v_power, 5), d=integral(lambda s: v_power(s * s) * 2 * s, 0, math.sqrt(5)))

    # g · gravitational energy
    put("g_001", u=3 * G * 5, du=3 * G * 5 - 0, wp=3 * G * 5 * cos(180))
    put("g_002", us=1.2 * G * 1.80, um=1.2 * G * (1.80 - 0.80), du=-1.2 * G * (1.80 - 0.80))
    put("g_003", v1=G * math.sqrt(2 * 10 / G), v2=G * math.sqrt(2 * 20 / G))
    put("g_004", v=final_speed(G, 3, 2))
    rise = 14 / G
    put("g_005", h=14 * rise - G * rise**2 / 2, v=14 - G * (14 - math.sqrt(14**2 - 2 * G * 5)) / G)
    put("g_007", vmin=final_speed(G, 8), h=11**2 / (2 * G))
    v_b = final_speed(G, 20 - 5)
    put("g_006", vb=v_b, vc=final_speed(G, 20 - 12), n=400 * G + 400 * v_b**2 / 15)
    gravity = (60 - (-60)) / 4 / 2
    put("g_008", g=gravity, h0=root(lambda h: -60 + 30 * h, 0, 4), v=final_speed(gravity, 4))
    up, down = G * (sin(30) + 0.2 * cos(30)), G * (sin(30) - 0.2 * cos(30))
    length = 6**2 / (2 * up)
    put("g_009", d=length, v=final_speed(down, length), perd=100 * (1 - down / up))
    a = (3 - 2) * G / (3 + 2)
    tension = 2 * (G + a)
    put("g_010", v=final_speed(a, 1.5), w2=tension * 1.5, w3=-tension * 1.5, t=3 * (G - a))

    # e · elastic energy
    spring = lambda k, start, end: integral(lambda x: k * x, start, end, 20)
    put("e_001", x=10 / 100, f=200 * 0.10, u=spring(200, 0, 0.10))
    put("e_002", u1=spring(150, 0, 0.05), u2=spring(150, 0, 0.10), razon=spring(150, 0, 0.10) / spring(150, 0, 0.05))
    put("e_003", u=spring(100, 0, 0.12), w1=-spring(100, 0.12, 0), w2=-spring(100, 0, 0.12))
    put("e_004", w1=spring(250, 0, 0.08), w2=spring(250, 0.08, 0.16), razon=spring(250, 0.08, 0.16) / spring(250, 0, 0.08))
    put("e_009", k=2 * 0.90 / 0.15**2, u=0.90 * (20 / 15) ** 2)
    put("e_010", u=spring(120, 0, 0.10), v=0.10 * math.sqrt(120 / 0.3))
    put("e_005", v1=speed(spring(200, 0.05, 0.10), 0.5), v2=0.10 * math.sqrt(200 / 0.5), h=spring(200, 0, 0.10) / (0.5 * G))
    # Harmonic motion about the equilibrium point, with the release point as amplitude.
    amplitude = 0.5 * G / 100
    put("e_006", xeq=100 * amplitude, xmax=100 * 2 * amplitude, v=amplitude * math.sqrt(100 / 0.5))
    put("e_007", f=100 * 0.10 + 200 * 0.10, u=spring(100, 0, 0.10) + spring(200, 0, 0.10), k=(100 * 0.10 + 200 * 0.10) / 0.10)
    put("e_008", x1=100 * 10 / 100, x2=100 * 10 / 200, u=10 * (10 / 100 + 10 / 200) / 2, k=10 / (10 / 100 + 10 / 200))

    # b · energy balances
    put("b_001", k=2 * G * 4 - 30, v=speed(2 * G * 4 - 30, 2), perd=100 * 30 / (2 * G * 4))
    friction = 2 * (G * sin(30) - 5**2 / (2 * 5))
    put("b_002", e=friction * 5, f=friction, mu=friction / (2 * G * cos(30)))
    v0 = 0.15 * math.sqrt(400 / 0.5)
    put("b_003", u=spring(400, 0, 0.15), v=v0, d=v0**2 / (2 * 0.3 * G))
    v_low = speed(integral(lambda t: 0.5 * G * math.sin(t) * 1, 0, math.radians(60)), 0.5)
    put("b_006", v=v_low, t=0.5 * G + 0.5 * v_low**2 / 1)
    put("b_008", wu=200 * G * 6 / 1000, pu=200 * G * (6 / 10) / 1000, pc=200 * G * (6 / 10) / 0.8 / 1000, ep=200 * G * 6 * 0.25 / 1000)
    fall = lambda x: 2 * G * (0.5 + x) - 500 * x * x
    balance = root(lambda x: 2 * G - 1000 * x, 0, 1)
    put("b_004", x=100 * root(fall, 0.05, 1), xv=100 * balance, v=speed(fall(balance), 2))
    top = math.sqrt(4 * G)
    height = 2 * 4 + top**2 / (2 * G)
    put("b_005", v=top, h=height, n=(300 * G + 300 * 2 * G * height / 4) / 1000)
    heights = [0.80]
    while heights[-1] >= 0.40:
        heights.append(heights[-1] * 0.85)
    put("b_007", h1=heights[1], h3=heights[3], v=final_speed(G, heights[3]), n=len(heights) - 1)
    put("b_009", wp=3 * G * 2, k=3 * G * 2 - 20, em=-20, int=20)
    a = (30 - 2 * G) / 2
    put("b_013", k=0.5 * 2 * 2 * a * 3, v=final_speed(a, 3))
    start, sensor = 0.5 * G * 0.40, 0.5 * G * 0.10 + 0.5 * 0.5 * 2.2**2
    put("b_014", ei=start, ef=sensor, p=100 * (start - sensor) / start, f=(start - sensor) / 1.2, v=final_speed(G, 0.30))
    well = lambda x: 2 * x * x - 4 * x
    minimum = root(lambda x: slope(well, x), -5, 5)
    put("b_012", xeq=minimum, f3=-slope(well, 3))
    cubic = lambda x: x**3 - 3 * x
    peak, valley = root(lambda x: slope(cubic, x), -3, 0), root(lambda x: slope(cubic, x), 0, 3)
    put("b_010", x1=peak, x2=valley, v=speed(cubic(peak) - cubic(valley), 1))
    put("b_011", x1=root(lambda x: well(x) - 6, -5, 1), x2=root(lambda x: well(x) - 6, 1, 5), xm=minimum, v=speed(6 - well(minimum), 1))
    return E


# Function answers, as the numerical integral or derivative that defines them.
FUNCTIONS = {
    ("t5_w_010", "wx"): lambda x: integral(lambda s: 3 * s * s, 0, x, 20),
    ("t5_b_012", "fx"): lambda x: -slope(lambda s: 2 * s * s - 4 * s, x),
    ("t5_b_010", "fx"): lambda x: -slope(lambda s: s**3 - 3 * s, x),
}

# Correct option of every choice field, reviewed by hand with the physics written next to it.
CHOICES = {
    ("t5_w_003", "destino"): "int",  # friction warms sledge and snow
    ("t5_w_004", "sube_f"): "pos",  # force and displacement below 90°
    ("t5_w_004", "sube_p"): "neg",  # weight and displacement above 90°
    ("t5_w_012", "comp"): "igual",  # the weight is conservative
    ("t5_k_007", "mag"): "e",  # power times time
    ("t5_k_005", "comp"): "cuatro",  # d is proportional to v²
    ("t5_k_011", "f"): "dism",  # F = P/v and v grows
    ("t5_k_012", "comp"): "mayor",  # 66.7 m against 50 m
    ("t5_g_002", "cero"): "igual",  # only differences matter
    ("t5_g_003", "masa"): "igual",  # the mass cancels
    ("t5_g_004", "curvo"): "igual",  # same drop, no friction
    ("t5_g_005", "sentido"): "no",  # K does not know the sign of v
    ("t5_g_007", "despues"): "vuelve",  # 6.17 m is below the top
    ("t5_g_006", "cima"): "no",  # 22 m is above A, released from rest
    ("t5_e_009", "encaja"): "dos",  # k = 80 N/m gives 0.10 J and 0.40 J
    ("t5_e_010", "que"): "f",  # kx is a force
    ("t5_e_006", "donde"): "eq",  # zero net force
    ("t5_e_007", "parte"): "dos",  # 1 J of 1.5 J
    ("t5_e_008", "mas"): "blando",  # U = F²/(2k) with the same F
    ("t5_b_006", "dir"): "hor",  # tangent to the arc at the bottom
    ("t5_b_009", "peso"): "u",  # internal force of block + Earth
    ("t5_b_013", "imp"): "neg",  # K starts at zero
    ("t5_b_013", "err"): "doble",  # as work and as potential energy
    ("t5_b_012", "est"): "est",  # minimum of U
    ("t5_b_010", "est"): "valle",  # minimum of U
    ("t5_b_011", "ext"): "vuelve",  # K = 0 but the force is not zero
}


def validate_math() -> list[str]:
    # The PAU exercises keep the official results; only the own ones are recomputed here.
    exercises = [item for item in load_topic_bank(BANK_PATH)["exercises"] if "_pau_" not in item["id"]]
    expected = expected_values()
    errors: list[str] = []
    seen: set[tuple[str, str]] = set()
    for exercise in exercises:
        for field in exercise["response_fields"]:
            key = (exercise["id"], field["id"])
            label = f"{key[0]}.{key[1]}"
            if field["type"] == "numeric":
                if key not in expected:
                    errors.append(f"{label}: numeric field without an independent check")
                    continue
                seen.add(key)
                value, tolerance = float(field["expected_value"]), float(field["tolerance"])
                if abs(value - expected[key]) > max(1e-6, 1e-6 * abs(value)):
                    errors.append(f"{label}: stored {value}, recomputed {expected[key]}")
                if abs(three_sig_figs(expected[key]) - value) > tolerance + 1e-12:
                    errors.append(f"{label}: 3 s.f. answer {three_sig_figs(expected[key])} is outside tolerance {tolerance}")
            elif field["type"] == "function":
                function = FUNCTIONS.get(key)
                if function is None:
                    errors.append(f"{label}: function field without an independent check")
                    continue
                seen.add(key)
                forms = [field["canonical_expression"], *field.get("accepted_forms", [])]
                for form in forms:
                    for x in (0.5, 1.0, 2.5, 4.0):
                        given = eval(form.replace("^", "**"), {"__builtins__": {}}, {field["variable"]: x})  # noqa: S307 - trusted bank text
                        if abs(given - function(x)) > 1e-5:
                            errors.append(f"{label}: {form} differs from the recomputed function at {x}")
                            break
                    if not _functions_equivalent(form, field["canonical_expression"]):
                        errors.append(f"{label}: accepted form {form} is not graded as equivalent")
            elif field["type"] == "single_choice":
                if CHOICES.get(key) != field["correct_option_id"]:
                    errors.append(f"{label}: correct option {field['correct_option_id']} not confirmed")
                seen.add(key)
            else:
                errors.append(f"{label}: unexpected field type {field['type']}")
    missing = (set(expected) | set(FUNCTIONS) | set(CHOICES)) - seen
    if missing:
        errors.append(f"checks for fields that no longer exist: {sorted(missing)}")
    return errors


def main() -> int:
    errors = validate_math()
    if errors:
        print("T5 mathematical validation failed:")
        for error in errors:
            print(f"- {error}")
        return 1
    print(f"T5 mathematical validation passed ({len(expected_values()) + len(FUNCTIONS) + len(CHOICES)} fields checked).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
