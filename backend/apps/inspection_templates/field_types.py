"""Template field-type registry.

The template engine is schema-driven: a template version stores JSON describing
sections and fields, and this registry defines which field types exist and what
each one means. Adding a field type is a code change here plus rendering support —
never a change to the core inspection model.
"""
from __future__ import annotations

TEXT = "text"
LONG_TEXT = "long_text"
BOOLEAN = "boolean"
PASS_FAIL = "pass_fail"
SELECT = "select"
MULTI_SELECT = "multi_select"
NUMBER = "number"
MEASUREMENT = "measurement"
DATE = "date"
SIGNATURE = "signature"
PHOTO = "photo"
REPEATING_GROUP = "repeating_group"

FIELD_TYPES: set[str] = {
    TEXT,
    LONG_TEXT,
    BOOLEAN,
    PASS_FAIL,
    SELECT,
    MULTI_SELECT,
    NUMBER,
    MEASUREMENT,
    DATE,
    SIGNATURE,
    PHOTO,
    REPEATING_GROUP,
}

# Field types whose answer is one of a fixed option list.
CHOICE_TYPES: set[str] = {SELECT, MULTI_SELECT}

# The value_type stored on each InspectionResponse, by field type. Used by the
# inspections domain to type-check submitted answers.
VALUE_TYPE_BY_FIELD: dict[str, str] = {
    TEXT: "string",
    LONG_TEXT: "string",
    BOOLEAN: "boolean",
    PASS_FAIL: "string",
    SELECT: "string",
    MULTI_SELECT: "array",
    NUMBER: "number",
    MEASUREMENT: "number",
    DATE: "string",
    SIGNATURE: "string",
    PHOTO: "array",
    REPEATING_GROUP: "array",
}
