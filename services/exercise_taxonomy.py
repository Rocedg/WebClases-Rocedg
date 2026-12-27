"""Small compatibility layer for human-readable exercise taxonomy."""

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

# Blocks of topics of each course: name, colour (.tone-* of tokens.css) and topics.
COURSE_BLOCKS = {
    "1bach": [
        ("Herramientas", "grey", ["t0"]),
        ("Cinemática", "green", ["t1", "t2"]),
        ("Dinámica", "orange", ["t3", "t4"]),
        ("Energía y choques", "purple", ["t5", "t6"]),
    ],
    "2bach": [
        ("Gravitación", "blue", ["t7"]),
        ("Ondas y sonido", "green", ["t8", "t9"]),
        ("Electromagnetismo", "orange", ["t10", "t11", "t12"]),
        ("Física moderna", "purple", ["t13", "t14", "t15"]),
        ("Óptica", "ochre", ["t16"]),
    ],
}
COURSE_NAMES = {"1bach": "1.º Bachillerato", "2bach": "2.º Bachillerato"}
TOPIC_TONES = {
    topic: tone for blocks in COURSE_BLOCKS.values() for _, tone, topics in blocks for topic in topics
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


def topic_course(topic):
    """'1bach' for T0-T6, '2bach' for T7-T16, None for anything else."""
    for course, blocks in COURSE_BLOCKS.items():
        if any(topic in topics for _, _, topics in blocks):
            return course
    return None


def topic_name(topic):
    """Name of a topic without its number: "Gravitación"."""
    return TOPIC_TITLES.get(topic, topic).split(" · ", 1)[-1]


def is_pau(exercise):
    return bool((exercise.get("origin") or {}).get("exam"))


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


def build_topic_summaries(exercises, attempt_summaries):
    """{topic: exercises, own and PAU ones, how many are done, names of its sections}."""
    topics = {}
    for exercise in exercises:
        topic = topics.setdefault(
            exercise_topic_key(exercise),
            {"count": 0, "own": 0, "pau": 0, "done": 0, "sections": []},
        )
        topic["count"] += 1
        topic["pau" if is_pau(exercise) else "own"] += 1
        if attempt_summaries.get(str(exercise.get("id")), {}).get("submitted_count"):
            topic["done"] += 1
        section = exercise_type_title(exercise)
        if not is_pau(exercise) and section not in topic["sections"]:
            topic["sections"].append(section)
    return topics
