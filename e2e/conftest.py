"""Browser tests: a real Chromium uses the website as a student or a teacher.

By default they start the website here with a temporary database filled by
`scripts/seed_staging.py`. Settings (all optional):

- E2E_DATABASE_URL: use this empty database instead of a temporary SQLite file.
- E2E_BASE_URL + STAGING_PASSWORD: test a website that is already running, such
  as staging. The checked-out code must be the same version that is deployed.
- E2E_SCREENSHOTS: folder for the screenshots (default: tmp/e2e-screenshots).
"""

import os
import re
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

import pytest
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from seed_staging import TEACHER, TEST_STUDENT  # noqa: E402  (needs the path above)
from site_content import exercises  # noqa: E402

SCREENSHOTS = Path(os.environ.get("E2E_SCREENSHOTS") or ROOT / "tmp" / "e2e-screenshots")
PASSWORD = os.environ.get("STAGING_PASSWORD") or "solo-para-tests"
# Render's free plan needs about a minute to wake up.
FIRST_LOAD_TIMEOUT = 120_000


def _free_port():
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


@pytest.fixture(scope="session")
def base_url(tmp_path_factory):
    remote = os.environ.get("E2E_BASE_URL")
    if remote:
        yield remote.rstrip("/")
        return

    folder = tmp_path_factory.mktemp("website")
    environment = {
        **os.environ,
        "APP_ENV": "staging",
        "STAGING_PASSWORD": PASSWORD,
        "SECRET_KEY": "only-for-browser-tests",
        "DATABASE_URL": os.environ.get("E2E_DATABASE_URL") or f"sqlite:///{(folder / 'e2e.sqlite').as_posix()}",
        "PYTHONIOENCODING": "utf-8",
    }
    subprocess.run([sys.executable, str(ROOT / "scripts" / "seed_staging.py")], env=environment, check=True)

    url = f"http://127.0.0.1:{_free_port()}"
    log_path = folder / "server.log"
    with log_path.open("w", encoding="utf-8") as log:
        server = subprocess.Popen(
            [sys.executable, "-m", "flask", "--app", "app", "run", "--port", url.rsplit(":", 1)[1]],
            cwd=ROOT, env=environment, stdout=log, stderr=subprocess.STDOUT,
        )
        try:
            for _ in range(120):
                try:
                    urllib.request.urlopen(f"{url}/login", timeout=5)
                    break
                except OSError:
                    time.sleep(0.5)
            else:
                pytest.exit(f"The website did not start:\n{log_path.read_text(encoding='utf-8')}", returncode=1)
            yield url
        finally:
            server.terminate()
            server.wait(timeout=20)


@pytest.fixture(scope="session")
def playwright_session():
    with sync_playwright() as playwright:
        yield playwright


@pytest.fixture(scope="session")
def chromium(playwright_session):
    browser = playwright_session.chromium.launch()
    yield browser
    browser.close()


@pytest.fixture(scope="session")
def screens(playwright_session):
    """Browser settings of each screen size. The phone also emulates touch."""
    return {
        "ordenador": {"viewport": {"width": 1440, "height": 900}},
        "movil": playwright_session.devices["Pixel 7"],
    }


def log_in(page, base_url, username, password=PASSWORD):
    page.goto(f"{base_url}/login", timeout=FIRST_LOAD_TIMEOUT)
    page.get_by_label("Usuario").fill(username)
    page.get_by_label("Contraseña").fill(password)
    page.locator("form button[type=submit]").click()


@pytest.fixture(scope="session")
def sessions(chromium, base_url):
    """Log in once per account and reuse the cookie in every test."""
    saved = {}

    def session_for(username):
        if username not in saved:
            context = chromium.new_context()
            page = context.new_page()
            log_in(page, base_url, username)
            page.wait_for_url(f"{base_url}/")
            saved[username] = context.storage_state()
            context.close()
        return saved[username]

    return session_for


class Problems(list):
    """JavaScript errors and failed downloads of our own files while a page is used."""

    def watch(self, page, base_url):
        page.on("pageerror", lambda error: self.append(f"{page.url}: error de JavaScript: {error}"))

        def check(response):
            # Leaving the page sends the timer once more. If the exercise has just been
            # handed in, the website answers 403 and nothing is lost.
            late_timer = response.status == 403 and response.url.endswith("/timer")
            if response.url.startswith(base_url) and response.status >= 400 and not late_timer:
                self.append(f"{page.url}: {response.status} en {response.url}")

        page.on("response", check)


@pytest.fixture
def open_page(chromium, base_url, sessions, screens):
    """Give logged-in pages, and fail the test if one had errors."""
    contexts = []
    problems = Problems()

    def open_as(username, screen="ordenador", watch=True):
        context = chromium.new_context(
            base_url=base_url, storage_state=sessions(username) if username else None, **screens[screen]
        )
        contexts.append(context)
        page = context.new_page()
        page.set_default_timeout(20_000)
        if watch:
            problems.watch(page, base_url)
        return page

    yield open_as
    for context in contexts:
        context.close()
    assert not problems, "\n".join(problems)


@pytest.fixture
def student_page(open_page):
    return open_page(TEST_STUDENT)


@pytest.fixture
def teacher_page(open_page):
    return open_page(TEACHER)


@pytest.fixture(scope="session")
def screenshot():
    def save(page, name, full_page=True):
        path = SCREENSHOTS / f"{re.sub(r'[^A-Za-z0-9/_-]+', '-', name)}.png"
        path.parent.mkdir(parents=True, exist_ok=True)
        page.screenshot(path=path, full_page=full_page, animations="disabled")

    return save


@pytest.fixture(scope="session")
def catalogue():
    return exercises()
