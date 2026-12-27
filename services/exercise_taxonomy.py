"""Small compatibility layer for human-readable exercise taxonomy."""

from collections import OrderedDict


TOPIC_TITLES = {
    "t0": "T0 · Herramientas para empezar Física",
    "t1": "T1 · Movimiento rectilíneo",
    "t2": "T2 · Movimiento en el plano",
    "t3": "T3 · Leyes de Newton",
    "t4": "T4 · Rozamiento y aplicaciones",
    "t5": "T5 · Energía y trabajo",
    "t6": "T6 · Momento lineal, impulso y choques",
    "t7": "T7 · Gravitación",
    "t8": "T8 · Movimiento armónico y ondas",
    "t9": "T9 · Sonido",
    "t10": "T10 · Campo eléctrico y magnético",
    "t11": "T11 · Inducción electromagnética",
    "t12": "T12 · Ondas electromagnéticas",
    "t13": "T13 · Relatividad",
    "t14": "T14 · Física cuántica",
    "t15": "T15 · Física nuclear",
    "t16": "T16 · Óptica",
}

# Colour of each block of topics; the colours are the .tone-* classes of tokens.css.
TOPIC_TONES = {
    "t0": "grey",
    "t1": "green", "t2": "green",
    "t3": "orange", "t4": "orange",
    "t5": "purple", "t6": "purple",
    "t7": "blue",
    "t8": "green", "t9": "green",
    "t10": "orange", "t11": "orange", "t12": "orange",
    "t13": "purple", "t14": "purple", "t15": "purple",
    "t16": "ochre",
}

LEGACY_TYPE_TITLES = {
    "units": "Unidades y análisis dimensional",
    "vectors": "Vectores y operaciones",
    "measurement": "Medida, error e incertidumbre",
    "calculus_graphs": "Cálculo y gráficas",
}


def topic_sort_key(topic):
    """Order topics by number (t2 before t10); unknown names go last."""
    name = str(topic)
    number = name[1:]
    return (0, int(number), name) if name[:1] == "t" and number.isdigit() else (1, 0, name)


def exercise_topic_key(exercise):
    return str(exercise.get("topic") or "sin-tema")


def exercise_topic_title(exercise):
    topic = exercise_topic_key(exercise)
    return TOPIC_TITLES.get(topic, topic)


def topic_tone(topic):
    return TOPIC_TONES.get(str(topic), "grey")


def exercise_type_title(exercise):
    """Return the pedagogical family name, never a one-letter family code."""
    explicit = exercise.get("exercise_type")
    if explicit and len(str(explicit).strip()) > 1:
        return str(explicit).strip()

    family = str(exercise.get("family") or "").strip()
    if family in LEGACY_TYPE_TITLES:
        return LEGACY_TYPE_TITLES[family]

    block = str(exercise.get("block") or "").strip()
    if block:
        return block

    return str(exercise.get("concept") or exercise_topic_title(exercise)).strip()


def exercise_type_key(exercise):
    """Stable URL/storage key; raw family values remain internal compatibility data."""
    course = str(exercise.get("course") or "course")
    topic = exercise_topic_key(exercise)
    family = str(exercise.get("family") or exercise.get("exercise_type") or "general")
    return f"{course}:{topic}:{family}"


def build_exercise_type_summaries(exercises, attempt_summaries):
    grouped = OrderedDict()
    for exercise in exercises:
        key = exercise_type_key(exercise)
        group = grouped.setdefault(
            key,
            {
                "key": key,
                "title": exercise_type_title(exercise),
                "topic": exercise_topic_key(exercise),
                "topic_title": exercise_topic_title(exercise),
                "course": exercise.get("course"),
                "count": 0,
                "difficulty_total": 0.0,
                "estimated_minutes": 0,
                "completed": 0,
                "started": 0,
            },
        )
        group["count"] += 1
        try:
            group["difficulty_total"] += float(exercise.get("difficulty") or 0)
        except (TypeError, ValueError):
            pass
        try:
            group["estimated_minutes"] += int(
                exercise.get("estimated_time_min") or exercise.get("estimated_minutes") or 0
            )
        except (TypeError, ValueError):
            pass

        status = attempt_summaries.get(str(exercise.get("id")), {}).get("status", "new")
        if status == "completed":
            group["completed"] += 1
        elif status == "started":
            group["started"] += 1

    for group in grouped.values():
        group["average_difficulty"] = round(group["difficulty_total"] / group["count"], 1)
        del group["difficulty_total"]

    return list(grouped.values())


def group_by_topic(type_summaries):
    """List of (topic title, its exercise types), in course order: T2 before T10."""
    groups = {}
    for summary in sorted(type_summaries, key=lambda item: topic_sort_key(item["topic"])):
        groups.setdefault(summary["topic_title"], []).append(summary)
    return list(groups.items())
