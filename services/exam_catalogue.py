"""Whole exams: the PAU ones, put together from the topic banks, and our mock exams.

Nothing is stored for the PAU: every exam is the list of exercises that share year, sitting
and series in `origin.exam`. Only the exams from 2021 on are complete in the
banks; older years have loose exercises.

Each mock exam is a file of `content/exams/<course>/` with its own exercises, which
are not in the question bank: the student should see them for the first time there.
"""

import json
import re
from pathlib import Path

from services.pau_exam import SITTING_NAMES

FIRST_COMPLETE_YEAR = 2021
EXAM_MINUTES = 90


def exam_data(exercise):
    return (exercise.get("origin") or {}).get("exam")


def exam_slug(exercise):
    """Address of the complete exam of an exercise, or None if the web does not have it whole."""
    exam = exam_data(exercise)
    if not exam or exam["year"] < FIRST_COMPLETE_YEAR:
        return None
    return f"{exam['year']}-{SITTING_NAMES[exam['sitting']]}-{exam['series']}"


def _position(exercise):
    exam = exam_data(exercise)
    number = [int(part) for part in re.findall(r"\d+", exam["exercise"])]
    return number, exam["option"] or "", exam["part"] or ""


def build_exams(exercises):
    """Complete exams, newest first. Each one has its questions, and each question its options."""
    exams = {}
    for exercise in exercises:
        slug = exam_slug(exercise)
        if not slug:
            continue
        data = exam_data(exercise)
        exam = exams.setdefault(slug, {
            "slug": slug,
            "year": data["year"],
            "sitting": data["sitting"],
            "special": data["special"],
            "series": data["series"],
            "mock": False,
            "minutes": EXAM_MINUTES,
            "title": f"{SITTING_NAMES[data['sitting']].capitalize()} {data['year']}, serie {data['series']}",
            "kind": _sitting_kind(data),
            "exercises": [],
        })
        exam["exercises"].append(exercise)

    for exam in exams.values():
        exam["name"] = f"PAU {exam['title'].lower()}"
        exam["exercises"].sort(key=_position)
        questions = {}
        for exercise in exam["exercises"]:
            code = exam_data(exercise)["exercise"]
            question = questions.setdefault(code, {"code": code, "number": code[1:], "exercises": []})
            question["exercises"].append(exercise)
        exam["questions"] = list(questions.values())
        for question in exam["questions"]:
            question["choose"] = any(exam_data(e)["option"] for e in question["exercises"])
        # Until 2024 the student answered four problems out of seven or eight.
        exam["choose_four"] = exam["questions"][0]["code"].startswith("P")
        exam["to_answer"] = 4 if exam["choose_four"] else len(exam["questions"])

    return sorted(
        exams.values(),
        key=lambda exam: (-exam["year"], exam["sitting"] != "juny", exam["special"], exam["series"]),
    )


def load_mock_exams(folder):
    """Mock exams of every course, in order, with the same shape as the ones of build_exams()."""
    exams = [json.loads(path.read_text(encoding="utf-8")) for path in Path(folder).glob("*/*.json")]
    for exam in exams:
        exercises = [e for e in exam["exercises"] if e.get("status") != "retired"]
        exam.update(
            mock=True,
            name=f"Simulacro: {exam['title']}",
            kind=exam["description"],
            exercises=exercises,
            questions=[
                {"number": e["number"], "points": e["points"], "choose": False, "exercises": [e]}
                for e in exercises
            ],
            choose_four=False,
            to_answer=len(exercises),
        )
    return sorted(exams, key=lambda exam: (exam["course"], exam["order"]))


def mock_exam_score(exam, attempt_summaries):
    """Points of the last submitted attempts, or None if nothing is submitted yet.

    Each exercise gives its points in proportion to the correct answers, so it is only
    a guide: the site cannot mark the working.
    """
    score = None
    for exercise in exam["exercises"]:
        attempt = attempt_summaries.get(str(exercise["id"]), {}).get("latest_submitted_attempt")
        if attempt:
            correct = sum(response.grading_status == "correct" for response in attempt.responses)
            score = (score or 0) + exercise["points"] * correct / len(exercise["response_fields"])
    return score


def _sitting_kind(data):
    if data["special"]:
        return "Tribunal especial"
    return "Convocatoria ordinaria" if data["sitting"] == "juny" else "Convocatoria extraordinaria"


def exam_rule(exam):
    """What the student has to answer, as the front page of the exam says."""
    if exam["mock"]:
        return f"{len(exam['questions'])} ejercicios, 10 puntos en total."
    if exam["choose_four"]:
        return f"Elige cuatro de los {len(exam['questions'])} problemas. Cada uno vale 2,5 puntos."
    choices = [question["number"] for question in exam["questions"] if question["choose"]]
    return (
        f"Cuatro ejercicios de 2,5 puntos. En el {' y el '.join(choices)} eliges opción A o B."
    )


def exam_progress(exam, attempt_summaries):
    """How many questions are done; one option is enough where the student chooses."""
    done = sum(
        any(attempt_summaries.get(str(e["id"]), {}).get("submitted_count") for e in question["exercises"])
        for question in exam["questions"]
    )
    return min(done, exam["to_answer"])


def loose_years(exercises):
    """[(year, how many exercises)] of the years without complete exams, newest first."""
    counts = {}
    for exercise in exercises:
        exam = exam_data(exercise)
        if exam and not exam_slug(exercise):
            counts[exam["year"]] = counts.get(exam["year"], 0) + 1
    return sorted(counts.items(), reverse=True)


def split_parts(source):
    """Split a statement or a solution into (text before the parts, {'a': text, ...})."""
    pieces = re.split(r"(?m)^\(([a-z])\)\s*", str(source or ""))
    return pieces[0].strip(), {
        letter: text.strip() for letter, text in zip(pieces[1::2], pieces[2::2])
    }


def question_and_answer(exercise):
    """Parts of the exercise with the question right before its answer, for the printed solutions.

    None when the parts of the statement and of the solution do not match; the
    page then prints the whole statement followed by the whole solution.
    """
    intro, questions = split_parts(exercise.get("statement_source"))
    first_answer, answers = split_parts(exercise.get("solution_source"))
    if not questions or list(questions) != list(answers):
        return None
    return {
        "intro": intro,
        "solution_intro": first_answer,
        "parts": [(letter, questions[letter], answers[letter]) for letter in questions],
    }
