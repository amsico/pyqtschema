"""Widgets for deep ``$ref`` s (``#/properties/files/items``) - not only ``#/definitions/<name>``."""
from pyqtschema.builder import WidgetBuilder
from pyqtschema.widgets.any_of import AnyOfSchemaWidget

FILE = {"title": "File", "type": "object",
        "properties": {"name": {"type": "string", "default": "a.txt"}, "size": {"type": "integer", "default": 0}}}

SCHEMA = {
    "type": "object",
    "properties": {
        "files": {"type": "array", "items": FILE},
        "latest": {"$ref": "#/properties/files/items", "title": "Latest file"},
        "source": {"title": "Source", "anyOf": [
            {"$ref": "#/properties/files/items"},
            {"$ref": "#/$defs/Url"},
        ]},
    },
    "$defs": {"Url": {"title": "URL", "type": "object", "properties": {"url": {"type": "string"}},
                      "required": ["url"], "additionalProperties": False}},
}


def test_form_with_deep_ref(qtbot):
    builder = WidgetBuilder(SCHEMA)
    form = builder.create_form({})
    qtbot.addWidget(form)

    assert form.state["latest"] == {"name": "a.txt", "size": 0}
    form.state = {"files": [], "latest": {"name": "b.txt", "size": 5}, "source": {"url": "http://x"}}
    assert form.state["latest"] == {"name": "b.txt", "size": 5}


def test_any_of_with_deep_ref(qtbot):
    builder = WidgetBuilder(SCHEMA)
    widget = AnyOfSchemaWidget(SCHEMA["properties"]["source"], {}, builder)
    qtbot.addWidget(widget)

    # combo-labels: title of the referenced schema, not the last pointer segment ("items")
    labels = [widget.select_combo.itemText(i) for i in range(widget.select_combo.count())]
    assert labels == ["File", "URL"]

    widget.state = {"url": "http://example.com"}
    assert widget.select_combo.currentIndex() == 1
    assert widget.state == {"url": "http://example.com"}

    widget.state = {"name": "c.txt", "size": 7}
    assert widget.select_combo.currentIndex() == 0
    assert widget.state == {"name": "c.txt", "size": 7}
