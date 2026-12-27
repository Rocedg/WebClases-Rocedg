"""The staging seed never touches real data and its invented answers are graded as expected."""

import os
import sqlite3
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from app import load_exercise_catalogue
from demo_answers import correct_answer, wrong_answer
from models import ExerciseResponse
from services.exercise_attempt_service import _grade_response, normalize_response, response_fields


def run_seed(database, *arguments, **settings):
    environment = {
        **os.environ,
        "APP_ENV": "staging",
        "STAGING_PASSWORD": "demo-password",
        "DATABASE_URL": f"sqlite:///{database.as_posix()}",
        "PYTHONIOENCODING": "utf-8",
        **settings,
    }
    return subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "seed_staging.py"), *arguments],
        env=environment, capture_output=True, text=True, encoding="utf-8",
    )


def rows(database, query):
    connection = sqlite3.connect(database)
    try:
        return connection.execute(query).fetchall()
    finally:
        connection.close()


def execute(database, statement):
    connection = sqlite3.connect(database)
    connection.execute(statement)
    connection.commit()
    connection.close()


def add_user(database, username):
    execute(
        database,
        "INSERT INTO users (username, password_hash, role, is_active, created_at) "
        f"VALUES ('{username}', 'x', 'student', 1, '2026-01-01 00:00:00')",
    )


@pytest.mark.parametrize(
    "settings",
    [{"APP_ENV": ""}, {"APP_ENV": "production"}, {"STAGING_PASSWORD": "corta"}, {"DATABASE_URL": ""}],
)
def test_seed_refuses_without_staging_settings(tmp_path, settings):
    database = tmp_path / "staging.sqlite"
    result = run_seed(database, **settings)
    assert result.returncode == 1
    assert not database.exists()


def test_seed_fills_repeats_and_respects_other_accounts(tmp_path):
    database = tmp_path / "staging.sqlite"
    assert run_seed(database).returncode == 0
    attempts = rows(database, "SELECT exercise_id, status, score FROM exercise_attempts ORDER BY id")
    assert len(attempts) > 40
    assert rows(database, "SELECT count(*) FROM users WHERE username NOT LIKE 'demo-%'") == [(0,)]
    # Nothing dated in the future, and the history covers several weeks.
    assert rows(database, "SELECT count(*) FROM exercise_attempts WHERE updated_at > datetime('now')") == [(0,)]
    assert rows(database, "SELECT count(DISTINCT date(updated_at)) > 15 FROM exercise_attempts") == [(1,)]

    # An account added by hand while testing does not block the next start.
    add_user(database, "prueba-a-mano")
    before = rows(database, "SELECT id FROM exercise_attempts")
    assert run_seed(database, "--if-empty").returncode == 0
    assert rows(database, "SELECT id FROM exercise_attempts") == before

    # Rebuilding gives the same data and keeps that account.
    assert run_seed(database).returncode == 0
    assert rows(database, "SELECT exercise_id, status, score FROM exercise_attempts ORDER BY id") == attempts
    assert rows(database, "SELECT count(*) FROM users WHERE username = 'prueba-a-mano'") == [(1,)]


@pytest.mark.parametrize("arguments", [[], ["--if-empty"]])
def test_seed_refuses_a_database_with_real_users(tmp_path, arguments):
    database = tmp_path / "production.sqlite"
    assert run_seed(database).returncode == 0
    execute(database, "DELETE FROM users")
    add_user(database, "alumno-real")
    before = rows(database, "SELECT count(*) FROM exercise_attempts")

    result = run_seed(database, *arguments)

    assert result.returncode == 1
    assert "No se ha escrito nada" in result.stderr
    assert rows(database, "SELECT username FROM users") == [("alumno-real",)]
    assert rows(database, "SELECT count(*) FROM exercise_attempts") == before


def test_every_expected_answer_is_accepted_and_wrong_ones_are_not():
    problems = []
    for exercise in load_exercise_catalogue()["exercises"]:
        for field in response_fields(exercise):
            for expected, answer in (("correct", correct_answer(field)), ("incorrect", wrong_answer(field))):
                if answer is None:
                    continue
                response = ExerciseResponse(
                    response_type=field["type"], raw_value=answer,
                    normalized_value=normalize_response(answer, field["type"]),
                )
                _grade_response(response, field)
                if response.grading_status != expected:
                    problems.append(f"{exercise['id']}/{field['id']}: {answer!r} -> {response.grading_status}")
    assert not problems, "\n".join(problems)
