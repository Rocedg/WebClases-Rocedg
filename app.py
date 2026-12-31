from datetime import datetime
from functools import wraps
import json
import os
import secrets
from pathlib import Path

import click
from sqlalchemy import func, inspect, text
from flask import Flask, flash, jsonify, redirect, render_template, request, send_file, session, url_for
from werkzeug.security import generate_password_hash

from database import db, init_app as init_database
from models import (
    ExerciseAttempt,
    User,
    UserActivityEvent,
    UserQuizAttempt,
    UserResourceAccess,
    UserStudyState,
    UserTopicProgress,
    utc_now,
)
from services.exercise_presentation import exercise_number, expected_answer_text, group_fields_by_part, render_exercise_source, response_help
from services.exercise_bank_loader import load_topic_banks
from services.exam_catalogue import (
    build_exams,
    exam_progress,
    exam_rule,
    exam_slug,
    load_mock_exams,
    loose_years,
    mock_exam_score,
    question_and_answer,
)
from services.exercise_taxonomy import (
    COURSE_BLOCKS,
    COURSE_NAMES,
    build_topic_summaries,
    exercise_topic_title,
    exercise_type_key,
    exercise_type_title,
    is_pau,
    topic_course,
    topic_name,
    topic_sort_key,
    topic_tone,
)
from services.exercise_units import split_value_and_unit
from services.pau_exam import pau_label
from services.question_bank import STATE_LABELS, exercise_state, filter_exercises, filter_groups, read_filters
from services.activity_service import (
    get_user_activity_snapshot,
    mark_exercise_worked,
    mark_lesson_opened,
    mark_topic_opened,
    record_activity_event,
    record_quiz_attempt,
    record_resource_access,
)
from services.exercise_attempt_service import (
    ExerciseAttemptError,
    ExerciseAttemptForbidden,
    attempt_correction_summary,
    field_map,
    format_duration,
    get_catalogue_attempt_summaries,
    get_attempt_for_teacher,
    get_owned_attempt,
    get_student_attempt_history,
    latest_started_attempt,
    next_exercise_after,
    response_fields,
    response_map,
    regrade_submitted_attempts,
    save_draft,
    start_or_resume_attempt,
    sync_attempt_timer,
    submit_attempt,
)
from services.account_service import (
    PASSWORD_MISMATCH,
    PASSWORD_TOO_SHORT,
    TEACHER_ACCOUNT,
    USERNAME_INVALID,
    USERNAME_TAKEN,
    USER_NOT_FOUND,
    authenticate_user,
    create_student,
    reset_student_password,
    set_user_active,
    update_password,
)


app = Flask(__name__)
app.jinja_env.filters['exercise_source'] = render_exercise_source
app.jinja_env.filters['decimal_comma'] = lambda number: f'{number:.1f}'.removesuffix('.0').replace('.', ',')
app.jinja_env.filters['groupby_part'] = group_fields_by_part
app.jinja_env.globals.update(
    exercise_number=exercise_number,
    expected_answer_text=expected_answer_text,
    split_value_and_unit=split_value_and_unit,
    response_help=response_help,
    pau_label=pau_label,
    topic_title=exercise_topic_title,
    topic_tone=topic_tone,
    topic_name=topic_name,
    exercise_type_key=exercise_type_key,
    exam_slug=exam_slug,
    exercise_state=exercise_state,
    is_pau=is_pau,
    state_labels=STATE_LABELS,
    course_names=COURSE_NAMES,
)
secret_key = os.environ.get("SECRET_KEY")
if not secret_key and __name__ == "__main__":
    secret_key = secrets.token_hex(32)
if not secret_key:
    raise RuntimeError("SECRET_KEY must be configured before importing the application")
app.secret_key = secret_key
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
init_database(app)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CONTENT_DIR = os.path.join(BASE_DIR, 'content')
STATIC_DIR = os.path.join(BASE_DIR, 'static')
QUIZZES_WEB_ENABLED = False

ROLE_STUDENT = 'student'
ROLE_TEACHER = 'teacher'
ROLE_LABELS = {ROLE_STUDENT: 'Alumno', ROLE_TEACHER: 'Profesor'}
ACCOUNT_ERROR_MESSAGES = {
    PASSWORD_MISMATCH: 'Las dos contraseñas no coinciden.',
    PASSWORD_TOO_SHORT: 'La contraseña debe tener al menos 8 caracteres.',
    TEACHER_ACCOUNT: 'Esta acción solo está disponible para cuentas de alumnos.',
    USERNAME_INVALID: 'El usuario debe tener entre 3 y 30 caracteres y solo puede usar letras, números, punto, guion y guion bajo.',
    USERNAME_TAKEN: 'Ese usuario ya existe, aunque cambie mayúsculas o minúsculas.',
    USER_NOT_FOUND: 'No se ha encontrado esa cuenta.',
}

NAV_ITEMS = [
    {
        'endpoint': 'topics',
        'label': 'Apuntes',
        'description': 'Lecciones en PDF',
        'icon': 'notes'
    },
    {
        'endpoint': 'homework',
        'label': 'Banco de preguntas',
        'description': 'Ejercicios por temas',
        'icon': 'bank'
    },
    {
        'endpoint': 'exams',
        'label': 'Exámenes',
        'description': 'Simulacros y correcciones',
        'icon': 'exam'
    },
    {
        'endpoint': 'progress',
        'label': 'Mi progreso',
        'description': 'Ruta recomendada y refuerzo',
        'icon': 'prog'
    },
    {
        'endpoint': 'teacher',
        'label': 'Panel',
        'description': 'Seguimiento de alumnos',
        'icon': 'panel',
        'teacher_only': True,
    }
]


def current_course():
    """Course shown in the bank, notes and exams: the one chosen, else the one last practised."""
    if session.get('course') not in COURSE_BLOCKS:
        state = UserStudyState.query.filter_by(username=current_username()).one_or_none()
        session['course'] = (state and topic_course(state.last_exercise_topic)) or '1bach'
    return session['course']


def exercise_timer_wanted():
    """The timer is off unless the student turns it on in Ajustes. The choice lives in the browser."""
    return request.cookies.get('exercise_timer') == '1'


def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'username' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function


def teacher_required(f):
    # Reserved for the future teacher dashboard; teachers can already use every
    # student page through login_required.
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'username' not in session:
            return redirect(url_for('login'))
        if session.get('role') != ROLE_TEACHER:
            return render_template('errors/403.html'), 403
        return f(*args, **kwargs)
    return decorated_function


@app.before_request
def block_reserved_quiz_pdfs():
    if not QUIZZES_WEB_ENABLED and request.path.startswith('/static/pdfs/quizzes/'):
        return render_template('errors/404.html'), 404


def load_json_file(path, fallback):
    try:
        with open(path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return fallback


def content_path(filename):
    return os.path.join(CONTENT_DIR, filename)


def load_topics():
    return load_json_file(content_path('lessons/topics.json'), {'topics': []})


def load_quizzes():
    quizzes_path = content_path('exercises/quizzes.json')

    try:
        if not os.path.exists(quizzes_path):
            with open(quizzes_path, 'w', encoding='utf-8') as f:
                json.dump({'quizzes': []}, f)

        with open(quizzes_path, 'r', encoding='utf-8') as f:
            data = json.load(f)

        valid_quizzes = []
        for quiz in data.get('quizzes', []):
            required = ['id', 'title', 'question_count', 'correct_answers', 'pdfs']
            if all(key in quiz for key in required):
                valid_quizzes.append(quiz)
            else:
                print(f"Quiz inválido omitido: {quiz.get('title', 'Sin título')}")

        return {'quizzes': valid_quizzes}
    except Exception as e:
        print(f"Error cargando quizzes: {str(e)}")
        return {'quizzes': []}


def load_exams():
    return load_json_file(content_path('exams/exams.json'), {'exams': []})


def load_summaries():
    return load_json_file(content_path('lessons/summaries.json'), {'summaries': []})


def load_lessons():
    return load_json_file(content_path('lessons/lessons.json'), {'lessons': []})


def load_exercise_index():
    return load_json_file(content_path('exercises/index.json'), {'exercises': []})




def exercise_bank_paths():
    return [str(path) for path, _ in load_topic_banks(Path(CONTENT_DIR) / 'exercises')]


def is_catalogue_exercise(exercise):
    # 2.º uses the same format as 1.º; the old induction pilot has no response_mode and stays out.
    return exercise.get('course') == '1bach' or (
        exercise.get('course') == '2bach' and bool(exercise.get('response_mode'))
    )


def load_exercise_catalogue():
    exercises = []

    for _, data in load_topic_banks(Path(CONTENT_DIR) / 'exercises'):
        for exercise in data.get('exercises', []):
            if (
                isinstance(exercise, dict)
                and exercise.get('id')
                and exercise.get('status') != 'retired'
                and is_catalogue_exercise(exercise)
            ):
                exercise.setdefault('version', 1)
                exercises.append(exercise)

    if exercises:
        return {'exercises': exercises}

    data = load_exercise_index()
    data['exercises'] = [
        exercise for exercise in data.get('exercises', [])
        if isinstance(exercise, dict) and exercise.get('course') == '1bach'
    ]
    for exercise in data.get('exercises', []):
        if isinstance(exercise, dict):
            exercise.setdefault('version', 1)
    return data


def all_mock_exams():
    return load_mock_exams(content_path('exams'))


def load_all_exercises():
    """The question bank plus the exercises of the mock exams.

    Lists, counts and progress by topic use load_exercise_catalogue(), so the mock
    exams do not appear there. Pages of one exercise or one attempt use this one.
    """
    return load_exercise_catalogue()['exercises'] + [
        exercise for exam in all_mock_exams() for exercise in exam['exercises']
    ]


def mock_exam_of(exercise):
    return next(
        (exam for exam in all_mock_exams() if any(e['id'] == exercise.get('id') for e in exam['exercises'])),
        None,
    )


def asset_url(path):
    if not path:
        return ''
    if path.startswith(('http://', 'https://', '/')):
        return path
    if path.startswith('static/'):
        return url_for('static', filename=path.replace('static/', '', 1))
    return url_for('static', filename=path)


def static_resource_path(path):
    if not path or path.startswith(('http://', 'https://', '/')):
        return None

    normalized_path = path.replace('\\', '/').lstrip('/')
    if normalized_path.startswith('static/'):
        normalized_path = normalized_path.replace('static/', '', 1)

    parts = [part for part in normalized_path.split('/') if part]
    if not parts or any(part in {'.', '..'} for part in parts):
        return None

    candidate = os.path.abspath(os.path.join(STATIC_DIR, *parts))
    static_root = os.path.abspath(STATIC_DIR)
    try:
        if os.path.commonpath([static_root, candidate]) != static_root:
            return None
    except ValueError:
        return None

    return candidate


def content_disposition_header(action, filename):
    disposition = 'attachment' if action == 'download' else 'inline'
    try:
        filename.encode('ascii')
    except UnicodeEncodeError:
        return None

    safe_filename = filename.replace('\\', '_').replace('/', '_').replace('"', '\\"')
    return f'{disposition}; filename="{safe_filename}"'


def send_tracked_pdf(resource, action):
    local_path = static_resource_path(resource['path'])
    if not local_path or not os.path.isfile(local_path):
        return render_template('errors/404.html'), 404

    filename = os.path.basename(local_path)
    response = send_file(
        local_path,
        mimetype='application/pdf',
        as_attachment=action == 'download',
        download_name=filename,
        conditional=False,
        etag=False,
    )
    content_disposition = content_disposition_header(action, filename)
    if content_disposition:
        response.headers['Content-Disposition'] = content_disposition
    response.headers['Cache-Control'] = 'no-store, max-age=0'
    response.headers['Pragma'] = 'no-cache'
    response.headers['Expires'] = '0'
    return response


def send_inline_lesson_pdf(lesson):
    local_path = static_resource_path(lesson.get('url'))
    if not local_path or not os.path.isfile(local_path):
        return render_template('errors/404.html'), 404

    response = send_file(
        local_path,
        mimetype='application/pdf',
        as_attachment=False,
        download_name=os.path.basename(local_path),
        conditional=True,
    )
    response.headers['Cache-Control'] = 'private, max-age=300'
    return response


def current_username():
    return session.get('username')


def list_student_usernames():
    usernames = {
        user.username
        for user in db.session.scalars(
            db.select(User).where(User.role == ROLE_STUDENT)
        ).all()
    }
    for model in (
        ExerciseAttempt,
        UserActivityEvent,
        UserQuizAttempt,
        UserResourceAccess,
        UserStudyState,
        UserTopicProgress,
    ):
        usernames.update(
            username
            for username in db.session.scalars(
                db.select(model.username).distinct()
            ).all()
            if username
        )
    return sorted(usernames, key=str.casefold)


def teacher_student_summary(username, exercises):
    snapshot = get_user_activity_snapshot(username, exercises=exercises)
    user = db.session.scalar(db.select(User).where(User.username == username))
    dates = [
        snapshot['latest_topic'].last_opened_at if snapshot['latest_topic'] else None,
        snapshot['study_state'].last_lesson_at if snapshot['study_state'] else None,
        snapshot['study_state'].last_exercise_at if snapshot['study_state'] else None,
        db.session.scalar(
            db.select(db.func.max(ExerciseAttempt.updated_at)).where(
                ExerciseAttempt.username == username
            )
        ),
        db.session.scalar(
            db.select(db.func.max(UserActivityEvent.created_at)).where(
                UserActivityEvent.username == username
            )
        ),
        db.session.scalar(
            db.select(db.func.max(UserResourceAccess.created_at)).where(
                UserResourceAccess.username == username
            )
        ),
        db.session.scalar(
            db.select(db.func.max(UserQuizAttempt.submitted_at)).where(
                UserQuizAttempt.username == username
            )
        ),
    ]
    latest_activity = max((date for date in dates if date), default=None)
    state = snapshot['study_state']
    latest_topic = (
        snapshot['latest_topic'].topic_title
        if snapshot['latest_topic']
        else state.last_exercise_topic_title if state else None
    )
    return {
        'username': username,
        'user': user,
        'snapshot': snapshot,
        'latest_activity': latest_activity,
        'latest_topic': latest_topic,
    }


def lesson_topic_key(lesson):
    prefix = str(lesson.get('id') or '').split('-', 1)[0].lower()
    return prefix if prefix in {f't{number}' for number in range(17)} else None


def course_items(items, course):
    """Lessons, summaries or exam PDFs of a course; their files say 'y1' or 'y2'."""
    return [item for item in items if item.get('year') == {'1bach': 'y1', '2bach': 'y2'}[course]]


def find_by_id(items, item_id):
    item_id = str(item_id)
    return next((item for item in items if str(item.get('id')) == item_id), None)


def exercise_response_values(form):
    values = {}
    prefix = 'response_'
    for key, value in form.items():
        if key.startswith(prefix):
            unit = form.get('unit_' + key[len(prefix):], '')
            values[key[len(prefix):]] = f'{value.strip()} {unit}' if unit and value.strip() else value
    return values


def exercise_timer_values(form):
    if 'timer_duration_seconds' not in form:
        return None
    return {
        'duration_seconds': form.get('timer_duration_seconds'),
        'timer_enabled': form.get('timer_enabled'),
        'timer_paused': form.get('timer_paused'),
    }


def exercise_titles_by_id():
    titles = {
        str(exercise.get('id')): exercise.get('title')
        for exercise in load_all_exercises()
    }
    for _, data in load_topic_banks(Path(CONTENT_DIR) / 'exercises'):
        for exercise in data.get('exercises', []):
            if isinstance(exercise, dict) and exercise.get('id'):
                titles.setdefault(str(exercise.get('id')), exercise.get('title'))
        for exercise in data.get('retired_exercises', []):
            if isinstance(exercise, dict) and exercise.get('id'):
                titles.setdefault(str(exercise.get('id')), exercise.get('title'))
    return titles


def exercise_numbers_by_id():
    return {
        str(exercise.get('id')): exercise_number(exercise)
        for exercise in load_all_exercises()
    }


def active_exercise_ids():
    return {
        str(exercise.get('id'))
        for exercise in load_all_exercises()
        if exercise.get('id')
    }


def exercise_time(exercise):
    return exercise.get('estimated_time_min') or exercise.get('estimated_minutes')


def exercise_type(exercise):
    return exercise_type_title(exercise)


def public_static_exists(path):
    local_path = static_resource_path(path)
    return bool(local_path and os.path.isfile(local_path))


def ensure_database_schema():
    inspector = inspect(db.engine)
    if 'exercise_attempts' in inspector.get_table_names():
        columns = {column['name'] for column in inspector.get_columns('exercise_attempts')}
        additions = {
            'active_duration_seconds': 'INTEGER',
            'timer_enabled': 'BOOLEAN NOT NULL DEFAULT TRUE',
            'timer_paused': 'BOOLEAN NOT NULL DEFAULT FALSE',
        }
        for column, ddl in additions.items():
            if column not in columns:
                db.session.execute(text(f'ALTER TABLE exercise_attempts ADD COLUMN {column} {ddl}'))
    if 'exercise_responses' in inspector.get_table_names():
        columns = {column['name'] for column in inspector.get_columns('exercise_responses')}
        if 'canonical_value' not in columns:
            db.session.execute(text('ALTER TABLE exercise_responses ADD COLUMN canonical_value TEXT'))
    db.session.commit()


# Create missing tables on startup: Render's free disk is ephemeral, so the
# SQLite file starts empty after every deploy or restart. Both calls are
# idempotent and never drop or recreate existing tables.
with app.app_context():
    try:
        db.create_all()
        ensure_database_schema()
    except Exception:
        db.session.rollback()
        app.logger.exception('Database schema setup failed at startup')


def find_tracked_resource(resource_type, resource_id):
    if resource_type == 'topic_pdf':
        item = find_by_id(load_topics().get('topics', []), resource_id)
        object_type = 'topic'
    elif resource_type == 'lesson_pdf':
        item = find_by_id(load_lessons().get('lessons', []), resource_id)
        object_type = 'lesson'
    elif resource_type == 'summary_pdf':
        item = find_by_id(load_summaries().get('summaries', []), resource_id)
        object_type = 'summary'
    elif resource_type == 'exam_pdf':
        item = find_by_id(load_exams().get('exams', []), resource_id)
        object_type = 'exam'
    elif QUIZZES_WEB_ENABLED and resource_type in {'quiz_question_pdf', 'solution_pdf'}:
        quiz = find_by_id(load_quizzes().get('quizzes', []), resource_id)
        if not quiz:
            return None
        pdf_key = 'solutions' if resource_type == 'solution_pdf' else 'questions'
        item = {
            'id': quiz.get('id'),
            'title': quiz.get('title'),
            'url': quiz.get('pdfs', {}).get(pdf_key),
        }
        object_type = 'quiz'
    elif resource_type == 'exercise_solution_pdf':
        exercise = find_by_id(load_all_exercises(), resource_id)
        if not exercise:
            return None
        item = {
            'id': exercise.get('id'),
            'title': exercise.get('title'),
            'url': exercise.get('solution_pdf'),
        }
        object_type = 'exercise'
    else:
        return None

    if not item or not item.get('url'):
        return None
    if resource_type == 'exercise_solution_pdf' and not public_static_exists(item.get('url')):
        return None

    return {
        'id': str(item.get('id')) if item.get('id') is not None else str(resource_id),
        'title': item.get('title'),
        'path': item.get('url'),
        'object_type': object_type,
    }


def store_quiz_start_time(quiz_id):
    quiz_id = str(quiz_id)
    quiz_start_times = session.get('quiz_start_times', {})
    quiz_start_times[quiz_id] = utc_now().isoformat()
    session['quiz_start_times'] = quiz_start_times


def pop_quiz_start_time(quiz_id):
    quiz_id = str(quiz_id)
    quiz_start_times = session.get('quiz_start_times', {})
    start_value = quiz_start_times.pop(quiz_id, None)
    session['quiz_start_times'] = quiz_start_times

    if not start_value:
        return None, None

    try:
        started_at = datetime.fromisoformat(start_value)
    except ValueError:
        return None, None

    duration_seconds = max(0, int((utc_now() - started_at).total_seconds()))
    return started_at, duration_seconds


@app.context_processor
def inject_layout_context():
    # Pages that belong to a section of the menu keep that section marked.
    nav_section = {
        'lesson_viewer': 'topics',
        'exercise_detail': 'homework',
        'exercise_attempt_detail': 'homework',
        'exam_detail': 'exams',
        'exercise_attempt_history': 'progress',
    }.get(request.endpoint, request.endpoint)
    if (request.endpoint or '').startswith('teacher'):
        nav_section = 'teacher'
    return {
        'asset_url': asset_url,
        'nav_items': NAV_ITEMS,
        'nav_section': nav_section,
        'current_course': current_course() if session.get('username') else None,
        'role_labels': ROLE_LABELS,
        'public_static_exists': public_static_exists,
        'format_duration': format_duration,
        'attempt_correction_summary': attempt_correction_summary,
    }


@app.cli.command('init-db')
def init_db_command():
    with app.app_context():
        db.create_all()
        ensure_database_schema()
    database_uri = app.config['SQLALCHEMY_DATABASE_URI']
    if database_uri.startswith('sqlite:///') and database_uri.endswith('web_clases_rocedg.sqlite'):
        database_location = 'instance/web_clases_rocedg.sqlite'
    else:
        database_location = 'configured DATABASE_URL'
    click.echo(f"Database tables created at {database_location}")


@app.cli.command('create-local-account')
@click.option('--username', prompt=True)
@click.password_option(confirmation_prompt=True)
@click.option(
    '--role',
    type=click.Choice([ROLE_STUDENT, ROLE_TEACHER], case_sensitive=False),
    default=ROLE_STUDENT,
    show_default=True,
)
def create_local_account_command(username, password, role):
    """Create or update an account in the local SQLite database."""
    database_uri = app.config['SQLALCHEMY_DATABASE_URI']
    if not database_uri.startswith('sqlite:///'):
        raise click.ClickException("This command is only available for a local SQLite database.")

    error_code = validate_student_credentials(username, password, password)
    if error_code:
        raise click.ClickException(ACCOUNT_ERROR_MESSAGES[error_code])

    with app.app_context():
        user = db.session.scalar(
            db.select(User).where(func.lower(User.username) == username.lower())
        )
        if user is None:
            user = User(
                username=username,
                password_hash=generate_password_hash(password),
                role=role.lower(),
            )
            db.session.add(user)
        else:
            user.username = username
            user.password_hash = generate_password_hash(password)
            user.role = role.lower()
            user.is_active = True
        db.session.commit()

    click.echo(f"{role.lower()} account '{username}' created or updated locally.")


@app.cli.command('regrade-exercise-attempts')
@click.option('--apply', 'apply_changes', is_flag=True, help='Persist changed grading results. Omit for dry run.')
def regrade_exercise_attempts_command(apply_changes):
    with app.app_context():
        db.create_all()
        ensure_database_schema()
        exercises = {
            str(exercise.get('id')): exercise
            for exercise in load_all_exercises()
            if exercise.get('id')
        }
        result = regrade_submitted_attempts(exercises, dry_run=not apply_changes)
    mode = 'applied' if apply_changes else 'dry run'
    click.echo(
        f"Regrade {mode}: checked {result['attempts_checked']} attempts; "
        f"{result['responses_changed']} responses would change."
    )


@app.route('/')
def home():
    course = current_course() if current_username() else '1bach'
    exercises = [
        exercise for exercise in load_exercise_catalogue()['exercises']
        if topic_course(exercise.get('topic')) == course
    ]
    snapshot = get_user_activity_snapshot(current_username(), exercises=exercises)
    weak_topics = sorted(
        (item for item in snapshot['topic_progress'] if item['accuracy'] is not None and item['accuracy'] < 70),
        key=lambda item: item['accuracy'],
    )[:3]
    return render_template(
        'home.html',
        course=course,
        lesson_count=len(course_items(load_lessons()['lessons'], course)),
        exercise_count=len(exercises),
        exam_count=len(build_exams(exercises)),
        mock_exam_count=sum(exam['course'] == course for exam in all_mock_exams()),
        study_state=snapshot['study_state'],
        weak_topics=weak_topics,
    )


@app.route('/course/<course>')
@login_required
def choose_course(course):
    if course not in COURSE_BLOCKS:
        return render_template('errors/404.html'), 404
    session['course'] = course
    # Back to the same section; a topic or an exam belongs to one course only.
    section = request.args.get('section')
    return redirect(url_for(section if section in {'topics', 'homework', 'exams', 'progress'} else 'home'))


@app.route('/settings', methods=['GET', 'POST'])
@login_required
def settings():
    if request.method == 'POST':
        response = redirect(url_for('settings', saved='1'))
        wanted = '1' if request.form.get('exercise_timer') else '0'
        response.set_cookie('exercise_timer', wanted, max_age=365 * 24 * 3600, samesite='Lax')
        return response
    return render_template('user/settings.html', exercise_timer=exercise_timer_wanted())


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        user = authenticate_user(username, password)
        if user:
            session['username'] = username
            session['role'] = user.role
            return redirect(url_for('home'))
        return render_template('login.html', error='Credenciales incorrectas')
    return render_template('login.html')


@app.route('/account/password', methods=['GET', 'POST'])
@login_required
def account_password():
    error = None
    success = None
    if request.method == 'POST':
        current_password = request.form.get('current_password', '')
        new_password = request.form.get('new_password', '')
        repeated_password = request.form.get('repeated_password', '')
        user = authenticate_user(session['username'], current_password)

        if user is None:
            error = 'La contraseña actual no es correcta.'
        elif new_password != repeated_password:
            error = 'Las dos contraseñas nuevas no coinciden.'
        elif len(new_password) < 8:
            error = 'La nueva contraseña debe tener al menos 8 caracteres.'
        elif new_password == current_password:
            error = 'La nueva contraseña debe ser distinta de la actual.'
        else:
            update_password(user, new_password)
            success = 'Contraseña actualizada.'

    return render_template(
        'user/account_password.html',
        error=error,
        success=success,
    )


@app.route('/teacher/accounts')
@teacher_required
def teacher_accounts():
    users = db.session.scalars(
        db.select(User).order_by(User.role, User.username)
    ).all()
    return render_template('teacher/accounts.html', users=users)


@app.route('/teacher')
@teacher_required
def teacher():
    exercises = load_exercise_catalogue().get('exercises', [])
    students = [
        teacher_student_summary(username, exercises)
        for username in list_student_usernames()
    ]
    students.sort(
        key=lambda student: student['latest_activity'] or datetime.min,
        reverse=True,
    )
    return render_template('teacher/dashboard.html', students=students)


@app.route('/teacher/student/<username>')
@teacher_required
def teacher_student(username):
    if username not in list_student_usernames():
        return render_template('errors/404.html'), 404
    exercises = load_exercise_catalogue().get('exercises', [])
    snapshot = get_user_activity_snapshot(username, exercises=exercises)
    attempts = get_student_attempt_history(username)
    return render_template(
        'teacher/student.html',
        username=username,
        snapshot=snapshot,
        attempts=attempts,
        exercise_titles=exercise_titles_by_id(),
        active_exercise_ids=active_exercise_ids(),
    )


@app.route('/teacher/student/<username>/attempt/<int:attempt_id>')
@teacher_required
def teacher_student_attempt(username, attempt_id):
    if username not in list_student_usernames():
        return render_template('errors/404.html'), 404
    try:
        attempt = get_attempt_for_teacher(attempt_id)
    except ExerciseAttemptError:
        return render_template('errors/404.html'), 404
    if attempt.username != username:
        return render_template('errors/404.html'), 404
    exercise = find_by_id(load_all_exercises(), attempt.exercise_id)
    if not exercise:
        return render_template('errors/404.html'), 404
    return render_template(
        'teacher/attempt.html',
        username=username,
        attempt=attempt,
        exercise=exercise,
        fields=response_fields(exercise),
        responses=response_map(attempt),
    )


TEACHER_TOPIC_LABELS = {
    't0': 'T0 · Herramientas',
    't1': 'T1 · Movimiento rectilíneo',
    't2': 'T2 · Movimiento en el plano',
    't3': 'T3',
    't4': 'T4',
    't5': 'T5',
    't6': 'T6',
    't7': 'T7 · Gravitación',
    't8': 'T8 · MAS y ondas',
    't9': 'T9 · Sonido',
    't10': 'T10 · Campo eléctrico y magnético',
    't11': 'T11 · Inducción electromagnética',
    't12': 'T12 · Ondas electromagnéticas',
    't13': 'T13 · Relatividad',
    't14': 'T14 · Física cuántica',
    't15': 'T15 · Física nuclear',
    't16': 'T16 · Óptica',
}


def exercises_by_topic():
    grouped = {}
    for exercise in load_exercise_catalogue().get('exercises', []):
        grouped.setdefault(str(exercise.get('topic')), []).append(exercise)
    return dict(sorted(grouped.items(), key=lambda item: topic_sort_key(item[0])))


@app.route('/teacher/exercises')
@teacher_required
def teacher_exercises():
    grouped = exercises_by_topic()
    topic = request.args.get('topic') or next(iter(grouped), None)
    if topic not in grouped:
        return render_template('errors/404.html'), 404
    return render_template(
        'teacher/exercises.html',
        topics=[(key, TEACHER_TOPIC_LABELS.get(key, key.upper()), len(items)) for key, items in grouped.items()],
        topic=topic,
        exercises=grouped[topic],
    )


@app.route('/teacher/exercises/<exercise_id>')
@teacher_required
def teacher_exercise_solution(exercise_id):
    grouped = exercises_by_topic()
    exercise = find_by_id(load_all_exercises(), exercise_id)
    if not exercise:
        return render_template('errors/404.html'), 404
    mock_exam = mock_exam_of(exercise)
    siblings = mock_exam['exercises'] if mock_exam else grouped.get(str(exercise.get('topic')), [])
    index = next((i for i, item in enumerate(siblings) if item.get('id') == exercise.get('id')), 0)
    return render_template(
        'teacher/exercise_solution.html',
        exercise=exercise,
        fields=response_fields(exercise),
        previous_exercise=siblings[index - 1] if index > 0 else None,
        next_exercise=siblings[index + 1] if index + 1 < len(siblings) else None,
        topic_label=TEACHER_TOPIC_LABELS.get(str(exercise.get('topic')), str(exercise.get('topic')).upper()),
    )


@app.route('/teacher/accounts/create', methods=['POST'])
@teacher_required
def create_teacher_student():
    username = request.form.get('username', '')
    password = request.form.get('password', '')
    repeated_password = request.form.get('repeated_password', '')
    error_code = create_student(username, password, repeated_password)

    if error_code:
        flash(ACCOUNT_ERROR_MESSAGES[error_code], 'danger')
    else:
        flash(
            f'Cuenta creada: {username}. Pásale la contraseña y pídele que la cambie en su primera visita.',
            'success',
        )
    return redirect(url_for('teacher_accounts'))


@app.route('/teacher/accounts/<username>/password', methods=['POST'])
@teacher_required
def reset_teacher_student_password(username):
    error_code = reset_student_password(
        username,
        request.form.get('new_password', ''),
        request.form.get('repeated_password', ''),
    )
    if error_code:
        flash(ACCOUNT_ERROR_MESSAGES[error_code], 'danger')
    else:
        flash(f'Contraseña restablecida para {username}.', 'success')
    return redirect(url_for('teacher_accounts'))


@app.route('/teacher/accounts/<username>/active', methods=['POST'])
@teacher_required
def toggle_teacher_student_active(username):
    user = db.session.scalar(db.select(User).where(User.username == username))
    if user is None:
        error_code = USER_NOT_FOUND
    elif user.role != ROLE_STUDENT:
        error_code = TEACHER_ACCOUNT
    else:
        error_code = set_user_active(username, not user.is_active)

    if error_code:
        flash(ACCOUNT_ERROR_MESSAGES[error_code], 'danger')
    else:
        action = 'reactivada' if user.is_active else 'desactivada'
        flash(f'Cuenta {action}: {username}.', 'success')
    return redirect(url_for('teacher_accounts'))


@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('home'))


@app.route('/topics')
@login_required
def topics():
    course = current_course()
    lessons = {lesson_topic_key(item): item for item in course_items(load_lessons()['lessons'], course)}
    summaries = {}
    for summary in course_items(load_summaries()['summaries'], course):
        summaries.setdefault(summary.get('topic'), []).append(summary)
    record_activity_event(
        current_username(),
        'topics_page_view',
        'page',
        object_id='topics',
        object_title='Apuntes',
    )
    return render_template(
        'user/topics.html',
        course=course,
        blocks=COURSE_BLOCKS[course],
        lessons=lessons,
        summaries=summaries,
    )


@app.route('/lesson/<lesson_id>')
@login_required
def lesson_viewer(lesson_id):
    lessons = load_lessons().get('lessons', [])
    lesson = find_by_id(lessons, lesson_id)
    if not lesson or not lesson.get('url'):
        return render_template('errors/404.html'), 404

    lesson_id = str(lesson.get('id')) if lesson.get('id') is not None else str(lesson_id)
    mark_lesson_opened(current_username(), lesson)
    record_activity_event(
        current_username(),
        'lesson_viewed',
        'lesson',
        object_id=lesson_id,
        object_title=lesson.get('title'),
        metadata={'source': 'lesson_viewer'},
    )

    return render_template(
        'user/lesson_viewer.html',
        lesson=lesson,
        available_lessons=[item for item in lessons if item.get('year') == lesson.get('year')],
        pdf_url=url_for('lesson_pdf_source', lesson_id=lesson_id),
        open_url=url_for(
            'tracked_resource',
            resource_type='lesson_pdf',
            resource_id=lesson_id,
            action='open',
        ),
        download_url=url_for(
            'tracked_resource',
            resource_type='lesson_pdf',
            resource_id=lesson_id,
            action='download',
        ),
        practice_url=(
            url_for('homework', topic=lesson_topic_key(lesson))
            if lesson_topic_key(lesson)
            else url_for('homework')
        ),
    )


@app.route('/lesson/<lesson_id>/pdf-source')
@login_required
def lesson_pdf_source(lesson_id):
    lesson = find_by_id(load_lessons().get('lessons', []), lesson_id)
    if not lesson or not lesson.get('url'):
        return render_template('errors/404.html'), 404

    return send_inline_lesson_pdf(lesson)


@app.route('/homework')
@login_required
def homework():
    exercises = load_exercise_catalogue().get('exercises', [])
    filters = read_filters(request.args)
    course = topic_course(filters['topic']) or current_course()
    session['course'] = course
    attempt_summaries = get_catalogue_attempt_summaries(current_username(), exercises)

    if not any(filters.values()):
        course_exercises = [e for e in exercises if topic_course(e.get('topic')) == course]
        return render_template(
            'user/bank.html',
            course=course,
            blocks=COURSE_BLOCKS[course],
            topics=build_topic_summaries(course_exercises, attempt_summaries),
            exercise_count=len(course_exercises),
            pau_count=sum(is_pau(e) for e in course_exercises),
        )

    topic = filters['topic']
    topic_exercises = [e for e in exercises if e.get('topic') == topic]
    if topic and not topic_exercises:
        return render_template('errors/404.html'), 404
    found = filter_exercises(exercises, attempt_summaries, filters, course)
    return render_template(
        'user/topic_exercises.html',
        course=course,
        topic=topic,
        filters=filters,
        filter_groups=filter_groups(topic_exercises, filters, course) if topic else [],
        exercises=found,
        attempt_summaries=attempt_summaries,
        topic_summary=build_topic_summaries(topic_exercises, attempt_summaries).get(topic),
        lesson=next((item for item in load_lessons()['lessons'] if lesson_topic_key(item) == topic), None),
        summaries=[item for item in load_summaries()['summaries'] if item.get('topic') == topic],
        exercise_type=exercise_type,
    )


@app.route('/exercise/<exercise_id>')
@login_required
def exercise_detail(exercise_id):
    exercise = find_by_id(load_all_exercises(), exercise_id)
    if not exercise:
        return render_template('errors/404.html'), 404

    attempt = latest_started_attempt(current_username(), exercise)
    if attempt:
        return redirect(url_for('exercise_attempt_detail', exercise_id=exercise_id, attempt_id=attempt.id))

    mock_exam = mock_exam_of(exercise)
    return render_template(
        'user/exercise_detail.html',
        exercise=exercise,
        mock_exam=mock_exam,
        nav_section='exams' if mock_exam else 'homework',
        attempt=attempt,
        fields=response_fields(exercise),
        responses=response_map(attempt) if attempt else {},
        field_results={},
        next_exercise=None,
        next_attempt_summary=None,
        attempt_summary=get_catalogue_attempt_summaries(current_username(), [exercise]).get(str(exercise_id)),
        solution_pdf_available=public_static_exists(exercise.get('solution_pdf')),
        exercise_time=exercise_time,
        exercise_type=exercise_type,
    )


@app.route('/exercise/<exercise_id>/start', methods=['POST'])
@login_required
def start_exercise_attempt(exercise_id):
    exercise = find_by_id(load_all_exercises(), exercise_id)
    if not exercise:
        return render_template('errors/404.html'), 404

    attempt, _ = start_or_resume_attempt(current_username(), exercise, timer_enabled=exercise_timer_wanted())
    return redirect(url_for('exercise_attempt_detail', exercise_id=exercise_id, attempt_id=attempt.id))


@app.route('/exercise/<exercise_id>/attempt/<int:attempt_id>')
@login_required
def exercise_attempt_detail(exercise_id, attempt_id):
    exercise = find_by_id(load_all_exercises(), exercise_id)
    if not exercise:
        return render_template('errors/404.html'), 404

    try:
        attempt = get_owned_attempt(current_username(), attempt_id)
    except ExerciseAttemptForbidden:
        return render_template('errors/403.html'), 403
    except ExerciseAttemptError:
        return render_template('errors/404.html'), 404

    if attempt.exercise_id != str(exercise.get('id')):
        return render_template('errors/404.html'), 404

    mark_exercise_worked(current_username(), exercise)

    mock_exam = mock_exam_of(exercise)
    if mock_exam:
        next_exercise = next((e for e in mock_exam['exercises'] if e['number'] > exercise['number']), None)
    else:
        next_exercise = next_exercise_after(exercise, load_exercise_catalogue()['exercises'])

    if attempt.status == 'started':
        next_exercise = None
    next_summary = None
    if next_exercise:
        next_summary = get_catalogue_attempt_summaries(current_username(), [next_exercise]).get(str(next_exercise.get('id')))

    return render_template(
        'user/exercise_detail.html',
        exercise=exercise,
        mock_exam=mock_exam,
        nav_section='exams' if mock_exam else 'homework',
        attempt=attempt,
        fields=response_fields(exercise),
        responses=response_map(attempt),
        field_results=field_map(exercise),
        next_exercise=next_exercise,
        next_attempt_summary=next_summary,
        timer_wanted=exercise_timer_wanted(),
        solution_pdf_available=public_static_exists(exercise.get('solution_pdf')),
        exercise_time=exercise_time,
        exercise_type=exercise_type,
    )


@app.route('/exercise/<exercise_id>/attempt/<int:attempt_id>/draft', methods=['POST'])
@login_required
def save_exercise_draft(exercise_id, attempt_id):
    exercise = find_by_id(load_all_exercises(), exercise_id)
    if not exercise:
        return render_template('errors/404.html'), 404

    try:
        timer_payload = exercise_timer_values(request.form)
        if timer_payload:
            sync_attempt_timer(
                current_username(),
                attempt_id,
                timer_payload['duration_seconds'],
                timer_payload.get('timer_enabled'),
                timer_payload.get('timer_paused'),
            )
        save_draft(current_username(), attempt_id, exercise, exercise_response_values(request.form))
    except ExerciseAttemptForbidden:
        return render_template('errors/403.html'), 403
    except ExerciseAttemptError:
        return render_template('errors/404.html'), 404

    return redirect(url_for('exercise_attempt_detail', exercise_id=exercise_id, attempt_id=attempt_id, saved='1'))


@app.route('/exercise/<exercise_id>/attempt/<int:attempt_id>/submit', methods=['POST'])
@login_required
def submit_exercise_attempt(exercise_id, attempt_id):
    exercise = find_by_id(load_all_exercises(), exercise_id)
    if not exercise:
        return render_template('errors/404.html'), 404

    try:
        values = exercise_response_values(request.form)
        timer_payload = exercise_timer_values(request.form)
        if timer_payload:
            values['_timer'] = timer_payload
        submit_attempt(current_username(), attempt_id, exercise, values)
    except ExerciseAttemptForbidden:
        return render_template('errors/403.html'), 403
    except ExerciseAttemptError:
        return render_template('errors/404.html'), 404

    return redirect(url_for('exercise_attempt_detail', exercise_id=exercise_id, attempt_id=attempt_id, submitted='1'))


@app.route('/exercise/<exercise_id>/attempt/<int:attempt_id>/timer', methods=['POST'])
@login_required
def sync_exercise_attempt_timer(exercise_id, attempt_id):
    exercise = find_by_id(load_all_exercises(), exercise_id)
    if not exercise:
        return jsonify({'ok': False, 'error': 'not_found'}), 404

    try:
        attempt = get_owned_attempt(current_username(), attempt_id)
        if attempt.exercise_id != str(exercise.get('id')):
            return jsonify({'ok': False, 'error': 'not_found'}), 404
        payload = request.get_json(silent=True) or request.form
        sync_attempt_timer(
            current_username(),
            attempt_id,
            payload.get('duration_seconds'),
            payload.get('timer_enabled'),
            payload.get('timer_paused'),
        )
    except ExerciseAttemptForbidden:
        return jsonify({'ok': False, 'error': 'forbidden'}), 403
    except ExerciseAttemptError:
        return jsonify({'ok': False, 'error': 'invalid'}), 400

    return jsonify({'ok': True})


@app.route('/practice/history')
@login_required
def exercise_attempt_history():
    attempts = get_student_attempt_history(current_username())
    return render_template(
        'user/exercise_history.html',
        attempts=attempts,
        exercise_titles=exercise_titles_by_id(),
        exercise_numbers=exercise_numbers_by_id(),
        active_exercise_ids=active_exercise_ids(),
    )


@app.route('/quiz/<quiz_id>')
@login_required
def take_quiz(quiz_id):
    if not QUIZZES_WEB_ENABLED:
        return render_template('errors/404.html'), 404
    try:
        quiz_id_str = str(quiz_id)
        quiz_data = load_quizzes()
        quiz = next((q for q in quiz_data['quizzes'] if str(q.get('id')) == quiz_id_str), None)

        if not quiz:
            return render_template(
                'errors/404.html',
                message=f"Quiz ID {quiz_id} no encontrado"
            ), 404

        required_fields = ['id', 'title', 'question_count', 'correct_answers', 'pdfs']
        for field in required_fields:
            if field not in quiz:
                return render_template(
                    'errors/500.html',
                    error=f"Campo requerido faltante: {field}"
                ), 500

        questions_pdf = quiz['pdfs'].get('questions')
        if questions_pdf and not os.path.exists(os.path.join(BASE_DIR, questions_pdf)):
            return render_template(
                'errors/404.html',
                message='Archivo PDF de preguntas no encontrado'
            ), 404

        store_quiz_start_time(quiz_id_str)
        record_activity_event(
            current_username(),
            'quiz_started',
            'quiz',
            object_id=quiz_id_str,
            object_title=quiz['title'],
        )

        return render_template('user/quiz.html', quiz=quiz)
    except Exception as e:
        print(f"Error en take_quiz: {str(e)}")
        return render_template('errors/500.html', error=str(e)), 500


@app.route('/submit-quiz/<quiz_id>', methods=['POST'])
@login_required
def submit_quiz(quiz_id):
    if not QUIZZES_WEB_ENABLED:
        return render_template('errors/404.html'), 404
    quiz_id_str = str(quiz_id)
    quiz_data = load_quizzes()
    quiz = next((q for q in quiz_data['quizzes'] if str(q.get('id')) == quiz_id_str), None)

    if not quiz:
        return render_template('errors/404.html'), 404

    user_answers = []
    correct_count = 0

    for q_num in range(1, quiz['question_count'] + 1):
        user_answer = request.form.get(f'answer_{q_num}', '')
        correct_answer = quiz['correct_answers'][q_num - 1]
        is_correct = user_answer == correct_answer

        if is_correct:
            correct_count += 1

        user_answers.append({
            'question_num': q_num,
            'user_answer': user_answer,
            'correct_answer': correct_answer,
            'is_correct': is_correct
        })

    score_percentage = (correct_count / quiz['question_count']) * 100
    started_at, duration_seconds = pop_quiz_start_time(quiz_id_str)
    attempt = record_quiz_attempt(
        current_username(),
        quiz_id_str,
        quiz_title=quiz['title'],
        score=round(score_percentage),
        total_questions=quiz['question_count'],
        correct_answers=correct_count,
        percentage=score_percentage,
        started_at=started_at,
        duration_seconds=duration_seconds,
        metadata={'user_answers': user_answers},
    )
    record_activity_event(
        current_username(),
        'quiz_submitted',
        'quiz',
        object_id=quiz_id_str,
        object_title=quiz['title'],
        metadata={
            'attempt_id': attempt.id if attempt else None,
            'correct_answers': correct_count,
            'total_questions': quiz['question_count'],
            'percentage': score_percentage,
        },
        duration_seconds=duration_seconds,
    )

    session['quiz_results'] = {
        'quiz_id': quiz['id'],
        'quiz_title': quiz['title'],
        'user_answers': user_answers,
        'score': score_percentage,
        'correct_count': correct_count,
        'question_count': quiz['question_count'],
        'solutions_pdf': quiz['pdfs']['solutions'],
        'attempt_id': attempt.id if attempt else None
    }

    return redirect(url_for('quiz_results'))


@app.route('/quiz-results')
@login_required
def quiz_results():
    if not QUIZZES_WEB_ENABLED:
        return render_template('errors/404.html'), 404
    if 'quiz_results' not in session:
        return redirect(url_for('homework'))

    return render_template('user/quiz_results.html', results=session['quiz_results'])


@app.route('/resource/<resource_type>/<resource_id>/<action>')
def tracked_resource(resource_type, resource_id, action):
    if action not in {'open', 'download'}:
        return render_template('errors/404.html'), 404

    resource = find_tracked_resource(resource_type, resource_id)
    if not resource:
        return render_template('errors/404.html'), 404

    username = current_username()
    if username:
        record_resource_access(
            username,
            resource_type,
            action,
            resource_id=resource['id'],
            resource_title=resource['title'],
            path=resource['path'],
        )

        if resource_type == 'topic_pdf':
            mark_topic_opened(username, resource['id'], resource['title'])
            event_type = 'topic_view' if action == 'open' else 'resource_download'
        elif resource_type == 'solution_pdf' and action == 'open':
            event_type = 'solution_viewed'
        else:
            event_type = 'resource_open' if action == 'open' else 'resource_download'

        record_activity_event(
            username,
            event_type,
            resource['object_type'],
            object_id=resource['id'],
            object_title=resource['title'],
            metadata={'resource_type': resource_type, 'action': action},
        )

    if resource['path'].lower().endswith('.pdf'):
        return send_tracked_pdf(resource, action)

    return redirect(asset_url(resource['path']))


@app.route('/progress')
@login_required
def progress():
    snapshot = get_user_activity_snapshot(
        current_username(),
        exercises=load_exercise_catalogue().get('exercises', []),
    )
    course = current_course()
    return render_template(
        'user/progress.html',
        snapshot=snapshot,
        course=course,
        topic_progress=[item for item in snapshot['topic_progress'] if topic_course(item['key']) == course],
    )


@app.route('/miscellaneous')
@login_required
def miscellaneous():
    # The summaries now sit next to their lesson; old links still work.
    return redirect(url_for('topics'))


@app.route('/exams')
@login_required
def exams():
    course = current_course()
    exercises = [e for e in load_exercise_catalogue()['exercises'] if topic_course(e.get('topic')) == course]
    attempt_summaries = get_catalogue_attempt_summaries(current_username(), exercises)
    exam_list = build_exams(exercises)
    years = {}
    for exam in exam_list:
        exam['done'] = exam_progress(exam, attempt_summaries)
        years.setdefault(exam['year'], []).append(exam)
    mock_exams = [exam for exam in all_mock_exams() if exam['course'] == course]
    mock_exercises = [exercise for exam in mock_exams for exercise in exam['exercises']]
    mock_summaries = get_catalogue_attempt_summaries(current_username(), mock_exercises)
    for exam in mock_exams:
        exam['done'] = exam_progress(exam, mock_summaries)
        exam['score'] = mock_exam_score(exam, mock_summaries)
    return render_template(
        'user/exams.html',
        course=course,
        years=years,
        loose_years=loose_years(exercises),
        mock_exams=mock_exams,
        exam_pdfs=course_items(load_exams()['exams'], course),
    )


def find_exam(slug):
    exam_list = all_mock_exams() + build_exams(load_exercise_catalogue()['exercises'])
    return next((exam for exam in exam_list if exam['slug'] == slug), None)


@app.route('/exams/<slug>')
@login_required
def exam_detail(slug):
    exam = find_exam(slug)
    if not exam:
        return render_template('errors/404.html'), 404
    attempt_summaries = get_catalogue_attempt_summaries(current_username(), exam['exercises'])
    return render_template(
        'user/exam_detail.html',
        exam=exam,
        rule=exam_rule(exam),
        minutes=exam['minutes'],
        done=exam_progress(exam, attempt_summaries),
        score=mock_exam_score(exam, attempt_summaries) if exam['mock'] else None,
        attempt_summaries=attempt_summaries,
    )


@app.route('/exams/<slug>/print/<document>')
@login_required
def exam_print(slug, document):
    exam = find_exam(slug)
    if not exam or document not in {'exam', 'solutions'}:
        return render_template('errors/404.html'), 404
    return render_template(
        'user/exam_print.html',
        exam=exam,
        rule=exam_rule(exam),
        minutes=exam['minutes'],
        with_solutions=document == 'solutions',
        question_and_answer=question_and_answer,
    )


@app.errorhandler(403)
def forbidden(e):
    return render_template('errors/403.html'), 403


@app.errorhandler(404)
def page_not_found(e):
    return render_template('errors/404.html'), 404


@app.errorhandler(500)
def internal_error(e):
    original = getattr(e, 'original_exception', None) or e
    app.logger.exception('Unhandled error on %s %s', request.method, request.path, exc_info=original)
    return render_template('errors/500.html'), 500


if __name__ == '__main__':
    os.makedirs(content_path('exercises'), exist_ok=True)
    app.run(debug=True)
