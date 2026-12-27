"""Students answer exercises: right, wrong, with other units and in strange ways."""

from decimal import Decimal

import pytest

from actions import answer_exercise, answer_field, layout_problems, results, start_exercise, submit
from demo_answers import correct_answer, plain_number, wrong_answer
from seed_staging import TEST_STUDENT
from services.exercise_attempt_service import response_fields
from services.exercise_units import FIXED_UNIT_TOPICS, conversion_factor
from site_content import exercises, find_field, practice_sample, topics

RIGHT, WRONG, PENDING = "Correcto", "Incorrecto", "Pendiente de revisión"


def exercise_id(exercise):
    return exercise["id"]


@pytest.mark.parametrize("exercise", practice_sample(), ids=exercise_id)
def test_right_and_wrong_answers(student_page, screenshot, exercise):
    page = student_page
    graded = [correct_answer(field) is not None for field in response_fields(exercise)]

    start_exercise(page, exercise)
    answer_exercise(page, exercise, correct_answer)
    submit(page)
    assert results(page) == [RIGHT if automatic else PENDING for automatic in graded]
    page.get_by_text("Ver solución guiada").click()
    problems = layout_problems(page)
    screenshot(page, f"ejercicios/{exercise['id']}-bien-ordenador")
    assert not problems

    page.get_by_role("button", name="Intentar de nuevo").click()
    page.get_by_role("button", name="Entregar").wait_for()
    answer_exercise(page, exercise, wrong_answer)
    submit(page)
    assert results(page) == [WRONG if automatic else PENDING for automatic in graded]


@pytest.mark.parametrize("topic", topics())
def test_exercise_on_a_phone(open_page, screenshot, topic):
    exercise = next(item for item in practice_sample() if item["topic"] == topic)
    page = open_page(TEST_STUDENT, "movil")
    start_exercise(page, exercise)
    problems = layout_problems(page)
    screenshot(page, f"ejercicios/{exercise['id']}-movil")
    assert not problems


def numeric_exercise():
    """An exercise with a plain number as answer, not zero and with some tolerance."""
    return find_field(
        lambda exercise, field: field["type"] == "numeric"
        and field.get("tolerance")
        and abs(field.get("expected_value") or 0) >= 1
    )


@pytest.mark.parametrize(
    "write, expected",
    [
        pytest.param(lambda value: "", WRONG, id="vacia"),
        pytest.param(lambda value: plain_number(value).replace(",", "."), RIGHT, id="con punto decimal"),
        pytest.param(lambda value: f"  {plain_number(value)}  ", RIGHT, id="con espacios"),
        pytest.param(lambda value: f"{Decimal(str(value)) / 1000}e3", RIGHT, id="notacion cientifica"),
        pytest.param(lambda value: f"{plain_number(Decimal(str(value)) * 2)}/2", RIGHT, id="fraccion"),
        pytest.param(lambda value: plain_number(-Decimal(str(value))), WRONG, id="signo cambiado"),
        pytest.param(lambda value: "1/0", PENDING, id="division por cero"),
        pytest.param(lambda value: "unos cuantos", PENDING, id="texto"),
        pytest.param(lambda value: "<script>document.title='roto'</script>", PENDING, id="codigo html"),
        pytest.param(lambda value: "9" * 3000, WRONG, id="muy larga"),
    ],
)
def test_strange_ways_to_write_a_number(student_page, write, expected):
    exercise, field = numeric_exercise()
    position = [item["id"] for item in response_fields(exercise)].index(field["id"])
    answer = write(field["expected_value"])
    start_exercise(student_page, exercise)
    answer_field(student_page, field, answer)
    submit(student_page)
    assert results(student_page)[position] == expected
    # What the student wrote is shown as text and is never executed.
    assert answer.strip() in student_page.locator(".exercise-field").nth(position).inner_text()
    assert student_page.title() != "roto"


def test_draft_keeps_the_answers(student_page):
    exercise, field = numeric_exercise()
    start_exercise(student_page, exercise)
    answer_field(student_page, field, "12,5")
    student_page.get_by_role("button", name="Guardar borrador").click()
    student_page.get_by_text("Borrador guardado").wait_for()
    student_page.goto(f"/exercise/{exercise['id']}")
    assert student_page.locator(f'[name="response_{field["id"]}"]').input_value() == "12,5"


def test_help_floats_while_the_mouse_is_on_the_icon(student_page):
    exercise, _ = numeric_exercise()
    start_exercise(student_page, exercise)
    icon = student_page.get_by_role("button", name="Cómo se escribe").first
    text = student_page.get_by_role("tooltip").first
    height = "document.documentElement.scrollHeight"
    before = student_page.evaluate(height)
    assert not text.is_visible()
    icon.hover()
    assert not text.is_visible()  # A mouse that just passes by does not open it.
    student_page.mouse.move(0, 0)
    student_page.wait_for_timeout(600)
    assert not text.is_visible()
    icon.hover()
    text.wait_for()
    assert student_page.evaluate(height) == before  # Nothing moves: it floats.
    student_page.mouse.move(0, 0)
    assert not text.is_visible()


def exercise_with_unit_choice():
    exercise, field = find_field(
        lambda exercise, field: field["type"] == "numeric"
        and len(field["unit_options"]) > 1
        and abs(field.get("expected_value") or 0) >= 1
    )
    if not exercise:
        pytest.skip("Ningún ejercicio deja elegir la unidad.")
    return exercise, field


def test_another_unit_is_converted(student_page, screenshot):
    exercise, field = exercise_with_unit_choice()
    unit = next(item for item in field["unit_options"] if item != field["unit"])
    converted = Decimal(str(field["expected_value"])) / conversion_factor(unit, field["unit"])
    position = [item["id"] for item in response_fields(exercise)].index(field["id"])

    start_exercise(student_page, exercise)
    selector = student_page.locator(f'[name="unit_{field["id"]}"]')
    assert selector.input_value() == field["unit"], "La unidad del ejercicio debe venir ya elegida"
    selector.select_option(unit)
    answer_field(student_page, field, plain_number(converted))
    submit(student_page)
    screenshot(student_page, "ejercicios/otra-unidad-ordenador")
    assert results(student_page)[position] == RIGHT


def test_right_number_with_the_wrong_unit_gets_a_hint(student_page):
    exercise, field = exercise_with_unit_choice()
    unit = next(item for item in field["unit_options"] if item != field["unit"])
    position = [item["id"] for item in response_fields(exercise)].index(field["id"])

    start_exercise(student_page, exercise)
    student_page.locator(f'[name="unit_{field["id"]}"]').select_option(unit)
    answer_field(student_page, field, correct_answer(field))
    submit(student_page)
    assert results(student_page)[position] == WRONG
    assert student_page.get_by_text("Revisa la unidad que has elegido").count() >= 1


def test_unit_is_fixed_when_the_exercise_practises_units(student_page):
    exercise, field = find_field(
        lambda exercise, field: exercise["topic"] in FIXED_UNIT_TOPICS
        and field["type"] == "numeric" and field.get("unit")
    )
    start_exercise(student_page, exercise)
    assert student_page.locator(f'[name="unit_{field["id"]}"]').count() == 0
    assert field["unit"] in student_page.locator(f'[id="unit_{field["id"]}"]').inner_text()


@pytest.mark.parametrize("topic", topics())
def test_every_exercise_looks_right(teacher_page, topic):
    """Statement, drawing, questions and solution of every exercise, without screenshots."""
    problems = []
    for exercise in exercises():
        if exercise["topic"] != topic:
            continue
        teacher_page.goto(f"/teacher/exercises/{exercise['id']}")
        problems += [f"{exercise['id']}: {problem}" for problem in layout_problems(teacher_page)]
    assert not problems, "\n".join(problems)


def test_timer_does_not_spoil_handing_in(student_page):
    """The timer once sent a later time while the form was on its way, and the answers were lost."""
    student_page.goto("/settings")
    with student_page.expect_navigation():
        student_page.get_by_role("switch", name="Cronómetro en los ejercicios").check()
    exercise, field = numeric_exercise()
    start_exercise(student_page, exercise)
    student_page.get_by_text("Cronómetro", exact=True).wait_for()
    answer_field(student_page, field, correct_answer(field))
    # The clock advances just after pressing the button and the form is slow to arrive.
    student_page.evaluate(
        """() => {
            const now = Date.now;
            document.querySelector('[data-exercise-timer-form]')
                .addEventListener('submit', () => { Date.now = () => now() + 5000; });
        }"""
    )

    def slow_submit(route):
        student_page.wait_for_timeout(1000)
        route.continue_()

    student_page.route("**/submit", slow_submit)
    submit(student_page)
