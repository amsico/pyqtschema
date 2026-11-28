from qtpy.QtGui import QTextCursor
from qtpy.QtWidgets import QLineEdit, QTextEdit

from .base import SchemaWidgetMixin, state_property


class TextSchemaWidget(SchemaWidgetMixin, QLineEdit):
    """ """

    def configure(self):
        max_length = self.schema.get("maxLength")
        if max_length is not None:
            self.setMaxLength(int(max_length))
        self.textChanged.connect(self.on_changed.emit)

    @state_property
    def state(self) -> str:
        return str(self.text())

    @state.setter
    def state(self, state: str):
        self.setText(state)


class TextAreaSchemaWidget(SchemaWidgetMixin, QTextEdit):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

    @state_property
    def state(self) -> str:
        return str(self.toPlainText())

    @state.setter
    def state(self, state: str):
        self.setPlainText(state)

    def configure(self):
        self.textChanged.connect(self._on_text_changed)

    def _on_text_changed(self):
        if self._truncate_to_max_length():
            return  # removing the overflow emits textChanged again
        self.on_changed.emit(self.state)

    def _truncate_to_max_length(self) -> bool:
        """ QTextEdit has no maxLength: remove the overflow just before the cursor (the typed/pasted text),
        or from the end if the text was set programmatically (cursor at the start) """
        max_length = self.schema.get("maxLength")
        overflow = len(self.toPlainText()) - int(max_length) if max_length is not None else 0
        if overflow <= 0:
            return False
        cursor = self.textCursor()
        position = cursor.position()
        start = position - overflow if position >= overflow else len(self.toPlainText()) - overflow
        cursor.setPosition(start)
        cursor.setPosition(start + overflow, QTextCursor.MoveMode.KeepAnchor)
        cursor.removeSelectedText()
        return True


class PasswordWidget(TextSchemaWidget):

    def configure(self):
        super().configure()

        self.setEchoMode(QLineEdit.EchoMode.Password)
