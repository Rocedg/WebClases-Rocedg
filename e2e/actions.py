"""Things a student does in an exercise, and checks shared by several tests."""

from services.exercise_attempt_service import response_fields


def start_exercise(page, exercise):
    page.goto(f"/exercise/{exercise['id']}")
    start = page.get_by_role("button", name="Empezar ejercicio")
    # A draft left by an earlier run opens directly.
    if start.count():
        start.click()
    page.get_by_role("button", name="Entregar").wait_for()


def answer_field(page, field, answer):
    name = f"response_{field['id']}"
    if field["type"] == "single_choice":
        if answer:
            page.locator(f'input[name="{name}"][value="{answer}"]').check()
    else:
        page.locator(f'[name="{name}"]').fill(answer)


def answer_exercise(page, exercise, build_answer):
    for field in response_fields(exercise):
        answer = build_answer(field)
        answer_field(page, field, "Respuesta de prueba." if answer is None else answer)


def submit(page):
    page.get_by_role("button", name="Entregar").click()
    page.get_by_role("heading", name="Entregado").wait_for()


def results(page):
    """The mark of each field, in order: Correcto, Incorrecto or Pendiente de revision."""
    return page.locator(".exercise-field [class*=badge-status-]").all_inner_texts()


def layout_problems(page):
    """Things that look broken in the page as it is now."""
    page.wait_for_load_state("load")
    # evaluate() waits for the promise: MathJax has finished when it resolves.
    return page.evaluate(
        """async () => {
            if (document.querySelector('script[src*="mathjax"]')) {
                if (!window.MathJax || !MathJax.startup) return ['MathJax no ha cargado'];
                const late = new Promise(resolve => setTimeout(resolve, 30000, 'late'));
                if (await Promise.race([MathJax.startup.promise, late]) === 'late') return ['MathJax no termina'];
            }
            const problems = [];
            const extra = document.documentElement.scrollWidth - document.documentElement.clientWidth;
            if (extra > 1) problems.push(`la página se sale ${extra} px por la derecha`);
            for (const image of document.images)
                if (image.complete && !image.naturalWidth) problems.push(`imagen rota: ${image.src}`);
            for (const error of document.querySelectorAll('mjx-merror'))
                problems.push(`fórmula mal escrita: ${error.getAttribute('title') || error.textContent}`);
            const text = document.querySelector('main').innerText;
            const raw = text.match(/.{0,30}\\\\[()\\[\\]].{0,30}/);
            if (raw && document.querySelector('script[src*="mathjax"]')) problems.push(`LaTeX sin convertir: ${raw[0]}`);
            return problems;
        }"""
    )
