"""Whole exams, their printed versions, and the timers that start switched off."""

import pytest

from app import app as flask_app, load_exercise_catalogue
from database import db
from models import ExerciseAttempt
from services.exam_catalogue import build_exams, exam_slug, loose_years, question_and_answer


@pytest.fixture
def client():
    client = flask_app.test_client()
    client.post("/login", data={"username": "Guest", "password": "studentpass"})
    return client


def test_complete_exams_have_every_question():
    exams = build_exams(load_exercise_catalogue()["exercises"])
    assert len(exams) == 18
    assert exams[0]["slug"] == "2026-junio-1"
    for exam in exams:
        numbers = [int(question["number"]) for question in exam["questions"]]
        expected = 4 if exam["year"] >= 2025 else 7 if exam["year"] >= 2023 else 8
        assert numbers == list(range(1, expected + 1)), exam["slug"]
        for question in exam["questions"]:
            if question["choose"]:
                assert [e["origin"]["exam"]["option"] for e in question["exercises"]] == ["A", "B"]


def test_loose_years_do_not_repeat_the_complete_exams():
    exercises = load_exercise_catalogue()["exercises"]
    assert max(year for year, _ in loose_years(exercises)) == 2020


def test_printed_solutions_put_each_question_before_its_answer():
    for exercise in load_exercise_catalogue()["exercises"]:
        if exam_slug(exercise):
            pairs = question_and_answer(exercise)
            assert pairs and all(question and answer for _, question, answer in pairs["parts"]), exercise["id"]


def test_exam_pages(client):
    exams = client.get("/course/2bach?section=exams", follow_redirects=True).get_data(as_text=True)
    assert 'href="/exams/2026-junio-1"' in exams
    exam = client.get("/exams/2026-junio-1").get_data(as_text=True)
    assert "En el 1 y el 4 eliges opción A o B" in exam
    assert 'href="/exercise/t7_pau_p_001"' in exam

    statement = client.get("/exams/2026-junio-1/print/exam").get_data(as_text=True)
    solutions = client.get("/exams/2026-junio-1/print/solutions").get_data(as_text=True)
    assert 'class="answer"' not in statement
    assert solutions.count('class="answer"') >= 12
    assert client.get("/exams/2026-junio-9").status_code == 404
    assert client.get("/exams/2026-junio-1/print/otra-cosa").status_code == 404


def test_first_year_has_no_complete_exams(client):
    page = client.get("/course/1bach?section=exams", follow_redirects=True).get_data(as_text=True)
    assert "/exams/2026-junio-1" not in page
    assert "/homework?year=" in page


def test_timer_is_off_until_the_student_turns_it_on(client):
    client.post("/exercise/t1_r_001/start")
    client.post("/settings", data={"exercise_timer": "1"})
    client.post("/exercise/t1_r_002/start")
    with flask_app.app_context():
        enabled = {a.exercise_id: a.timer_enabled for a in db.session.query(ExerciseAttempt)}
    assert enabled == {"t1_r_001": False, "t1_r_002": True}

    client.post("/settings", data={})
    page = client.get("/exercise/t1_r_002", follow_redirects=True).get_data(as_text=True)
    assert 'data-enabled="0"' in page
