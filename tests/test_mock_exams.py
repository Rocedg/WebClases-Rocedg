"""Mock exams: structure, answers worked out again from the data, and the pages."""

from math import atan2, cos, degrees, hypot, pi, radians, sin, sqrt

import pytest

from app import all_mock_exams, app as flask_app, load_exercise_catalogue
from services.exam_catalogue import question_and_answer

G = 9.81


def slide(function, stop, dt=1e-4):
    """Time at which `stop(t)` first becomes true; a check that uses no solved formula."""
    t = 0.0
    while not stop(t):
        t += dt
    return function(t)


def answers():
    """{exercise: {field: answer}}, by a different route from the written solution when there is one."""
    # Kinematics
    hose = lambda t: (20 * cos(radians(60)) * t, 1.5 + 20 * sin(radians(60)) * t - G * t * t / 2)
    hose_t = slide(lambda t: t, lambda t: hose(t)[0] >= 20)
    hose_v = (20 * cos(radians(60)), 20 * sin(radians(60)) - G * hose_t)
    side = 25.2 / sqrt(2)
    track = lambda t: t ** 3 - 6 * t ** 2 + 9 * t
    # Dynamics
    a = (4 * G - 6 * G * sin(radians(30))) / 10
    rotor = sqrt(G * 3 / 0.40)
    slope, normal = 40 * G * sin(radians(25)), 40 * G * cos(radians(25))
    # Energy and momentum
    work = sum((12 * x - 3 * x * x) / 1000 for x in ((i + 0.5) / 1000 for i in range(4000)))
    left = 2 * G * 1.5 - 0.25 * 2 * G * 2
    swing = sqrt(2 * G * 5)
    # Final
    low = sqrt(2 * G * 0.8)
    fall = slide(lambda t: t, lambda t: 1 - G * t * t / 2 <= 0)
    return {
        "sim1_cinematica_1": {"a1": 3 / 2, "a3": -3 / 3, "dx": (10 + 5) / 2 * 3, "que": "b"},
        "sim1_cinematica_2": {
            "def": "b", "vt": "9+3*t^2-12*t", "at": "-12+6*t", "t1": 1, "t2": 3, "dx": 27 - 54 + 27,
            "dist": sum(abs(track((i + 1) / 1000) - track(i / 1000)) for i in range(3000)),
        },
        "sim1_cinematica_3": {
            "t": slide(lambda t: t, lambda t: -12 + 9 * t >= 1.5 * t * t),
            "v": 3 * slide(lambda t: t, lambda t: -12 + 9 * t >= 1.5 * t * t),
            "dmin": min(15 - 9 * t / 100 + 1.5 * (t / 100) ** 2 for t in range(1000)),
            "d": 9 * 3 - 1.5 * 3 ** 2,
        },
        "sim1_cinematica_4": {
            "t": hose_t, "y": hose(hose_t)[1], "entra": "a", "v": hypot(*hose_v),
            "ang": -degrees(atan2(hose_v[1], hose_v[0])), "sentido": "b",
            "h": max(hose(t / 1000)[1] for t in range(4000)),
        },
        "sim1_cinematica_5": {
            "n": 14 / 2 * 4 / (2 * pi), "v": 25.2, "an": 25.2 ** 2 / 1.8,
            "x": side * slide(lambda t: t, lambda t: 1.6 + side * t - G * t * t / 2 <= 0),
        },
        "sim1_dinamica_1": {
            "ley": "c", "a": ((6 + 2) / 2, (-2 + 8) / 2), "mod": hypot(6 + 2, -2 + 8) / 2, "F3": (-6 - 2, 2 - 8),
        },
        "sim1_dinamica_2": {"k": 10 / 0.08, "m": 10 * 5 / 8 / G, "luna": "a"},
        "sim1_dinamica_3": {
            "sentido": "a", "a": a, "T": 6 * (a + G / 2), "v": sqrt(2 * a * 1.2),
            "d": 2 * a * 1.2 / (2 * G * sin(radians(30))),
        },
        "sim1_dinamica_4": {
            "quieta": "a" if slope < 0.5 * normal else "b", "f": slope, "F": slope + 0.5 * normal,
            "a": (350 - slope - 0.35 * normal) / 40,
        },
        "sim1_dinamica_5": {"fuerza": "b", "v": rotor, "rpm": 60 * rotor / (2 * pi * 3), "masa": "c"},
        "sim1_energia_1": {"def": "a", "Wx": "x^2*(6-x)", "W": work, "v": sqrt(2 * work / 4)},
        "sim1_energia_2": {"I": 600 * 0.010 / 2, "v": 3 / 0.060 - 20, "F": 3 / 0.020},
        "sim1_energia_3": {
            "v1": sqrt(2 * G * 1.5), "W": 0.25 * 2 * G * 2, "v2": sqrt(left), "x": sqrt(2 * left / 400),
            "h": (left - 0.25 * 2 * G * 2) / (2 * G),
        },
        "sim1_energia_4": {
            "vB": 2.5 - 0.4, "Q": 19 / 2 * (2.5 ** 2 - 0.4 ** 2 - 2.1 ** 2), "e": (2.1 - 0.4) / 2.5, "tipo": "b",
            "d": 2.1 ** 2 / (2 * 0.020 * G),
        },
        "sim1_energia_5": {
            "v": swing, "T": 70 * G + 70 * swing ** 2 / 8, "h": (70 / 120) ** 2 * 5, "llegan": "a", "porque": "b",
        },
        "sim1_final_1": {"vec": "b", "julio": "kg*m^2/s^2", "K": "c", "razon": (1 / 1) / (1 / 3)},
        "sim1_final_2": {"F": 80 * G, "a": 2000 / 80 - G, "mueve": "a"},
        "sim1_final_3": {
            "vmax": sqrt(0.70 * G * 60), "v": sqrt(25 ** 2 - 2 * 5 * 40), "t": 2 * 40 / (25 + 15),
            "f": 1300 * 15 ** 2 / 60, "derrapa": "b",
        },
        "sim1_final_4": {
            "h": 5 * 600 * 0.06, "W": (75 * G * 0.06 + 12) * 3000, "P": (75 * G * 0.06 + 12) * 5,
            "v": sqrt(5 ** 2 + 2 * (G * 0.06 - 12 / 75) * 100),
        },
        "sim1_final_5": {"v": low, "u": 0.6 * low, "x": 0.6 * low * fall, "xB": 1.2 * low * fall},
    }


ANSWERS = answers()
EXERCISES = {e["id"]: e for exam in all_mock_exams() for e in exam["exercises"]}


@pytest.fixture
def client():
    client = flask_app.test_client()
    client.post("/login", data={"username": "Guest", "password": "studentpass"})
    return client


def three_figures(value):
    return f"{float(f'{value:.3g}')}".replace(".", ",")


def written(answer):
    if isinstance(answer, tuple):
        return "(" + "; ".join(three_figures(part) for part in answer) + ")"
    return answer if isinstance(answer, str) else three_figures(answer)


def test_every_mock_exam_has_the_agreed_format():
    exams = all_mock_exams()
    assert [exam["slug"] for exam in exams] == [
        "simulacro-cinematica", "simulacro-dinamica", "simulacro-energia", "simulacro-final",
    ]
    for exam in exams:
        assert [e["points"] for e in exam["exercises"]] == [1.5, 1.5, 2.5, 2.5, 2]
        assert [e["difficulty"] for e in exam["exercises"]] == [2, 2, 3, 3, 4]
        assert {e["topic"] for e in exam["exercises"]} <= set(exam["topics"])
        assert sum(e["estimated_minutes"] for e in exam["exercises"]) <= exam["minutes"]


def test_mock_exercises_stay_out_of_the_question_bank():
    assert not set(EXERCISES) & {e["id"] for e in load_exercise_catalogue()["exercises"]}


@pytest.mark.parametrize("exercise_id", EXERCISES)
def test_answers_and_text(exercise_id):
    exercise = EXERCISES[exercise_id]
    fields = {field["id"]: field for field in exercise["response_fields"]}
    assert set(fields) == set(ANSWERS[exercise_id])
    for name, answer in ANSWERS[exercise_id].items():
        field = fields[name]
        if field["type"] == "single_choice":
            assert field["correct_option_id"] == answer, name
        elif field["type"] == "vector":
            assert field["expected_components"] == list(answer), name
        elif field["type"] in {"function", "unit_expression"}:
            continue  # test_right_answers_score_ten submits these and the site compares them
        else:
            assert abs(answer - field["expected_value"]) <= abs(answer) * 1e-3, name
            assert abs(float(f"{answer:.3g}") - field["expected_value"]) <= field["tolerance"], name
    parts = [letter for letter, _, _ in question_and_answer(exercise)["parts"]]
    assert parts == sorted({field["part"] for field in fields.values()})
    text = exercise["statement_source"] + exercise["solution_source"]
    assert not any(mark in text for mark in "<$«»")


def test_exam_pages(client):
    exams = client.get("/course/1bach?section=exams", follow_redirects=True).get_data(as_text=True)
    assert 'href="/exams/simulacro-cinematica"' in exams
    exam = client.get("/exams/simulacro-cinematica").get_data(as_text=True)
    assert "Simulacro: Cinemática" in exam and "Cataluña" not in exam and "Nota orientativa" not in exam
    assert 'class="answer"' not in client.get("/exams/simulacro-final/print/exam").get_data(as_text=True)
    assert 'class="answer"' in client.get("/exams/simulacro-final/print/solutions").get_data(as_text=True)


@pytest.mark.parametrize("name", ["cinematica", "dinamica", "energia", "final"])
def test_right_answers_score_ten(client, name):
    slug = f"/exams/simulacro-{name}"
    ids = [e for e in EXERCISES if e.startswith(f"sim1_{name}_")]
    for position, exercise_id in enumerate(ids):
        attempt = client.post(f"/exercise/{exercise_id}/start").headers["Location"]
        values = {
            f"response_{name}": written(answer)
            for name, answer in ANSWERS[exercise_id].items()
        }
        done = client.post(f"{attempt}/submit", data=values, follow_redirects=True).get_data(as_text=True)
        assert "Incorrecto" not in done and "Pendiente de revisión" not in done, exercise_id
        assert f'href="{slug}"' in done
        following = ids[position + 1] if position + 1 < len(ids) else None
        assert ("Siguiente ejercicio" in done) == bool(following)
        if following:
            assert f'action="/exercise/{following}/start"' in done
        if position == 0:
            page = client.get(slug).get_data(as_text=True)
            assert "Nota orientativa: 1,5 de 10" in page
    assert "Nota orientativa: 10 de 10" in client.get(slug).get_data(as_text=True)
    assert "10 de 10" in client.get("/exams").get_data(as_text=True)
    assert EXERCISES[ids[2]]["title"] in client.get("/practice/history").get_data(as_text=True)
    assert f'href="/exercise/{ids[-1]}"' in client.get("/").get_data(as_text=True)
    assert client.get("/progress").status_code == 200


def test_second_year_has_no_mock_exams_yet(client):
    page = client.get("/course/2bach?section=exams", follow_redirects=True).get_data(as_text=True)
    assert "/exams/simulacro-" not in page
