"""Invented answers for any exercise field.

Shared by `seed_staging.py` (demo students) and the browser tests in `e2e/`.
The answers are built from the exercise JSON, so they keep working when
exercises are added or rewritten.
"""

from decimal import Decimal


def plain_number(value):
    """Write a number the way a student would type it: 0,05 instead of 5e-2."""
    return format(Decimal(str(value)), "f").replace(".", ",")


def correct_answer(field):
    """The answer the grader expects, or None if the field is not auto-graded."""
    kind = field.get("type")
    if kind == "numeric" and field.get("expected_value") is not None:
        return plain_number(field["expected_value"])
    if kind == "vector" and field.get("expected_components"):
        return "(" + "; ".join(plain_number(item) for item in field["expected_components"]) + ")"
    if kind == "single_choice":
        return field.get("correct_option_id")
    if kind == "unit_expression":
        return field.get("expected_value")
    if kind == "function":
        return field.get("canonical_expression") or next(iter(field.get("accepted_forms") or []), None)
    if kind == "short_text":
        return next(iter(field.get("accepted_forms") or []), None)
    return None


def _clearly_different(value, tolerance):
    value = Decimal(str(value))
    return plain_number(value + abs(value) + 10 * Decimal(str(tolerance or 0)) + 7)


def wrong_answer(field):
    """A well-written but wrong answer, or None if the field is not auto-graded."""
    if correct_answer(field) is None:
        return None
    kind = field["type"]
    if kind == "numeric":
        tolerance = field.get("tolerance", field.get("absolute_tolerance", field.get("abs_tolerance", 0)))
        return _clearly_different(field["expected_value"], tolerance)
    if kind == "vector":
        changed = [_clearly_different(item, field.get("tolerance", 0)) for item in field["expected_components"]]
        return "(" + "; ".join(changed) + ")"
    if kind == "single_choice":
        # Some questions have a single option; the only way to fail is not to answer.
        return next((item["id"] for item in field["options"] if item["id"] != field["correct_option_id"]), "")
    return {"unit_expression": "mol^7", "function": "98765", "short_text": "no lo sé"}[kind]
