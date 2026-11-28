from pyqtschema import WidgetBuilder, WidgetRegistry
from pyqtschema.widgets import ObjectSchemaWidget

from .test_schema_widget import UnitWidget

SCHEMA = {
    "type": "object",
    "definitions": {
        "Named": {"type": "object", "properties": {"name": {"type": "string", "default": "a"}}},
        "Aged": {"type": "object", "properties": {"age": {"type": "integer", "default": 1}}},
    },
    "properties": {
        "person": {"title": "Person", "allOf": [{"$ref": "#/definitions/Named"},
                                                 {"$ref": "#/definitions/Aged"}]},
    },
}


def test_all_of_object_widget(qtbot):
    widget = WidgetBuilder(SCHEMA).create_widget(SCHEMA, {})
    qtbot.addWidget(widget)
    person = widget.widgets["person"]
    assert isinstance(person, ObjectSchemaWidget)
    assert set(person.widgets) == {"name", "age"}
    assert widget.state == {"person": {"name": "a", "age": 1}}
    widget.state = {"person": {"name": "b", "age": 5}}
    assert widget.state == {"person": {"name": "b", "age": 5}}


def test_single_branch_all_of_keeps_registry_ref(qtbot):
    schema = {"type": "object", "definitions": {"Unit": {"type": "object", "properties": {"value": {"type": "number"}}}},
              "properties": {"u": {"allOf": [{"$ref": "#/definitions/Unit"}]}}}
    registry = WidgetRegistry()
    registry.register("unit", UnitWidget, ref="Unit")
    widget = WidgetBuilder(schema, registry=registry).create_widget(schema, {})
    qtbot.addWidget(widget)
    assert isinstance(widget.widgets["u"], UnitWidget)
