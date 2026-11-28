"""``$ref``: local references are JSON pointers into the root schema.

Not only ``#/definitions/<name>``/``#/$defs/<name>`` are supported, but any
pointer: ``#/properties/files/items`` reuses the item-schema of an array,
``#/properties/contact/anyOf/0`` one branch of an ``anyOf``.  Keys next to
``$ref`` (``title``, ``default``, ...) win; ``~1``/``~0`` escape ``/``/``~``
in names.  Validation resolves the same references.
"""
import json
import sys
from typing import Dict, List, NamedTuple, Optional

from qtpy.QtWidgets import QApplication, QGridLayout, QGroupBox, QLabel, QScrollArea, QVBoxLayout, QWidget

from pyqtschema import SchemaWidget

FILE = {
    "title": "File",
    "type": "object",
    "properties": {
        "path": {"title": "Path", "type": "string", "default": "data.csv"},
        "size": {"title": "Size [kB]", "type": "integer", "minimum": 0, "default": 0},
    },
    "required": ["path"],
}


class Scenario(NamedTuple):
    title: str
    description: str
    schema: Dict
    data: Optional[Dict] = None


SCENARIOS: List[Scenario] = [
    Scenario("Reuse an array item-schema",
             "backup = {$ref: #/properties/files/items}: the same sub-form as an entry of 'files', "
             "with its own title next to $ref",
             {"type": "object", "properties": {
                 "files": {"title": "Files", "type": "array", "items": FILE},
                 "backup": {"$ref": "#/properties/files/items", "title": "Backup file"},
             }},
             {"files": [{"path": "a.csv", "size": 12}], "backup": {"path": "backup.csv", "size": 3}}),
    Scenario("Reference into an anyOf",
             "contact is a phone or an e-mail; fallback = {$ref: #/properties/contact/anyOf/1} is always an e-mail",
             {"type": "object", "properties": {
                 "contact": {"title": "Contact", "anyOf": [
                     {"title": "Phone", "type": "object",
                      "properties": {"phone": {"title": "Phone", "type": "string", "pattern": "^[0-9 +]+$"}},
                      "required": ["phone"], "additionalProperties": False},
                     {"title": "E-mail", "type": "object",
                      "properties": {"email": {"title": "E-mail", "type": "string", "default": "me@example.com"}},
                      "required": ["email"], "additionalProperties": False},
                 ]},
                 "fallback": {"$ref": "#/properties/contact/anyOf/1", "title": "Fallback"},
             }},
             {"contact": {"email": "info@example.com"}}),
    Scenario("Escaped names and chained references",
             "unit = {$ref: #/$defs/SI~1unit} (definition 'SI/unit'); length = {$ref: #/$defs/Length}, "
             "which itself points to #/properties/width",
             {"type": "object",
              "$defs": {
                  "SI/unit": {"title": "Unit", "enum": ["m", "cm", "mm"]},
                  "Length": {"$ref": "#/properties/width"},
              },
              "properties": {
                  "width": {"title": "Width", "type": "number", "minimum": 0, "default": 1.5},
                  "length": {"$ref": "#/$defs/Length", "title": "Length"},
                  "unit": {"$ref": "#/$defs/SI~1unit"},
              }}),
]


def create_scenario(scenario: Scenario) -> QGroupBox:
    box = QGroupBox(scenario.title)
    layout = QGridLayout(box)

    description = QLabel(scenario.description)
    description.setWordWrap(True)
    form = SchemaWidget(scenario.schema, scenario.data)
    state = QLabel()
    state.setWordWrap(True)

    def show_state(value):
        state.setText(f"state = {json.dumps(value)}  -  valid: {form.is_valid()}")

    form.on_changed.connect(show_state)
    show_state(form.state)

    layout.addWidget(description, 0, 0)
    layout.addWidget(form, 1, 0)
    layout.addWidget(state, 2, 0)
    return box


def create_widget() -> QWidget:
    content = QWidget()
    layout = QVBoxLayout(content)
    for scenario in SCENARIOS:
        layout.addWidget(create_scenario(scenario))

    scroll = QScrollArea()
    scroll.setWindowTitle("pyqtschema - deep $ref")
    scroll.setWidget(content)
    scroll.setWidgetResizable(True)
    scroll.resize(700, 900)
    return scroll


if __name__ == '__main__':
    app = QApplication(sys.argv)
    widget = create_widget()
    widget.show()
    app.exec_()
