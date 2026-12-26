from __future__ import annotations

import pytest

from app import app as flask_app, load_exercise_catalogue
from models import ExerciseAttempt, ExerciseResponse
from services.exercise_attempt_service import (
    GRADE_CORRECT,
    GRADE_INCORRECT,
    GRADE_PENDING_REVIEW,
    response_fields,
    start_or_resume_attempt,
    submit_attempt,
)
from services.exercise_units import split_value_and_unit


SPEED = {"id": "v", "label": "Velocidad", "type": "numeric", "expected_value": 10, "tolerance": 0.05, "unit": "m/s"}
FORCE = {**SPEED, "expected_value": 500, "tolerance": 0.5, "unit": "N"}
LENGTH_MM = {**SPEED, "expected_value": 25, "tolerance": 0.1, "unit": "mm"}
ANGLE = {**SPEED, "expected_value": 30, "tolerance": 0.1, "unit": "°"}
VECTOR = {"id": "v", "label": "Velocidad", "type": "vector", "expected_components": [10, -5], "tolerance": 0.05, "unit": "m/s"}


def exercise_with(field, topic="t1"):
    return {"id": "units_test", "version": 1, "title": "Unidades", "topic": topic, "response_fields": [field]}


def grade(field, raw_value, topic="t1"):
    with flask_app.app_context():
        exercise = exercise_with(field, topic)
        attempt, _ = start_or_resume_attempt("Guest", exercise)
        submit_attempt("Guest", attempt.id, exercise, {"v": raw_value})
        response = attempt.responses[0]
        return response.grading_status, response.feedback


@pytest.mark.parametrize(
    ("field", "raw_value", "status"),
    [
        (SPEED, "10", GRADE_CORRECT),
        (SPEED, "10 m/s", GRADE_CORRECT),
        (SPEED, "36 km/h", GRADE_CORRECT),
        (SPEED, "10 km/h", GRADE_INCORRECT),
        (SPEED, "12 m/s", GRADE_INCORRECT),
        (SPEED, "", GRADE_INCORRECT),
        (SPEED, "diez m/s", GRADE_PENDING_REVIEW),
        (FORCE, "0,5 kN", GRADE_CORRECT),
        (LENGTH_MM, "25 mm", GRADE_CORRECT),
        (LENGTH_MM, "0,025 m", GRADE_CORRECT),
        (ANGLE, "0,5236 rad", GRADE_CORRECT),
        (VECTOR, "(10; -5)", GRADE_CORRECT),
        (VECTOR, "(36; -18) km/h", GRADE_CORRECT),
        (VECTOR, "(10; -5) km/h", GRADE_INCORRECT),
    ],
)
def test_equivalent_units_are_converted(field, raw_value, status):
    assert grade(field, raw_value)[0] == status


def test_feedback_says_when_only_the_chosen_unit_is_wrong():
    assert grade(SPEED, "10 km/h")[1] == "El número sería correcto en m/s. Revisa la unidad que has elegido."
    assert "sería correcto" not in (grade(SPEED, "12 km/h")[1] or "")


def test_unit_stays_fixed_in_t0_and_in_conversion_fields():
    fixed = {**SPEED, "fixed_unit": True}
    assert response_fields(exercise_with(fixed))[0]["unit_options"] == []
    assert response_fields(exercise_with(SPEED, "t0"))[0]["unit_options"] == []
    assert response_fields(exercise_with({**SPEED, "unit": "m/s²"}))[0]["unit_options"] == []
    # Copying the data without converting it must not count as an answer.
    assert grade(fixed, "36 km/h")[0] != GRADE_CORRECT


def test_catalogue_conversion_fields_are_fixed():
    fixed = {
        (exercise["id"], field["id"])
        for exercise in load_exercise_catalogue()["exercises"]
        for field in exercise["response_fields"]
        if field.get("fixed_unit")
    }
    assert fixed >= {
        ("t1_u_005", "va"), ("t1_u_005", "vb"), ("t1_u_008", "v"),
        ("t1_a_014", "vmax"), ("t1_a_014", "kmh"), ("t2_c_001", "angle"),
    }


def test_split_value_and_unit():
    assert split_value_and_unit("1,5 km", ["m", "km"]) == ("1,5", "km")
    assert split_value_and_unit("1 000", ["m", "km"]) == ("1 000", "")


def test_form_preselects_the_exercise_unit_and_keeps_the_chosen_one():
    client = flask_app.test_client()
    client.post("/login", data={"username": "Guest", "password": "studentpass"})
    client.post("/exercise/t1_r_001/start")
    with flask_app.app_context():
        attempt_id = ExerciseAttempt.query.one().id
    url = f"/exercise/t1_r_001/attempt/{attempt_id}"
    assert '<option value="m" selected>' in client.get(url).get_data(as_text=True)

    client.post(f"{url}/draft", data={"response_xa": "-0,3", "unit_xa": "km"})
    html = client.get(url).get_data(as_text=True)
    assert '<option value="km" selected>' in html
    assert 'value="-0,3"' in html
    with flask_app.app_context():
        response = ExerciseResponse.query.filter_by(field_id="xa").one()
        assert (response.raw_value, response.normalized_value) == ("-0,3 km", "-0.3")

    # An empty answer stays empty although a unit is always selected.
    client.post(f"{url}/draft", data={"response_xa": "", "unit_xa": "m"})
    with flask_app.app_context():
        assert ExerciseResponse.query.filter_by(field_id="xa").one().raw_value == ""
