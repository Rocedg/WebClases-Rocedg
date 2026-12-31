"""Every page opens, on a computer and on a phone, and nothing sticks out or breaks."""

import re

import pytest

from actions import layout_problems
from conftest import log_in
from seed_staging import TEACHER, TEST_STUDENT

SCREENS = ["ordenador", "movil"]
STUDENT_PAGES = {
    "inicio": "/",
    "apuntes": "/topics",
    "banco": "/homework",
    "banco-t0": "/homework?topic=t0",
    "banco-t7": "/homework?topic=t7&origin=pau",
    "banco-busqueda": "/homework?q=satélite",
    "examenes": "/exams",
    "examen": "/exams/2026-junio-1",
    "examen-imprimir": "/exams/2026-junio-1/print/exam",
    "examen-soluciones": "/exams/2024-junio-1/print/solutions",
    "simulacro": "/exams/simulacro-cinematica",
    "simulacro-soluciones": "/exams/simulacro-final/print/solutions",
    "ajustes": "/settings",
    "progreso": "/progress",
    "historial": "/practice/history",
    "contrasena": "/account/password",
}
TEACHER_PAGES = {
    "panel": "/teacher",
    "alumno": "/teacher/student/demo-ana",
    "cuentas": "/teacher/accounts",
    "soluciones": "/teacher/exercises",
}


@pytest.mark.parametrize("screen", SCREENS)
@pytest.mark.parametrize("name", STUDENT_PAGES)
def test_student_page(open_page, screenshot, name, screen):
    page = open_page("demo-ana", screen)
    assert page.goto(STUDENT_PAGES[name]).status == 200
    problems = layout_problems(page)
    screenshot(page, f"paginas/{name}-{screen}")
    assert not problems


@pytest.mark.parametrize("screen", SCREENS)
@pytest.mark.parametrize("name", TEACHER_PAGES)
def test_teacher_page(open_page, screenshot, name, screen):
    page = open_page(TEACHER, screen)
    assert page.goto(TEACHER_PAGES[name]).status == 200
    problems = layout_problems(page)
    screenshot(page, f"profesor/{name}-{screen}")
    assert not problems


def test_new_student_sees_empty_pages(open_page, screenshot):
    page = open_page("demo-nuevo", "movil")
    for name in ("progreso", "historial"):
        assert page.goto(STUDENT_PAGES[name]).status == 200
        assert not layout_problems(page)
        screenshot(page, f"paginas/{name}-sin-datos-movil")


def test_phone_menu_leads_to_the_bank(open_page, screenshot):
    page = open_page(TEST_STUDENT, "movil")
    page.goto("/")
    page.get_by_role("button", name="Abrir navegación").click()
    link = page.locator("#mainNav").get_by_role("link", name="Banco de preguntas")
    link.wait_for()
    page.wait_for_function("!document.querySelector('#mainNav').classList.contains('collapsing')")
    screenshot(page, "paginas/menu-movil", full_page=False)
    link.click()
    page.wait_for_url("**/homework")


def test_exam_countdown_follows_the_student(open_page):
    page = open_page(TEST_STUDENT)
    page.goto("/exams/2026-junio-1")
    bar = page.locator("[data-exam-timer-bar]")
    assert not bar.is_visible()
    page.get_by_role("switch", name="Con cronómetro").check()
    page.goto("/exercise/t7_pau_p_001")
    assert bar.get_by_role("link", name="PAU junio 2026, serie 1").is_visible()
    assert re.match(r"1:(30:00|29:\d\d)", bar.get_by_role("timer").inner_text())
    bar.get_by_role("button", name="Quitar").click()
    assert not bar.is_visible()


def test_login(open_page, base_url, screenshot):
    # A visitor is sent to the login page.
    page = open_page(None)
    page.goto("/homework")
    page.wait_for_url("**/login")
    screenshot(page, "paginas/login-ordenador")

    log_in(page, base_url, TEST_STUDENT, "una-clave-falsa")
    assert page.get_by_text("Credenciales incorrectas").is_visible()

    # A disabled account cannot enter, even with the right password.
    log_in(page, base_url, "demo-david")
    assert page.get_by_text("Credenciales incorrectas").is_visible()

    log_in(page, base_url, TEST_STUDENT)
    page.wait_for_url(f"{base_url}/")
    page.get_by_role("link", name="Salir").click()
    page.goto("/progress")
    page.wait_for_url("**/login")


def test_student_cannot_open_the_teacher_panel(open_page):
    page = open_page(TEST_STUDENT, watch=False)
    for path in TEACHER_PAGES.values():
        assert page.goto(path).status == 403


def test_teacher_sees_the_answers_of_a_student(teacher_page, screenshot):
    teacher_page.goto("/teacher")
    teacher_page.get_by_role("link", name=re.compile("demo-bruno")).click()
    teacher_page.get_by_role("link", name="Ver respuestas").last.click()
    teacher_page.wait_for_url("**/attempt/*")
    assert not layout_problems(teacher_page)
    screenshot(teacher_page, "profesor/respuestas-ordenador")


def test_dark_mode_is_chosen_in_settings_and_kept(open_page, screenshot):
    page = open_page(TEST_STUDENT)
    theme = "document.documentElement.dataset.bsTheme"
    page.goto("/settings")
    assert page.evaluate(theme) == "light"
    page.get_by_text("Modo oscuro").click()
    page.goto("/homework")
    assert page.evaluate(theme) == "dark"
    screenshot(page, "paginas/banco-oscuro")

    page.goto("/settings")
    page.emulate_media(color_scheme="light")
    page.get_by_text("Como el dispositivo").click()
    assert page.evaluate(theme) == "light"
    page.emulate_media(color_scheme="dark")
    page.wait_for_function(f"{theme} === 'dark'")


def test_google_is_only_asked_when_a_language_is_chosen(open_page):
    page = open_page(TEST_STUDENT)
    asked = []

    def pretend_to_be_google(route):
        asked.append(route.request.url)
        route.fulfill(content_type="text/javascript", body="")

    page.route("https://translate.google.com/**", pretend_to_be_google)
    note = page.locator("[data-translation-note]")
    page.goto("/settings")
    page.wait_for_load_state("networkidle")
    assert not asked and not note.is_visible()

    with page.expect_request("https://translate.google.com/**"):
        page.get_by_text("Català", exact=True).click()
    note.wait_for()

    page.get_by_role("button", name="Ver en castellano").click()
    note.wait_for(state="hidden")
    asked.clear()
    page.goto("/homework")
    page.wait_for_load_state("networkidle")
    assert not asked


@pytest.mark.parametrize("width", [1200, 1440, 1920])
@pytest.mark.parametrize("name", ["demo-ana", TEACHER])
def test_menu_bar_is_one_aligned_line(open_page, name, width):
    page = open_page(name)
    page.set_viewport_size({"width": width, "height": 800})
    page.goto("/")
    centres = page.evaluate(
        """() => ['.brand-mark', '.site-nav-list', '.nav-user'].map(selector => {
            const box = document.querySelector(selector).getBoundingClientRect();
            return box.top + box.height / 2;
        })"""
    )
    assert max(centres) - min(centres) <= 2
