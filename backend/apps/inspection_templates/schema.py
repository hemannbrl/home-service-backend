"""Validation for template version schemas.

A schema is::

    {
      "sections": [
        {
          "key": "roof_condition",
          "title": "Roof Condition",
          "repeatable": false,
          "fields": [
            {"key": "missing_shingles", "type": "boolean", "label": "...", "required": true},
            {"key": "severity", "type": "select", "label": "...",
             "options": ["Minor", "Moderate", "Severe"],
             "visible_when": {"field": "missing_shingles", "equals": true}}
          ]
        }
      ]
    }

Validation guarantees a published version can be rendered and answered safely:
unique keys, known field types, options present for choice fields, and
``visible_when`` referencing a real field.
"""
from __future__ import annotations

import re

from shared.exceptions import ValidationError

from .field_types import CHOICE_TYPES, FIELD_TYPES, MEASUREMENT, REPEATING_GROUP

_KEY_RE = re.compile(r"^[a-z][a-z0-9_]{0,63}$")


def _validate_key(key, where: str, seen: set[str]):
    if not isinstance(key, str) or not _KEY_RE.match(key):
        raise ValidationError(
            f"{where}: key must be snake_case starting with a letter, got {key!r}."
        )
    if key in seen:
        raise ValidationError(f"{where}: duplicate key {key!r}.")
    seen.add(key)


def _validate_field(field, where: str, field_keys: set[str], known_keys: set[str]):
    if not isinstance(field, dict):
        raise ValidationError(f"{where}: each field must be an object.")

    key = field.get("key")
    _validate_key(key, where, field_keys)
    known_keys.add(key)

    ftype = field.get("type")
    if ftype not in FIELD_TYPES:
        raise ValidationError(f"{where}.{key}: unknown field type {ftype!r}.")

    if not field.get("label"):
        raise ValidationError(f"{where}.{key}: label is required.")

    if "required" in field and not isinstance(field["required"], bool):
        raise ValidationError(f"{where}.{key}: 'required' must be a boolean.")

    if ftype in CHOICE_TYPES:
        options = field.get("options")
        if not isinstance(options, list) or not options:
            raise ValidationError(f"{where}.{key}: choice fields need a non-empty 'options' list.")
        if len(set(options)) != len(options):
            raise ValidationError(f"{where}.{key}: 'options' must be unique.")

    if ftype == MEASUREMENT and not field.get("unit"):
        raise ValidationError(f"{where}.{key}: measurement fields need a 'unit'.")

    if ftype == REPEATING_GROUP:
        sub_fields = field.get("fields")
        if not isinstance(sub_fields, list) or not sub_fields:
            raise ValidationError(f"{where}.{key}: repeating_group needs nested 'fields'.")
        sub_seen: set[str] = set()
        for sub in sub_fields:
            _validate_field(sub, f"{where}.{key}", sub_seen, known_keys)

    _validate_visible_when(field, where, key, known_keys)


def _validate_visible_when(field, where: str, key: str, known_keys: set[str]):
    rule = field.get("visible_when")
    if rule is None:
        return
    if not isinstance(rule, dict) or "field" not in rule or "equals" not in rule:
        raise ValidationError(
            f"{where}.{key}: 'visible_when' must be {{'field': <key>, 'equals': <value>}}."
        )
    if rule["field"] == key:
        raise ValidationError(f"{where}.{key}: 'visible_when' cannot reference itself.")
    if rule["field"] not in known_keys:
        raise ValidationError(
            f"{where}.{key}: 'visible_when' references unknown field {rule['field']!r}. "
            "Referenced fields must appear earlier in the schema."
        )


def validate_template_schema(schema) -> None:
    """Raise ValidationError if the schema is not renderable/answerable."""
    if not isinstance(schema, dict):
        raise ValidationError("Schema must be an object.")

    sections = schema.get("sections")
    if not isinstance(sections, list) or not sections:
        raise ValidationError("Schema must contain a non-empty 'sections' list.")

    section_keys: set[str] = set()
    field_keys: set[str] = set()
    known_keys: set[str] = set()

    for section in sections:
        if not isinstance(section, dict):
            raise ValidationError("Each section must be an object.")
        _validate_key(section.get("key"), "section", section_keys)
        if not section.get("title"):
            raise ValidationError(f"section {section.get('key')!r}: title is required.")

        fields = section.get("fields")
        if not isinstance(fields, list) or not fields:
            raise ValidationError(f"section {section['key']!r}: needs a non-empty 'fields' list.")

        for field in fields:
            _validate_field(field, f"section {section['key']}", field_keys, known_keys)


def iter_fields(schema) -> list[dict]:
    """Flatten all top-level fields across sections (excludes nested group fields)."""
    result: list[dict] = []
    for section in schema.get("sections", []):
        result.extend(section.get("fields", []))
    return result
