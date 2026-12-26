import pytest

from app import load_exercise_catalogue
from services.exercise_attempt_service import _functions_equivalent


@pytest.mark.parametrize(
    ("given", "expected"),
    [
        ("45-4.91*t^2", "45-4.905*t^2"),
        ("45-4,9*t^2", "45-4.905*t^2"),
        ("12-9.8*t", "12-9.81*t"),
        ("20-0.307*x^2", "20-4.905*x^2/16"),
        ("3.67-0.67*x", "(11-2*x)/3"),
        ("0.111*y^2-1.78*y+3.11", "(y-2)^2/9-4*(y-2)/3"),
        ("1.57-1.57*t", "pi/2-pi*t/2"),
        ("2*sin(1.57*t)", "2*sin(pi*t/2)"),
        ("(5-2*t)*j+(-2+3*t)*i", "(-2+3*t)*i+(5-2*t)*j"),
        ("-12/x^3", "-12*x^(-3)"),
        ("2*cos(pi/2-pi*t/2)", "2*sin(pi*t/2)"),
    ],
)
def test_rounded_or_reordered_functions_are_accepted(given, expected):
    assert _functions_equivalent(given, expected)


@pytest.mark.parametrize(
    ("given", "expected"),
    [
        ("45-5*t^2", "45-4.905*t^2"),
        ("12-10*t", "12-9.81*t"),
        ("2400-10.5*t", "2400-10*t"),
        ("2400+10*t", "2400-10*t"),
        ("45-4.905*t^2+0.1*t", "45-4.905*t^2"),
        ("45-4.905*t", "45-4.905*t^2"),
        ("45-4.905*x^2", "45-4.905*t^2"),
        ("-2*sin(1.57*t)", "2*sin(pi*t/2)"),
        ("2*sin(1.5*t)", "2*sin(pi*t/2)"),
        ("2*cos(1.57*t)", "2*sin(pi*t/2)"),
        ("", "2*t"),
        ("t+", "2*t"),
        ("((t+1)^12)^12", "2*t"),
        ("9^9^9^9", "2*t"),
    ],
)
def test_wrong_functions_are_still_rejected(given, expected):
    assert not _functions_equivalent(given, expected)


def test_catalogue_functions_reject_a_two_percent_error():
    """The key is accepted, and the key with everything 2 % larger is not."""
    checked = 0
    for exercise in load_exercise_catalogue()["exercises"]:
        for field in exercise["response_fields"]:
            if field["type"] == "function":
                key = field["canonical_expression"]
                assert _functions_equivalent(f"({key})*1", key), (exercise["id"], field["id"])
                assert not _functions_equivalent(f"({key})*1.02", key), (exercise["id"], field["id"])
                checked += 1
    assert checked > 60
