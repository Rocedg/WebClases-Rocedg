# Architecture

## Runtime

`app.py` owns the Flask `app` object, routes, sessions, content loaders and CLI
commands. Render still starts with `gunicorn app:app`. `templates/` and `static/`
remain at Flask's conventional locations. There are no new blueprints, frontend
build tools or application packages.

`database.py` configures the existing Flask-SQLAlchemy extension. `models.py`
defines user account, activity, quiz attempt, exercise attempt, response and latest-study-state tables. `services/`
contains activity and exercise logic. Local persistence remains
`instance/web_clases_rocedg.sqlite`; production can use `DATABASE_URL`.

## Content map

| Concern | Editable content / metadata | Public delivery |
| --- | --- | --- |
| Proprietary lessons | `content/lessons/lessons.json`, `content/lessons/latex/` | `static/lessons/` |
| Lesson preparation | `content/lessons/intake/` (processing/unchecked stages) | Sources are not served |
| Reference topics | `content/lessons/topics.json` | Existing `static/pdfs/topics_y1/`, `topics_y2/` |
| Summaries and formula sheet | `content/lessons/summaries.json` | Existing `static/pdfs/resumenes/`, `formulario.pdf` |
| Guided exercises | `content/exercises/1bach/<topic>/_topic.json` + ordered block JSON files | `static/exercises/<course>/<topic>/` |
| Exercise LaTeX templates | `content/exercises/latex/` | Generated PDFs under `static/exercises/` |
| Exercise summary index | `content/exercises/index.json` (generated) | Loaded by Flask, not served statically |
| Quizzes | `content/exercises/quizzes.json` | Existing `static/pdfs/quizzes/` |
| Exam PDFs | `content/exams/exams.json` | Existing `static/pdfs/examenes/` |
| Mock exams | `content/exams/<course>/*.json`, one file per exam with its own exercises | `/exams/<slug>`, `static/exercises/<course>/simulacros/` |

The full exercise catalogue is loaded from topic JSON, with the generated index
as a fallback. The current 1bach banks live in `content/exercises/1bach/t0/`
through `t6/`: each topic has a `_topic.json` manifest and ordered block JSON
files. New exercises belong in the matching block file. T0 vectors and
measurement, and any other oversized block, are split into contiguous subtopic
files. The loader also accepts the legacy single-file layout for migration
tools. The existing 2bach editorial fixture still uses its own legacy
`exercises.json` path and remains stored for future work, but is excluded from
the public catalogue. The legacy quiz PDFs are likewise retained under
`static/pdfs/quizzes/` while their UI, quiz routes and direct static delivery
are disabled. SQL stores
student work keyed by exercise ID and version; it does not replace JSON
educational content.

Keep source/reference material and public assets separate. Existing public URLs
are stable because bookmarks and activity rows may contain those paths. Intake
PDFs are working source copies; legacy static PDFs are the public reference
library. This is an intentional source/public distinction, not competing content
roots. No compatibility symlinks or duplicate runtime loaders are used.

## Request flow: practising an exercise

1. `/homework` loads the catalogue with `load_exercise_catalogue()` in
   `app.py`, which reads every topic through
   `services/exercise_bank_loader.py` (manifest `_topic.json` plus block
   files) and drops `retired` exercises. `draft` is not filtered. Without
   filters it shows the topics of the chosen course (`user/bank.html`); with
   them, a list (`user/topic_exercises.html`). The filters live in the address
   and are applied by `services/question_bank.py`. Attempt summaries per exercise come from
   `exercise_attempt_service.get_catalogue_attempt_summaries()` and are grouped
   by `services/exercise_taxonomy.py`.
2. `/exercise/<id>` renders `templates/user/exercise_detail.html`. The statement
   and solution text pass through the `exercise_source` filter
   (`services/exercise_presentation.py`), which escapes HTML and turns `(a)`,
   `(b)`… into a list. MathJax renders the LaTeX in the browser.
3. `POST …/start` creates or resumes an `ExerciseAttempt`; `…/draft` saves
   `ExerciseResponse` rows without grading; `…/submit` grades every field
   server-side against the JSON (`_grade_response()`), stores the score and
   makes the attempt read-only. `…/timer` syncs active time.
4. Opening an attempt updates the study state (`mark_exercise_worked()` in
   `services/activity_service.py`). `/progress` and the teacher panel
   (`/teacher…`) read those study states, activity events and the stored
   attempts.

The course (1.º or 2.º) is kept in the session: `/course/<course>` sets it, and
until then it is the course of the last exercise practised. The exercise timer
is off unless the student turns it on in `/settings`; the choice is a cookie.

## Request flow: whole exams

`/exams`, `/exams/<year>-<sitting>-<series>` and its `/print/exam` and
`/print/solutions` build each exam from the exercises that share it in
`origin.exam` (`services/exam_catalogue.py`). Nothing else is stored. The exam
countdown (`static/js/exam-timer.js`) lives only in the browser.

The JSON format and grading rules are documented in
`docs/exercise-bank-format.md`; the authoring steps in
`docs/exercise-workflow.md`.

## Services

| Module | Responsibility |
| --- | --- |
| `exercise_bank_loader.py` | Load split or legacy topic banks in deterministic order. |
| `exercise_attempt_service.py` | Attempts, drafts, submission, grading, regrading, history. |
| `exercise_presentation.py` | Exercise number and safe rendering of statement/solution text. |
| `exercise_taxonomy.py` | Topic and exercise-type titles and catalogue summaries. |
| `question_bank.py` | Filters of the question bank and state of each exercise. |
| `exam_catalogue.py` | Whole PAU exams and their printed versions. |
| `activity_service.py` | Activity events, study state, progress snapshot. |
| `account_service.py` | Login, account creation, password changes, activation. |

Deployment on Render with Neon Postgres is documented in `docs/deployment.md`.

## Templates and frontend

- `templates/base.html`: layout, shared navigation and footer.
- `templates/components/`: reusable Jinja macros.
- `templates/user/`: study, practice, history and progress pages.
- `templates/errors/`: error pages.
- `static/css/`: tokens, layout, components, pages, responsive rules and the main
  `style.css` import file.
- `static/js/`: PDF lesson viewer, exercise MathJax configuration, existing
  exercise timer, and quiz progress behavior. Jinja passes dynamic values through
  HTML attributes.
- `static/images/`: shared brand assets.
- `static/vendor/pdfjs/`: pinned third-party browser runtime.

Use `asset_url()` and `url_for()` for resource references. Lesson PDFs are built
before deployment; requests never invoke LaTeX. Protected viewer routes and
resource tracking behavior are unchanged by the repository cleanup.

## Tools and documentation

`scripts/` contains Windows launch/setup scripts, exercise index generation,
content validation, lesson builds and review utilities. Launchers resolve the
repository from their own location. Lesson builds write to ignored
`tmp/lesson-review/`; approved PDFs are published separately.

`tests/` contains pytest smoke and integration tests. Tests use a temporary
database and must not replace the user's `instance/` database.

`docs/` is the documentation root. `docs/context/` holds agent context, feature
specifications and the chronological progress tracker; `docs/design/` holds
visual references; `docs/archive/` holds finished one-off reports. `README.md` and `AGENTS.md` remain discoverable entry points.
Older planning documents retain historical paths, with a current-path note.

## Invariants

- Keep Flask, Jinja and `gunicorn app:app`.
- Keep JSON learning content and the existing SQLAlchemy schema.
- Keep public PDF/asset URLs and resource IDs stable.
- Keep dependencies in `requirements.txt`; Render does not need LaTeX.
- Keep local databases, credentials, environments, caches and build output out of Git.
- Avoid moving backend modules or adding frameworks merely to change the tree.
