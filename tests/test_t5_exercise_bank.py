from __future__ import annotations

import hashlib
import importlib.util
import json
import re
import sys
from pathlib import Path

from app import app as flask_app, load_exercise_catalogue
from services.exercise_attempt_service import GRADE_CORRECT, start_or_resume_attempt, submit_attempt
from services.exercise_bank_loader import load_topic_bank


ROOT = Path(__file__).resolve().parents[1]
BANK_PATH = ROOT / "content" / "exercises" / "1bach" / "t5"
BLOCK_ORDER = ["w", "k", "g", "e", "b"]


def own_exercises():
    """The 60 exercises of the teacher, without the PAU ones (tested in test_pau_exercises.py)."""
    exercises = load_topic_bank(BANK_PATH)["exercises"]
    return [exercise for exercise in exercises if "_pau_" not in exercise["id"]]


def load_script(relative_path: str, module_name: str):
    spec = importlib.util.spec_from_file_location(module_name, ROOT / relative_path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module


def test_t5_math_validator_passes():
    module = load_script("scripts/validate_t5_math.py", "validate_t5_math")
    assert module.validate_math() == []


def test_t5_numbers_run_from_1_to_60_in_catalogue_order():
    t5 = [
        exercise for exercise in load_exercise_catalogue()["exercises"]
        if exercise["topic"] == "t5" and "_pau_" not in exercise["id"]
    ]
    assert [exercise["number"] for exercise in t5] == list(range(1, 61))


def test_t5_blocks_go_from_easy_to_hard_and_use_the_five_levels():
    levels = set()
    for block in BLOCK_ORDER:
        exercises = json.loads((BANK_PATH / f"{block}.json").read_text(encoding="utf-8"))["exercises"]
        difficulties = [exercise["difficulty"] for exercise in exercises]
        assert difficulties == sorted(difficulties), block
        assert difficulties[0] <= 2, block
        levels.update(difficulties)
    assert levels == {1, 2, 3, 4, 5}


def test_t5_statements_have_parts_matching_fields_and_no_legacy_wording():
    for exercise in own_exercises():
        statement = exercise["statement_source"]
        assert "Calcula: " not in statement, exercise["id"]
        text = json.dumps(exercise, ensure_ascii=False).lower()
        assert not re.search(r"\bley(es)?\b", text), exercise["id"]
        parts = {line[1] for line in statement.splitlines() if line[:1] == "(" and line[2:3] == ")"}
        assert parts == {field["part"] for field in exercise["response_fields"]}, exercise["id"]
        assert exercise["parts_count"] == len(parts), exercise["id"]
        for field in exercise["response_fields"]:
            assert field["type"] != "short_text", exercise["id"]


def test_t5_every_exercise_has_its_own_drawing():
    drawings = {}
    for exercise in own_exercises():
        (asset,) = exercise["assets"]
        svg = (ROOT / asset["path"]).read_text(encoding="utf-8")
        body = svg.split("</desc>", 1)[1]
        digest = hashlib.sha256(body.encode()).hexdigest()
        assert digest not in drawings, (exercise["id"], drawings.get(digest))
        drawings[digest] = exercise["id"]
    assert len(drawings) == 60


def test_t5_expected_answers_grade_as_correct():
    with flask_app.app_context():
        for exercise in load_topic_bank(BANK_PATH)["exercises"]:
            values = {}
            for field in exercise["response_fields"]:
                if field["type"] == "numeric":
                    values[field["id"]] = str(field["expected_value"]).replace(".", ",")
                elif field["type"] == "single_choice":
                    values[field["id"]] = field["correct_option_id"]
                else:
                    values[field["id"]] = field["canonical_expression"]
            attempt, _ = start_or_resume_attempt("Guest", exercise)
            submit_attempt("Guest", attempt.id, exercise, values)
            wrong = [r.field_id for r in attempt.responses if r.grading_status != GRADE_CORRECT]
            assert not wrong, (exercise["id"], wrong)
