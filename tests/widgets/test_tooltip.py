"""The schema's ``description`` is the tooltip of every widget (#3)."""
import pytest
from qtpy.QtWidgets import QLabel

from pyqtschema import SchemaWidget


class Error:
    message = "something is wrong"


FIELDS = {
    "text": {"type": "string"},
    "area": {"type": "string", "format": "textarea"},
    "password": {"type": "string", "format": "password"},
    "path": {"type": "string", "format": "path"},
    "dir": {"type": "string", "format": "dirpath"},
    "color": {"type": "string", "format": "color"},
    "integer": {"type": "integer"},
    "range": {"type": "integer", "minimum": 0, "maximum": 10},
    "number": {"type": "number"},
    "flag": {"type": "boolean"},
    "choice": {"enum": ["a", "b"]},
    "labelled": {"oneOf": [{"const": 1, "title": "One"}, {"const": 2, "title": "Two"}]},
    "items": {"type": "array", "items": {"type": "string"}},
    "files": {"type": "array", "items": {"type": "string"}},
    "any": {},
    "mapping": {"type": "object"},
    "nested": {"type": "object", "properties": {"x": {"type": "integer"}}},
    "either": {"anyOf": [{"type": "integer"}, {"type": "string"}]},
    "optional": {"type": ["integer", "null"]},
    "null": {"type": "null"},
}
UI = {"range": {"ui:widget": "range"}, "files": {"ui:widget": "filepaths"}}


def _schema():
    return {"type": "object", "properties": {
        name: dict(sub, description=f"help for {name}") for name, sub in FIELDS.items()}}


def make(qtbot, schema, ui_schema=None) -> SchemaWidget:
    widget = SchemaWidget(schema, ui_schema=ui_schema, validate=False)
    qtbot.addWidget(widget)
    return widget


@pytest.mark.parametrize("name", sorted(FIELDS))
def test_every_widget_shows_the_description(qtbot, name):
    widget = make(qtbot, _schema(), UI)
    assert widget.widget.widgets[name].toolTip() == f"help for {name}"


def test_label_shows_the_description(qtbot):
    widget = make(qtbot, _schema(), UI)
    labels = {lbl.text(): lbl.toolTip() for lbl in widget.widget.findChildren(QLabel)}
    assert labels["text"] == "help for text"


def test_nullable_boolean_keeps_the_hint(qtbot):
    schema = {"type": "object", "properties": {
        "flag": {"type": ["boolean", "null"], "description": "help"}}}
    widget = make(qtbot, schema)
    tip = widget.widget.widgets["flag"].toolTip()
    assert tip.startswith("help\n") and "None" in tip


def test_error_is_shown_with_the_description_and_restored(qtbot):
    widget = make(qtbot, _schema(), UI)
    text = widget.widget.widgets["text"]
    text.handle_error((), Error())
    assert text.toolTip() == "something is wrong\n\nhelp for text"
    text.clear_error()
    assert text.toolTip() == "help for text"


def test_ui_tooltip_replaces_the_description(qtbot):
    widget = make(qtbot, _schema(), {"text": {"ui:tooltip": "custom"}})
    assert widget.widget.widgets["text"].toolTip() == "custom"


def test_no_description_no_tooltip(qtbot):
    widget = make(qtbot, {"type": "object", "properties": {"text": {"type": "string"}}})
    assert widget.widget.widgets["text"].toolTip() == ""
