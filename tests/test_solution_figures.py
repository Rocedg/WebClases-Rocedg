"""Drawings that belong to a solution (solution_assets)."""
import xml.etree.ElementTree as ET
from pathlib import Path

from app import app, load_exercise_catalogue
from models import ExerciseAttempt

ROOT = Path(__file__).resolve().parents[1]
EXERCISE_ID = "t10_pau_p_001"


def with_drawings():
    return [e for e in load_exercise_catalogue()["exercises"] if e.get("solution_assets")]


def test_solution_drawings_are_valid_svg():
    assert with_drawings()
    for exercise in with_drawings():
        for asset in exercise["solution_assets"]:
            assert asset["alt"], exercise["id"]
            root = ET.fromstring((ROOT / asset["path"]).read_text(encoding="utf-8"))
            assert root.attrib["viewBox"] == "0 0 640 360", exercise["id"]


def test_solution_drawings_appear_only_after_submitting():
    exercise = next(e for e in with_drawings() if e["id"] == EXERCISE_ID)
    names = [Path(asset["path"]).name for asset in exercise["solution_assets"]]
    client = app.test_client()
    client.post("/login", data={"username": "Guest", "password": "studentpass"})
    preview = client.get(f"/exercise/{EXERCISE_ID}").get_data(as_text=True)
    active = client.post(f"/exercise/{EXERCISE_ID}/start", follow_redirects=True).get_data(as_text=True)
    assert not any(name in preview + active for name in names)
    with app.app_context():
        attempt_id = ExerciseAttempt.query.one().id
    submitted = client.post(
        f"/exercise/{EXERCISE_ID}/attempt/{attempt_id}/submit", data={}, follow_redirects=True
    ).get_data(as_text=True)
    assert all(name in submitted for name in names)
