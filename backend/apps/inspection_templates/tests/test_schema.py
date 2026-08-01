import pytest

from apps.inspection_templates.schema import validate_template_schema
from shared.exceptions import ValidationError

VALID = {
    "sections": [
        {
            "key": "roof_condition",
            "title": "Roof Condition",
            "fields": [
                {"key": "missing_shingles", "type": "boolean", "label": "Missing shingles", "required": True},
                {
                    "key": "damage_severity",
                    "type": "select",
                    "label": "Damage severity",
                    "options": ["Minor", "Moderate", "Severe"],
                    "visible_when": {"field": "missing_shingles", "equals": True},
                },
            ],
        }
    ]
}


def test_valid_schema_passes():
    validate_template_schema(VALID)  # should not raise


def test_empty_sections_rejected():
    with pytest.raises(ValidationError):
        validate_template_schema({"sections": []})


def test_choice_field_requires_options():
    schema = {
        "sections": [
            {"key": "s", "title": "S", "fields": [
                {"key": "sev", "type": "select", "label": "Severity"}
            ]}
        ]
    }
    with pytest.raises(ValidationError):
        validate_template_schema(schema)


def test_visible_when_unknown_field_rejected():
    schema = {
        "sections": [
            {"key": "s", "title": "S", "fields": [
                {"key": "a", "type": "boolean", "label": "A",
                 "visible_when": {"field": "nope", "equals": True}}
            ]}
        ]
    }
    with pytest.raises(ValidationError):
        validate_template_schema(schema)


def test_duplicate_field_keys_rejected():
    schema = {
        "sections": [
            {"key": "s", "title": "S", "fields": [
                {"key": "dup", "type": "text", "label": "One"},
                {"key": "dup", "type": "text", "label": "Two"},
            ]}
        ]
    }
    with pytest.raises(ValidationError):
        validate_template_schema(schema)


def test_measurement_requires_unit():
    schema = {
        "sections": [
            {"key": "s", "title": "S", "fields": [
                {"key": "depth", "type": "measurement", "label": "Depth"}
            ]}
        ]
    }
    with pytest.raises(ValidationError):
        validate_template_schema(schema)
