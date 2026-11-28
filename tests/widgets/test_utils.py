from pyqtschema.widgets.utils import is_concrete_schema


def test_is_concrete_schema():
    assert not is_concrete_schema({'non': 'sense'})
    assert is_concrete_schema({'type': 'string'})


def test_plus_icon_fallback_is_drawn(qtbot, monkeypatch):
    from qtpy.QtGui import QIcon
    from qtpy.QtWidgets import QPushButton
    from pyqtschema.widgets.utils import plus_icon

    monkeypatch.setattr(QIcon, "fromTheme", staticmethod(lambda *a: QIcon()))
    button = QPushButton()
    qtbot.addWidget(button)
    assert not plus_icon(button).isNull()
