import re

from app import app as flask_app, load_exercise_catalogue
from services.exercise_presentation import exercise_number

TOPICS = ["t0", "t1", "t2", "t3", "t4", "t5", "t6"]


def test_every_first_year_topic_is_numbered_from_1_in_catalogue_order():
    exercises = [e for e in load_exercise_catalogue()["exercises"] if e.get("course") == "1bach"]
    for topic in TOPICS:
        visible = [e for e in exercises if e["topic"] == topic and e.get("status") != "retired"]
        assert visible, topic
        expected = list(range(1, len(visible) + 1))
        assert [e.get("number") for e in visible] == expected, topic
        assert [exercise_number(e) for e in visible] == expected, topic


def test_second_year_topics_follow_first_year_and_number_pau_after_own():
    """Numbers 1-30 of each 2.º topic are the own exercises; the PAU ones follow."""
    exercises = load_exercise_catalogue()["exercises"]
    topics = list(dict.fromkeys(e["topic"] for e in exercises))
    assert topics == sorted(topics, key=lambda topic: int(topic[1:]))
    second_year = topics[topics.index("t6") + 1:]
    assert "t7" in second_year
    for topic in second_year:
        numbers = [
            e["number"] for e in exercises if e["topic"] == topic and e["family"] in {"pau_p", "pau_q"}
        ]
        assert numbers == list(range(31, 31 + len(numbers))), topic


def test_practice_page_lists_the_topics_in_course_order():
    client = flask_app.test_client()
    with client.session_transaction() as session:
        session["username"], session["role"] = "Guest", "student"
    page = "".join(
        client.get(f"/course/{course}?section=homework", follow_redirects=True).get_data(as_text=True)
        for course in ("1bach", "2bach")
    )
    shown = [int(number) for number in re.findall(r'class="topic-code">T(\d+)<', page)]
    assert shown == sorted(shown)
    assert len(shown) == 17
