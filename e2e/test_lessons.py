"""Every lesson opens in the PDF viewer."""

import pytest

from actions import layout_problems
from seed_staging import TEST_STUDENT
from site_content import lessons


@pytest.mark.parametrize("screen", ["ordenador", "movil"])
@pytest.mark.parametrize("lesson", lessons(), ids=lambda lesson: str(lesson["id"]))
def test_lesson(open_page, screenshot, lesson, screen):
    page = open_page(TEST_STUDENT, screen)
    assert page.goto(f"/lesson/{lesson['id']}").status == 200
    page.locator("[data-pdf-canvas]").wait_for()
    total = int(page.locator("[data-total-pages]").inner_text())
    if lesson.get("pages"):
        assert total == lesson["pages"], "lessons.json dice otro número de páginas"
    problems = layout_problems(page)
    screenshot(page, f"lecciones/{lesson['id']}-{screen}")
    assert not problems

    if total > 1:
        page.get_by_role("button", name="Página siguiente").click()
        page.get_by_text(f"Página 2 de {total}").first.wait_for()

    if screen == "ordenador":
        download = page.context.request.get(f"/resource/lesson_pdf/{lesson['id']}/download")
        assert download.ok
        assert download.body().startswith(b"%PDF")
