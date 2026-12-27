"""What the tests visit, read from the same JSON as the website.

The lists are built from the content, so new lessons, topics and exercises are
tested without touching these files.
"""

import json
import os
import sys
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from demo_answers import correct_answer  # noqa: E402  (needs the path above)
from services.exercise_attempt_service import response_fields  # noqa: E402


@lru_cache
def lessons():
    return json.loads((ROOT / "content" / "lessons" / "lessons.json").read_text(encoding="utf-8"))["lessons"]


@lru_cache
def exercises():
    """The exercises that students see, asked to the website itself."""
    # Importing app.py opens the database: keep it in memory.
    before = {name: os.environ.get(name) for name in ("DATABASE_URL", "SECRET_KEY")}
    os.environ.update(DATABASE_URL="sqlite:///:memory:", SECRET_KEY="only-to-read-content")
    try:
        from app import load_exercise_catalogue

        return load_exercise_catalogue()["exercises"]
    finally:
        for name, value in before.items():
            if value is None:
                os.environ.pop(name)
            else:
                os.environ[name] = value


def topics():
    return list(dict.fromkeys(exercise["topic"] for exercise in exercises()))


def practice_sample():
    """For each topic, the fewest exercises that cover all its kinds of answer."""
    sample = []
    for topic in topics():
        seen = set()
        for exercise in exercises():
            fields = response_fields(exercise)
            kinds = {field["type"] for field in fields if correct_answer(field) is not None}
            if exercise["topic"] == topic and kinds - seen:
                seen |= kinds
                sample.append(exercise)
    return sample


def find_field(matches):
    """First exercise and field for which `matches(exercise, field)` is true."""
    for exercise in exercises():
        for field in response_fields(exercise):
            if matches(exercise, field):
                return exercise, field
    return None, None
