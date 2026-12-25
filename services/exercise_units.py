"""Equivalent units that a student can choose for a numeric or vector answer.

The unit of the exercise comes already selected. The student may switch to
another unit of the same group and the grader converts the number, so
"0,5 kN" is as good as "500 N". Number and unit are stored together ("0,5 kN");
a number without a unit means the unit of the exercise.
"""

from decimal import Decimal


# Size of each unit relative to the others in its group.
UNIT_GROUPS = [
    {"mm": "0.001", "cm": "0.01", "m": "1", "km": "1000"},
    {"ms": "0.001", "s": "1", "min": "60", "h": "3600"},
    {"m/s": "3.6", "km/h": "1"},
    {"g": "0.001", "kg": "1"},
    {"N": "1", "kN": "1000"},
    {"J": "1", "kJ": "1000"},
    {"W": "1", "kW": "1000"},
    {"Pa": "1", "kPa": "1000"},
    {"cm²": "0.0001", "m²": "1"},
    {"cm³": "0.000001", "m³": "1"},
    {"°": "1", "rad": "57.29577951308232"},
]

# T0 practises units and conversions, so its units stay printed.
FIXED_UNIT_TOPICS = {"t0"}


def _group_of(unit):
    return next((group for group in UNIT_GROUPS if unit in group), {})


def unit_options_for(exercise, field):
    """Units offered for a field, or an empty list if its unit is just printed."""
    if (
        field.get("type") not in {"numeric", "vector"}
        or field.get("fixed_unit")
        or exercise.get("topic") in FIXED_UNIT_TOPICS
    ):
        return []
    return list(_group_of(field.get("unit")))


def split_value_and_unit(raw_value, unit_options):
    """Split "12,5 m/s" into ("12,5", "m/s"). The unit is "" if there is none."""
    text = str(raw_value or "").strip()
    value, _, last = text.rpartition(" ")
    if value and last in unit_options:
        return value.strip(), last
    return text, ""


def conversion_factor(given_unit, expected_unit):
    """Number that turns a value in `given_unit` into `expected_unit`."""
    if not given_unit or given_unit == expected_unit:
        return Decimal("1")
    group = _group_of(expected_unit)
    return Decimal(group[given_unit]) / Decimal(group[expected_unit])
