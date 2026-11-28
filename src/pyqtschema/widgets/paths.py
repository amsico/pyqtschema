from typing import TYPE_CHECKING, List, Tuple

from qtpy.QtCore import Qt
from qtpy.QtWidgets import (
    QAbstractItemView,
    QFileDialog,
    QHBoxLayout,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from pyqtschema.widgets.base import SchemaWidgetMixin, state_property

if TYPE_CHECKING:  # pragma: no cover
    from pyqtschema.builder import WidgetBuilder


class FilepathSchemaWidget(SchemaWidgetMixin, QWidget):

    def __init__(self, schema: dict, ui_schema: dict, widget_builder: 'WidgetBuilder', **kwargs):
        super().__init__(schema, ui_schema, widget_builder, **kwargs)

        layout = QHBoxLayout()
        self.setLayout(layout)

        self.path_widget = QLineEdit()
        self.button_widget = QPushButton("Browse")
        layout.addWidget(self.path_widget)
        layout.addWidget(self.button_widget)

        self.button_widget.clicked.connect(self._on_clicked)
        self.path_widget.textChanged.connect(self.on_changed.emit)

    def _on_clicked(self, flag):
        path, filter = QFileDialog.getOpenFileName()
        self.path_widget.setText(path)

    @state_property
    def state(self) -> str:
        return self.path_widget.text()

    @state.setter
    def state(self, state: str):
        self.path_widget.setText(state)


class DirectoryPathSchemaWidget(FilepathSchemaWidget):
    def _on_clicked(self, flag):
        path = QFileDialog.getExistingDirectory()
        self.path_widget.setText(path)


class FilepathsSchemaWidget(SchemaWidgetMixin, QWidget):
    """A list of file paths (an array of strings), filled with a multi-selection file dialog.

    Selected via ``"ui:widget": "filepaths"`` on an array node.  Adding a large
    number of files with the generic array widget means one row (and one dialog)
    per file; here one dialog adds any number of files.  Entries are editable
    in place (double click), selected entries can be removed.
    """

    def __init__(self, schema: dict, ui_schema: dict, widget_builder: 'WidgetBuilder', **kwargs):
        super().__init__(schema, ui_schema, widget_builder, **kwargs)

        layout = QHBoxLayout()
        self.setLayout(layout)

        self.list_widget = QListWidget()
        self.list_widget.setSelectionMode(QAbstractItemView.ExtendedSelection)

        self.add_button = QPushButton("Browse")
        self.remove_button = QPushButton("Remove")
        self.clear_button = QPushButton("Clear")

        buttons = QVBoxLayout()
        buttons.addWidget(self.add_button)
        buttons.addWidget(self.remove_button)
        buttons.addWidget(self.clear_button)
        buttons.addStretch(1)

        layout.addWidget(self.list_widget)
        layout.addLayout(buttons)

        self.add_button.clicked.connect(self._on_add_clicked)
        self.remove_button.clicked.connect(self._on_remove_clicked)
        self.clear_button.clicked.connect(self._on_clear_clicked)
        self.list_widget.itemChanged.connect(lambda _: self.on_changed.emit(self.state))

    def _on_add_clicked(self, flag=False):
        paths, _filter = QFileDialog.getOpenFileNames()
        self.add_paths(paths)

    def _on_remove_clicked(self, flag=False):
        rows = sorted((self.list_widget.row(item) for item in self.list_widget.selectedItems()), reverse=True)
        if not rows:
            return
        for row in rows:
            self.list_widget.takeItem(row)
        self.on_changed.emit(self.state)

    def _on_clear_clicked(self, flag=False):
        if self.list_widget.count():
            self.list_widget.clear()
            self.on_changed.emit(self.state)

    def add_paths(self, paths: List[str]):
        """Append ``paths``; paths already in the list are skipped."""
        existing = set(self.state)
        new = []
        for p in paths:
            if p and p not in existing:
                existing.add(p)
                new.append(p)
        if not new:
            return
        self._append_items(new)
        self.on_changed.emit(self.state)

    def _append_items(self, paths: List[str]):
        self.list_widget.blockSignals(True)
        try:
            for path in paths:
                item = QListWidgetItem(path)
                item.setFlags(item.flags() | Qt.ItemIsEditable)
                self.list_widget.addItem(item)
        finally:
            self.list_widget.blockSignals(False)

    def handle_error(self, path: Tuple, err: Exception):
        """Errors of single entries (``path == (index,)``) mark the whole list; the entry is named in the tooltip."""
        if path and isinstance(path[0], int) and 0 <= path[0] < self.list_widget.count():
            text = self.list_widget.item(path[0]).text()
            message = getattr(err, "message", str(err))
            err = ValueError(f"{text}: {message}")
        self._set_valid_state(err)

    @state_property
    def state(self) -> List[str]:
        return [self.list_widget.item(i).text() for i in range(self.list_widget.count())]

    @state.setter
    def state(self, state: List[str]):
        self.list_widget.clear()
        self._append_items([str(p) for p in state])
        self.on_changed.emit(self.state)
