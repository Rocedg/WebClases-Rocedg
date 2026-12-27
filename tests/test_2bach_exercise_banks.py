"""Checks for the original (non-PAU) exercises of 2.º de Bachillerato, topics T7 to T16."""
from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

import pytest

from app import app as flask_app, lesson_topic_key, load_exercise_catalogue
from services.exercise_attempt_service import GRADE_CORRECT, start_or_resume_attempt, submit_attempt

ROOT = Path(__file__).resolve().parents[1]
TOPICS = [f"t{number}" for number in range(7, 17)]


def own_exercises(topic: str) -> list[dict]:
    return [
        exercise
        for exercise in load_exercise_catalogue()["exercises"]
        if exercise["topic"] == topic and exercise["origin"]["kind"] == "original_teacher_bank"
    ]


def part_letters(text: str) -> list[str]:
    return re.findall(r"^\(([a-f])\)", text, flags=re.MULTILINE)


@pytest.mark.parametrize("topic", TOPICS)
def test_bank_has_thirty_exercises_covering_the_difficulty_scale(topic):
    exercises = own_exercises(topic)
    assert sorted(exercise["number"] for exercise in exercises) == list(range(1, 31))
    levels = Counter(exercise["difficulty"] for exercise in exercises)
    assert set(levels) == {1, 2, 3, 4, 5}
    assert all(exercise["course"] == "2bach" for exercise in exercises)
    assert all(exercise["status"] == "draft" for exercise in exercises)


@pytest.mark.parametrize("topic", TOPICS)
def test_parts_match_fields_and_solution(topic):
    for exercise in own_exercises(topic):
        statement, solution = exercise["statement_source"], exercise["solution_source"]
        assert not set("<$") & set(statement + solution), exercise["id"]
        parts = part_letters(statement)
        assert parts == part_letters(solution), exercise["id"]
        assert len(parts) == exercise["parts_count"], exercise["id"]
        assert set(parts) == {field["part"] for field in exercise["response_fields"]}, exercise["id"]


@pytest.mark.parametrize("topic", TOPICS)
def test_assets_are_valid_svg(topic):
    for exercise in own_exercises(topic):
        for asset in exercise["assets"]:
            assert asset["alt"], exercise["id"]
            root = ET.fromstring((ROOT / asset["path"]).read_text(encoding="utf-8"))
            assert root.attrib["viewBox"] == "0 0 640 360", exercise["id"]


@pytest.mark.parametrize("topic", TOPICS)
def test_expected_answers_grade_as_correct(topic):
    with flask_app.app_context():
        for exercise in own_exercises(topic):
            values = {
                field["id"]: field["correct_option_id"]
                if field["type"] == "single_choice"
                else str(field["expected_value"]).replace(".", ",")
                for field in exercise["response_fields"]
            }
            attempt, _ = start_or_resume_attempt("Guest", exercise)
            submit_attempt("Guest", attempt.id, exercise, values)
            wrong = [response.field_id for response in attempt.responses if response.grading_status != GRADE_CORRECT]
            assert not wrong, (exercise["id"], wrong)


@pytest.mark.parametrize("topic", TOPICS)
def test_lesson_links_to_its_topic(topic):
    assert lesson_topic_key({"id": f"{topic}-leccion"}) == topic
