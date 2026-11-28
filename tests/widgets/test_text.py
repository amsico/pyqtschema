import pytest

from pyqtschema.widgets import TextSchemaWidget, TextAreaSchemaWidget, PasswordWidget


@pytest.mark.parametrize('cls', [TextSchemaWidget, TextAreaSchemaWidget, PasswordWidget])
def test_text_init(cls, builder, qtbot):
    schema = {}
    widget = cls(schema, {}, builder)
    widget.show()
    qtbot.addWidget(widget)


@pytest.mark.parametrize('cls', [TextSchemaWidget, TextAreaSchemaWidget, PasswordWidget])
def test_text_state_write(cls, builder, qtbot):
    schema = {}
    widget = cls(schema, {}, builder)
    widget.show()
    qtbot.addWidget(widget)

    txt = 'Hello widget'

    widget.state = txt
    if isinstance(widget, TextAreaSchemaWidget):
        assert widget.toPlainText() == txt
    else:
        assert widget.text() == txt


@pytest.mark.parametrize('cls', [TextSchemaWidget, TextAreaSchemaWidget, PasswordWidget])
def test_text_state_read(cls, builder, qtbot):
    schema = {}
    widget = cls(schema, {}, builder)
    widget.show()
    qtbot.addWidget(widget)

    txt = 'Hello widget'

    widget.setText(txt)
    widget.state == txt


@pytest.mark.parametrize('cls', [TextSchemaWidget, PasswordWidget])
def test_text_max_length(cls, builder, qtbot):
    widget = cls({"type": "string", "maxLength": 5}, {}, builder)
    qtbot.addWidget(widget)
    assert widget.maxLength() == 5

    widget.state = "abcdefgh"
    assert widget.state == "abcde"

    widget.clear()
    qtbot.keyClicks(widget, "123456789")
    assert widget.state == "12345"


def test_text_without_max_length_is_unlimited(builder, qtbot):
    widget = TextSchemaWidget({"type": "string"}, {}, builder)
    qtbot.addWidget(widget)
    widget.state = "x" * 1000
    assert widget.state == "x" * 1000


def test_textarea_max_length(builder, qtbot):
    widget = TextAreaSchemaWidget({"type": "string", "maxLength": 5}, {}, builder)
    qtbot.addWidget(widget)
    changes = []
    widget.on_changed.connect(changes.append)

    widget.state = "abcdefgh"
    assert widget.state == "abcde"

    widget.clear()
    qtbot.keyClicks(widget, "123456789")
    assert widget.state == "12345"
    assert all(len(c) <= 5 for c in changes)

    # typing in the middle keeps the existing text, the typed overflow is dropped
    cursor = widget.textCursor()
    cursor.setPosition(2)
    widget.setTextCursor(cursor)
    qtbot.keyClicks(widget, "x")
    assert widget.state == "12345"
