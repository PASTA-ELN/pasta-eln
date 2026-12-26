""" NameColumnDelegate module used for the table views """
from PySide6.QtCore import QModelIndex, QPersistentModelIndex, QTimer
from PySide6.QtGui import QRegularExpressionValidator
from PySide6.QtWidgets import QLineEdit, QStyledItemDelegate, QStyleOptionViewItem, QWidget


class NameColumnDelegate(QStyledItemDelegate):
  """
  Delegate for creating the line edit with lookup icon for the iri column in data hierarchy editor tables
  """
  def __init__(self, fixedNames:set[str]):
    """
    Args:
      fixedNames (set): names that cannot be changed: required or inherited from the parent item type
    """
    super().__init__()
    self.fixedNames = fixedNames


  def createEditor(self,
                   parent: QWidget,
                   option: QStyleOptionViewItem,
                   index:  QModelIndex | QPersistentModelIndex) -> QWidget:
    """
    Creates the line edit

    Args:
      parent (QWidget): Parent table view
      option (QStyleOptionViewItem): Style option for the cell represented by index
      index (Union[QModelIndex, QPersistentModelIndex]): Cell index
    Returns:
      QWidget: Editor widget for the selected model item
    """
    if index.data() in self.fixedNames:
      return QWidget(parent)
    editor = QLineEdit(parent)                                               # pylint: disable=qt-local-widget
    editor.setValidator(QRegularExpressionValidator(r'[a-z][a-z0-9]+'))
    return editor


  def setEditorData(self, editor:QWidget, index:QModelIndex | QPersistentModelIndex) -> None:
    """ Fill the line edit with the name and put the cursor at its end, so the name can be edited, not replaced

    Args:
      editor (QWidget): Line edit created by createEditor
      index (Union[QModelIndex, QPersistentModelIndex]): Cell index
    """
    super().setEditorData(editor, index)
    if isinstance(editor, QLineEdit):                       # after Qt's own selectAll when opening the editor
      QTimer.singleShot(0, editor, lambda: editor.end(False))


  def destroyEditor(self, editor:QWidget, index:QModelIndex | QPersistentModelIndex) -> None:
    """ destroy the line editor

    Args:
      editor (QWidget): Parent table view
      index (Union[QModelIndex, QPersistentModelIndex]): Cell index
    """
    if index.row()+1==index.model().rowCount():
      index.model().insertRow(index.model().rowCount())
      index.model().layoutChanged.emit()
    super().destroyEditor(editor, index)
    return
