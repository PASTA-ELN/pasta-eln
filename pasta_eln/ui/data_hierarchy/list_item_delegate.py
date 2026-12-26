""" ListItemDelegate module used for the table views """
from PySide6.QtCore import QAbstractItemModel, QModelIndex, QPersistentModelIndex, Qt
from PySide6.QtWidgets import QComboBox, QStyledItemDelegate, QStyleOptionViewItem, QWidget


class ListItemDelegate(QStyledItemDelegate):
  """
  Delegate for creating the line edit with lookup icon for the iri column in data hierarchy editor tables
  """
  def __init__(self, docTypesLabels:list[tuple[str,str]]):
    """
    Args:
      docTypesLabels (list[tuple[str, str]]): document-type labels shown by the delegate
    """
    super().__init__()
    self.docTypesLabels = docTypesLabels
    self.comboBox:QComboBox | None = None

  def createEditor(self,
                   parent: QWidget,
                   option: QStyleOptionViewItem,
                   index:  QModelIndex | QPersistentModelIndex) -> QWidget:
    """
    Disable the editor for the whole column by simply returning None
    Args:
      parent (QWidget): Parent table view
      option (QStyleOptionViewItem): Style option for the cell represented by index
      index (Union[QModelIndex, QPersistentModelIndex]): Cell index

    Returns:
      QWidget: Editor widget for the selected model item
    """
    # skip last row
    indexName = index.model().index(index.row(), 0)
    if not indexName.data():
      return None                                                                 # type: ignore[return-value]
    self.comboBox = QComboBox(parent)
    _ = [self.comboBox.addItem(text, data) for (data, text) in [('','')]+self.docTypesLabels]
    return self.comboBox

  def setEditorData(self,
                    editor: QWidget,
                    index: QModelIndex | QPersistentModelIndex) -> None:
    """
    Set the data in the editor

    Args:
      editor (QWidget): widget to set data in
      index (Union[QModelIndex, QPersistentModelIndex]): Cell index
    """
    currentText = index.data(Qt.ItemDataRole.EditRole)
    if isinstance(editor, QComboBox):
      if currentText and editor.findText(currentText) < 0:          # link to an item type that does not exist
        editor.addItem(currentText)
      editor.setCurrentText(currentText)
    return


  def setModelData(self,
                   editor: QWidget,
                   model: QAbstractItemModel,
                   index: QModelIndex | QPersistentModelIndex) -> None:
    """
    Change data in model accordingly

    Args:
      editor (QWidget): widget to set data in
      model (QAbstractItemModel): model to change
      index (Union[QModelIndex, QPersistentModelIndex]): Cell index
    """
    if isinstance(editor, QComboBox):
      model.setData(index, editor.currentText(), Qt.ItemDataRole.EditRole)
      if editor.currentText():                                            # either an item list or a free list
        model.setData(model.index(index.row(), 5), '')
    return


  def updateEditorGeometry(self,
                           editor: QWidget,
                           option: QStyleOptionViewItem,
                           index: QModelIndex | QPersistentModelIndex) -> None:
    """
    Change size of field

    Args:
      editor (QWidget): widget to set data in
      option (QStyledOptionViewItem): information on the geometry, same as paint
      index (Union[QModelIndex, QPersistentModelIndex]): Cell index
    """
    editor.setGeometry(option.rect)
    return
