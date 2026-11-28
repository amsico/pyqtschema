import pytest

from pyqtschema.widgets import FilepathSchemaWidget, DirectoryPathSchemaWidget


@pytest.mark.parametrize('cls', [FilepathSchemaWidget, DirectoryPathSchemaWidget])
def test_path_init(cls, builder, qtbot):
    schema = {}
    widget = cls(schema, {}, builder)
    widget.show()
    qtbot.addWidget(widget)


# --- FilepathsSchemaWidget (#20) ---

from qtpy.QtWidgets import QFileDialog

from pyqtschema.builder import WidgetBuilder
from pyqtschema.widgets import FilepathsSchemaWidget

FILES_SCHEMA = {"type": "array", "items": {"type": "string", "format": "path"}}


@pytest.fixture
def files_widget(builder, qtbot):
    widget = FilepathsSchemaWidget(FILES_SCHEMA, {}, builder)
    qtbot.addWidget(widget)
    return widget


def test_filepaths_selected_by_ui_widget(qtbot):
    form = WidgetBuilder(FILES_SCHEMA).create_form({"ui:widget": "filepaths"}, ["a", "b"])
    qtbot.addWidget(form)
    assert isinstance(form.widget, FilepathsSchemaWidget)
    assert form.widget.state == ["a", "b"]


def test_filepaths_default_is_generic_array(qtbot):
    form = WidgetBuilder(FILES_SCHEMA).create_form({})
    qtbot.addWidget(form)
    assert not isinstance(form.widget, FilepathsSchemaWidget)


def test_filepaths_browse_adds_many_files_skipping_duplicates(files_widget, monkeypatch):
    files_widget.state = ["/x/a.txt"]
    monkeypatch.setattr(QFileDialog, "getOpenFileNames",
                        staticmethod(lambda *a, **k: (["/x/a.txt", "/x/b.txt", "/x/c.txt", "/x/b.txt"], "")))
    changes = []
    files_widget.on_changed.connect(changes.append)

    files_widget.add_button.click()

    assert files_widget.state == ["/x/a.txt", "/x/b.txt", "/x/c.txt"]
    assert changes == [["/x/a.txt", "/x/b.txt", "/x/c.txt"]]


def test_filepaths_cancelled_dialog_changes_nothing(files_widget, monkeypatch):
    files_widget.state = ["/x/a.txt"]
    monkeypatch.setattr(QFileDialog, "getOpenFileNames", staticmethod(lambda *a, **k: ([], "")))
    changes = []
    files_widget.on_changed.connect(changes.append)

    files_widget.add_button.click()

    assert files_widget.state == ["/x/a.txt"]
    assert changes == []


def test_filepaths_remove_selected_and_clear(files_widget):
    files_widget.state = ["a", "b", "c", "d"]
    files_widget.list_widget.item(1).setSelected(True)
    files_widget.list_widget.item(3).setSelected(True)

    files_widget.remove_button.click()
    assert files_widget.state == ["a", "c"]

    files_widget.clear_button.click()
    assert files_widget.state == []


def test_filepaths_edit_in_place_emits_change(files_widget):
    files_widget.state = ["a"]
    changes = []
    files_widget.on_changed.connect(changes.append)

    files_widget.list_widget.item(0).setText("b")

    assert changes == [["b"]]


def test_filepaths_item_error_marks_widget(files_widget):
    files_widget.state = ["a", "b"]
    files_widget.handle_error((1,), ValueError("too short"))
    assert files_widget.is_marked_invalid()
    assert "b: too short" in files_widget.toolTip()

    files_widget.clear_error()
    assert not files_widget.is_marked_invalid()


def test_filepaths_validation_error_in_form(qtbot):
    schema = {"type": "array", "items": {"type": "string", "minLength": 3}}
    form = WidgetBuilder(schema).create_form({"ui:widget": "filepaths"}, ["abc"])
    qtbot.addWidget(form)
    form.widget.add_paths(["x"])
    assert form.widget.is_marked_invalid()
