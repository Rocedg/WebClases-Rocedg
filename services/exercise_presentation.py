"""Small presentation layer; canonical source is plain text, never HTML."""

import re

from markupsafe import Markup, escape


def exercise_number(exercise):
    """Explicit `number` of an exercise record, else the numeric suffix of its ID."""
    if isinstance(exercise, dict):
        if exercise.get('number') is not None:
            return int(exercise['number'])
        exercise = exercise.get('id')
    match = re.search(r"_(\d+)$", str(exercise))
    return int(match.group(1)) if match else None


def render_exercise_source(source):
    # Keep multiline TeX together before interpreting paragraph/part boundaries.
    source = re.sub(r"\\\[.*?\\\]|\\\(.*?\\\)",
                    lambda match: match.group().replace("\n", " "), str(source), flags=re.S)
    sections = re.split(r"\n\s*\n|(?m:^(?=\([a-z]\)))", source)
    html = []
    in_list = False
    for section in sections:
        section = section.strip()
        if not section:
            continue
        part = re.match(r"\(([a-z])\)\s*(.*)", section, re.S)
        if part:
            if not in_list:
                html.append(Markup('<ol class="exercise-parts" type="a">'))
                in_list = True
            html.append(Markup('<li value="{}" data-part="{}">{}</li>').format(
                ord(part[1]) - ord('a') + 1, part[1], escape(part[2])))
        else:
            if in_list:
                html.append(Markup('</ol>'))
                in_list = False
            html.append(Markup('<p>{}</p>').format(escape(section)))
    if in_list:
        html.append(Markup('</ol>'))
    return Markup('').join(html)


def group_fields_by_part(fields):
    """Answer fields together by part of the statement: [{'part': 'a', 'fields': [...]}]."""
    groups = []
    for field in fields:
        part = field.get('part')
        if not groups or groups[-1]['part'] != part:
            groups.append({'part': part, 'fields': []})
        groups[-1]['fields'].append(field)
    return groups


def response_help(field):
    """Lines shown by the (i) of a written answer: how to write it, with an example."""
    kinds = (field['type'], field.get('response_kind'))
    if 'single_choice' in kinds:
        return []
    if 'vector' in kinds:
        lines = ['Escribe las componentes en orden, separadas por punto y coma.', 'Ejemplo: (1,5; -2)']
    elif 'function' in kinds:
        variable = field.get('variable') or 't'
        lines = ['Usa * para multiplicar y ^ para las potencias.', f'Ejemplo: 2*{variable}^2 + 1']
    elif field['type'] == 'numeric':
        lines = ['Escribe solo el número, con coma o con punto. También vale una fracción, como 2/3.',
                 'Para potencias de diez usa la e: 1,5e8 es 1,5·10⁸.']
    elif field['type'] == 'unit_expression':
        lines = ['Usa *, / y exponentes. Si se piden unidades básicas, escribe kg, m y s.',
                 'Ejemplo: kg*m/s^2']
    elif field['type'] == 'short_text':
        lines = ['Escribe únicamente la palabra o el término que se pide.']
    else:
        return []
    if field.get('unit_options'):
        lines.append('Puedes cambiar la unidad en la lista y escribir el número en esa unidad.')
    return lines


def _format_number(value):
    """Spanish decimal comma, at most four significant figures, no trailing zeros."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return str(value)
    text = f"{value:.4g}"
    if "e" in text:
        mantissa, exponent = text.split("e")
        text = f"{mantissa}·10^{int(exponent)}"
    return text.replace(".", ",")


def expected_answer_text(field):
    """Plain-text expected answer of a response field, for the teacher's solution view."""
    field_type = field.get("type")
    unit = f" {field['unit']}" if field.get("unit") else ""
    if field_type == "numeric" and "expected_value" in field:
        text = _format_number(field["expected_value"]) + unit
        if field.get("tolerance") is not None:
            text += f" (tolerancia ±{_format_number(field['tolerance'])})"
        return text
    if field_type == "vector" and field.get("expected_components") is not None:
        components = "; ".join(_format_number(c) for c in field["expected_components"])
        return f"({components}){unit}"
    if field_type == "function" and field.get("canonical_expression"):
        variable = field.get("variable")
        text = field["canonical_expression"] + unit
        if variable:
            text = f"f({variable}) = {text}"
        if field.get("domain"):
            text += f", con {field['domain']}"
        return text
    if field_type == "single_choice" and field.get("correct_option_id"):
        for option in field.get("options") or []:
            if option.get("id") == field["correct_option_id"]:
                return option.get("label") or option["id"]
        return str(field["correct_option_id"])
    if field.get("accepted_forms"):
        return " · ".join(str(form) for form in field["accepted_forms"])
    return "Sin respuesta esperada registrada"
