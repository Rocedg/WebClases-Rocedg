"""Filters of the question bank. They all live in the address of the page, without JavaScript."""

from services.exercise_taxonomy import (
    exercise_type_key,
    exercise_type_title,
    is_pau,
    topic_course,
)

FILTER_NAMES = ("topic", "type", "origin", "difficulty", "status", "year", "q")
DIFFICULTY_LEVELS = {"facil": {1}, "media": {2, 3}, "dificil": {4, 5}}
STATE_LABELS = {
    "new": "Sin hacer",
    "started": "En curso",
    "repeat": "Para repetir",
    "completed": "Hecho",
}


def exercise_state(summary):
    """new, started, repeat (less than half right the last time) or completed."""
    if not summary:
        return "new"
    if summary.get("started_attempt"):
        return "started"
    last = summary.get("latest_submitted_attempt")
    if not last:
        return "new"
    if last.max_score and last.score is not None and last.score < last.max_score / 2:
        return "repeat"
    return "completed"


def read_filters(args):
    filters = {name: args.get(name, "").strip() for name in FILTER_NAMES}
    # An exercise type ("2bach:t7:o") already says its topic.
    if filters["type"].count(":") == 2 and not filters["topic"]:
        filters["topic"] = filters["type"].split(":")[1]
    return filters


def filter_exercises(exercises, attempt_summaries, filters, course=None):
    levels = DIFFICULTY_LEVELS.get(filters["difficulty"])
    search = filters["q"].casefold()
    found = []
    for exercise in exercises:
        if filters["topic"]:
            if exercise.get("topic") != filters["topic"]:
                continue
        elif course and topic_course(exercise.get("topic")) != course:
            continue
        if filters["type"] and exercise_type_key(exercise) != filters["type"]:
            continue
        if filters["origin"] and is_pau(exercise) != (filters["origin"] == "pau"):
            continue
        if filters["difficulty"]:
            difficulty = exercise.get("difficulty")
            if difficulty not in levels if levels else str(difficulty) != filters["difficulty"]:
                continue
        if filters["year"] and str(((exercise.get("origin") or {}).get("exam") or {}).get("year")) != filters["year"]:
            continue
        if filters["status"] and exercise_state(attempt_summaries.get(str(exercise.get("id")))) != filters["status"]:
            continue
        if search:
            text = " ".join(
                str(exercise.get(name) or "") for name in ("title", "concept", "subtype")
            ) + " " + exercise_type_title(exercise)
            if search not in text.casefold():
                continue
        found.append(exercise)
    return found


def filter_groups(topic_exercises, filters, course):
    """Groups of buttons of a topic page: [(title, filter name, [(value, text)])]."""
    pau = filters["origin"] == "pau" or ":pau_" in filters["type"]
    sections = {}
    for exercise in topic_exercises:
        if is_pau(exercise) == pau:
            sections.setdefault(exercise_type_key(exercise), exercise_type_title(exercise))
    groups = []
    if any(is_pau(exercise) for exercise in topic_exercises):
        groups.append(("Origen", "origin", [("", "Todos"), ("own", "Propios"), ("pau", "De la PAU")]))
    if len(sections) > 1:
        groups.append(("Apartado", "type", [("", "Todo el tema"), *sections.items()]))
    groups.append(("Dificultad", "difficulty", [
        ("", "Todas"), ("facil", "Fácil"), ("media", "Nivel PAU" if course == "2bach" else "Media"), ("dificil", "Difícil"),
    ]))
    groups.append(("Estado", "status", [("", "Todos"), *STATE_LABELS.items()]))
    return groups
