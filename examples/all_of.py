"""``allOf``: the branches are merged into one form.

Every branch (``$ref``, inline schema, nested ``allOf``) is resolved and merged:
``properties``/``required`` are united, bounds take the strictest value,
``enum``/``type`` are intersected and the keys next to ``allOf`` (``title``,
``default``, ...) win.  Validation always uses the original schema - every
branch is enforced, also keywords which cannot be merged into one widget.
"""
import json
import sys
from typing import Dict, List, NamedTuple, Optional

from qtpy.QtWidgets import QApplication, QGridLayout, QGroupBox, QLabel, QScrollArea, QVBoxLayout, QWidget

from pyqtschema import SchemaWidget

DEFINITIONS = {
    "Named": {
        "type": "object",
        "properties": {"name": {"title": "Name", "type": "string", "default": "Alice"}},
        "required": ["name"],
    },
    "Aged": {
        "type": "object",
        "properties": {"age": {"title": "Age", "type": "integer", "minimum": 0, "default": 30}},
        "required": ["age"],
    },
}


class Scenario(NamedTuple):
    title: str
    description: str
    schema: Dict
    data: Optional[Dict] = None


def _schema(properties: Dict) -> Dict:
    return {"type": "object", "definitions": DEFINITIONS, "properties": properties}


SCENARIOS: List[Scenario] = [
    Scenario("Composition",
             "person = allOf [Named, Aged, {email}]: one sub-form with the properties of all branches",
             _schema({"person": {"title": "Person", "allOf": [
                 {"$ref": "#/definitions/Named"},
                 {"$ref": "#/definitions/Aged"},
                 {"properties": {"email": {"title": "E-mail", "type": "string"}}},
             ]}})),
    Scenario("Combined constraints",
             "age = allOf [{minimum: 0, maximum: 150}, {minimum: 18}]: the spinbox goes from 18 to 150",
             _schema({"age": {"title": "Adult age", "allOf": [
                 {"type": "integer", "minimum": 0, "maximum": 150},
                 {"minimum": 18},
             ], "default": 18}})),
    Scenario("Keys next to allOf win",
             "title and default next to allOf replace those of the referenced definition",
             _schema({"aged": {"title": "Aged (own title)", "default": {"age": 99},
                               "allOf": [{"$ref": "#/definitions/Aged"}]}})),
    Scenario("Validation checks every branch",
             "code = allOf [{pattern: ^[A-Z]}, {pattern: [0-9]$}]: two patterns cannot be merged, "
             "but both are validated - try 'abc', 'Abc' and 'Abc1'",
             _schema({"code": {"title": "Code", "type": "string", "allOf": [
                 {"pattern": "^[A-Z]"},
                 {"pattern": "[0-9]$"},
             ]}}),
             {"code": "abc"}),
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
    scroll.setWindowTitle("pyqtschema - allOf")
    scroll.setWidget(content)
    scroll.setWidgetResizable(True)
    scroll.resize(700, 800)
    return scroll


if __name__ == '__main__':
    app = QApplication(sys.argv)
    widget = create_widget()
    widget.show()
    app.exec_()
