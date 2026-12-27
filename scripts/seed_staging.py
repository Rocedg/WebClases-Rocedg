"""Fill the STAGING database with invented students, accounts and answers.

It never runs against production:

- It only starts with APP_ENV=staging, which the production service does not have.
- It stops, without writing anything, if the database holds real users.

It reads:

- DATABASE_URL: the staging database.
- STAGING_PASSWORD: password of every demo account (at least 8 characters).

Usage:

    python scripts/seed_staging.py             # rebuild the demo data from scratch
    python scripts/seed_staging.py --if-empty  # only fill it the first time

The second form goes in Render's start command, before gunicorn. If this script
stops, gunicorn does not start, so staging can never serve production data.
"""

import argparse
import os
import random
import sys
from datetime import timedelta
from pathlib import Path

from sqlalchemy import create_engine, inspect, text

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from database import get_database_uri  # noqa: E402  (needs the path above)
from demo_answers import correct_answer, wrong_answer  # noqa: E402

DEMO_PREFIX = "demo-"
TEACHER = "demo-profesor"
# Left without data: the browser tests log in with it.
TEST_STUDENT = "demo-pruebas"

USER_TABLES = (
    "users",
    "user_activity_events",
    "user_topic_progress",
    "user_resource_access",
    "user_quiz_attempts",
    "user_study_state",
    "exercise_attempts",
)

# Invented students. `success` is the share of right answers, `first_day` and
# `last_day` are days ago, and `topics` limits what they practised.
STUDENTS = [
    {"username": "demo-ana", "attempts": 26, "success": 0.9, "first_day": 60, "last_day": 0, "topics": None},
    {"username": "demo-bruno", "attempts": 14, "success": 0.4, "first_day": 30, "last_day": 2, "topics": ["t0", "t1", "t2"]},
    {"username": "demo-carla", "attempts": 18, "success": 0.7, "first_day": 45, "last_day": 1, "topics": [f"t{n}" for n in range(7, 17)]},
    {"username": "demo-david", "attempts": 5, "success": 0.6, "first_day": 80, "last_day": 50, "topics": ["t0"], "active": False},
    {"username": "demo-elena", "attempts": 1, "success": 0.5, "first_day": 3, "last_day": 3, "topics": ["t0"]},
    {"username": "demo-nuevo", "attempts": 0},
    {"username": TEST_STUDENT, "attempts": 0},
]


class SeedRefused(Exception):
    """The database or the configuration is not the staging one."""


def check_settings(environ):
    if environ.get("APP_ENV") != "staging":
        raise SeedRefused("APP_ENV no es 'staging'. Este script solo se usa en el servicio de staging.")
    if not environ.get("DATABASE_URL"):
        raise SeedRefused("Falta DATABASE_URL con la base de datos de staging.")
    if len(environ.get("STAGING_PASSWORD", "")) < 8:
        raise SeedRefused("Falta STAGING_PASSWORD, o tiene menos de 8 caracteres.")


def already_seeded(database_uri):
    """Look at the database without writing. Refuse if it holds real users.

    `demo-profesor` is the last account the seed creates, and the website cannot
    create teachers. If it exists, this is the staging database, even if someone
    has added other accounts by hand while testing.
    """
    engine = create_engine(database_uri)
    try:
        with engine.connect() as connection:
            existing = set(inspect(connection).get_table_names())
            if "users" in existing and connection.execute(
                text("SELECT 1 FROM users WHERE username = :name AND role = 'teacher'"), {"name": TEACHER}
            ).first():
                return True
            for table in USER_TABLES:
                if table in existing and connection.execute(
                    text(f"SELECT 1 FROM {table} WHERE username NOT LIKE :demo LIMIT 1"), {"demo": DEMO_PREFIX + "%"}
                ).first():
                    raise SeedRefused(
                        f"La base de datos ya tiene usuarios que no son de prueba (tabla {table}). "
                        "Parece la de producción o una copia. No se ha escrito nada."
                    )
        return False
    finally:
        engine.dispose()


def delete_demo_data(db, models):
    """Delete the rows of the demo users and nothing else."""
    attempts = db.select(models.ExerciseAttempt.id).where(models.ExerciseAttempt.username.startswith(DEMO_PREFIX))
    db.session.execute(db.delete(models.ExerciseResponse).where(models.ExerciseResponse.attempt_id.in_(attempts)))
    for model in (
        models.ExerciseAttempt,
        models.UserActivityEvent,
        models.UserTopicProgress,
        models.UserResourceAccess,
        models.UserQuizAttempt,
        models.UserStudyState,
        models.User,
    ):
        db.session.execute(db.delete(model).where(model.username.startswith(DEMO_PREFIX)))
    db.session.commit()


def pick_exercises(exercises, topics, count, rng):
    """Spread the practice over the topics, keeping the order of the course."""
    if topics:
        # A topic that does not exist yet (2.º before its branch is merged) is ignored.
        exercises = [item for item in exercises if item.get("topic") in topics] or exercises
    chosen = rng.sample(range(len(exercises)), min(count, len(exercises)))
    return [exercises[index] for index in sorted(chosen)]


def invented_values(fields, success, rng):
    values = {}
    for field in fields:
        build = correct_answer if rng.random() < success else wrong_answer
        answer = build(field)
        values[field["id"]] = "Respuesta inventada para probar la web." if answer is None else answer
    return values


def fill_student(student, exercises, lessons, rng):
    import models
    from database import db
    from services import activity_service, exercise_attempt_service as attempts_service

    username = student["username"]
    # Naive UTC, as the database stores it.
    real_start = models.utc_now()

    def backdate(when):
        """Move the activity that was just recorded (with today's date) to `when`."""
        db.session.execute(
            db.update(models.UserActivityEvent)
            .where(models.UserActivityEvent.username == username, models.UserActivityEvent.created_at >= real_start)
            .values(created_at=when)
        )
        db.session.commit()

    chosen = pick_exercises(exercises, student["topics"], student["attempts"], rng)
    span = student["first_day"] - student["last_day"]
    when = lesson_when = real_start
    lesson = None
    for index, exercise in enumerate(chosen):
        progress = index / max(1, len(chosen) - 1)
        when = real_start - timedelta(
            days=student["first_day"] - span * progress, hours=2, minutes=rng.randint(0, 50)
        )
        own_lesson = next(
            (item for item in lessons if str(item["id"]).lower().startswith(f"{exercise['topic']}-")), None
        )
        if own_lesson and own_lesson is not lesson:
            lesson = own_lesson
            lesson_when = when - timedelta(minutes=40)
            activity_service.mark_lesson_opened(username, lesson)
            activity_service.record_activity_event(
                username, "lesson_viewed", "lesson", object_id=lesson["id"], object_title=lesson["title"],
                metadata={"source": "lesson_viewer"},
            )
            backdate(lesson_when)

        attempt, _ = attempts_service.start_or_resume_attempt(username, exercise)
        values = invented_values(attempts_service.response_fields(exercise), student["success"], rng)
        minutes = rng.randint(3, 20)
        # The last exercise stays half done, so "En progreso" can be seen too.
        if index == len(chosen) - 1 and len(chosen) > 1:
            attempts_service.save_draft(username, attempt.id, exercise, values)
        else:
            attempts_service.submit_attempt(username, attempt.id, exercise, values)
            attempt.submitted_at = when
        attempt.active_duration_seconds = minutes * 60 + rng.randint(0, 59)
        attempt.started_at = when - timedelta(minutes=minutes)
        attempt.updated_at = when
        db.session.commit()
        backdate(when)

    state = db.session.scalar(db.select(models.UserStudyState).where(models.UserStudyState.username == username))
    if state:
        state.last_exercise_at = state.updated_at = when
        if lesson:
            state.last_lesson_at = lesson_when
        db.session.commit()


def add_account(username, password, role="student", active=True):
    from werkzeug.security import generate_password_hash

    from database import db
    from models import User

    db.session.add(
        User(username=username, password_hash=generate_password_hash(password), role=role, is_active=active)
    )
    db.session.commit()


def seed(password):
    # app.py needs a SECRET_KEY to be imported; no session is signed here.
    os.environ.setdefault("SECRET_KEY", "seed-only")
    import app as web
    import models
    from database import db

    with web.app.app_context():
        delete_demo_data(db, models)
        exercises = web.load_exercise_catalogue()["exercises"]
        lessons = web.load_lessons()["lessons"]
        for student in STUDENTS:
            add_account(student["username"], password, active=student.get("active", True))
            if student["attempts"]:
                # One fixed seed per student: the same invented data every time.
                fill_student(student, exercises, lessons, random.Random(student["username"]))
        # Last on purpose: it marks the database as completely seeded.
        add_account(TEACHER, password, role="teacher")
        return db.session.scalar(db.select(db.func.count(models.ExerciseAttempt.id)))


def main():
    parser = argparse.ArgumentParser(description="Fill the staging database with invented data.")
    parser.add_argument("--if-empty", action="store_true", help="do nothing if the demo data already exists")
    options = parser.parse_args()
    try:
        check_settings(os.environ)
        if already_seeded(get_database_uri()) and options.if_empty:
            print("Staging ya tenía los datos de prueba: no se cambia nada.")
            return 0
    except SeedRefused as refusal:
        print(f"Datos de prueba NO creados. {refusal}", file=sys.stderr)
        return 1
    attempts = seed(os.environ["STAGING_PASSWORD"])
    print(f"Staging listo: {len(STUDENTS)} alumnos inventados, el profesor {TEACHER} y {attempts} intentos.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
