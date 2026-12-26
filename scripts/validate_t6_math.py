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
REWRITTEN_BLOCKS = {"i"}


def three_sig_figs(value: float) -> float:
    if value == 0:
        return 0.0
    return round(value, 2 - int(math.floor(math.log10(abs(value)))))


def integrate(force, start: float, end: float, steps: int = 2000) -> float:
    """Midpoint rule: impulse as the area under F(t)."""
    dt = (end - start) / steps
    return sum(force(start + (k + 0.5) * dt) for k in range(steps)) * dt


def expected_values() -> dict[tuple[str, str], float]:
    """Every checked numeric answer: (exercise, field) -> independently computed value."""
    E: dict[tuple[str, str], float] = {}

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
    return E


CHOICES = {
    ("t6_i_002", "sentido"): "derecha",
    ("t6_i_008", "motivo"): "tiempo",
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
            if field["type"] == "numeric":
                if key not in expected:
                    errors.append(f"{label}: numeric field without an independent check")
                    continue
                value = expected[key]
                if abs(field["expected_value"] - value) > 1e-4 * max(1.0, abs(value)):
                    errors.append(f"{label}: stored {field['expected_value']}, recomputed {value}")
                if abs(three_sig_figs(value) - field["expected_value"]) > field["tolerance"]:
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
