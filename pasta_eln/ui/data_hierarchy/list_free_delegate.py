""" ListFeeDelegate module used for the table views """
from PySide6.QtCore import QAbstractItemModel, QModelIndex, QPersistentModelIndex
from PySide6.QtWidgets import QLineEdit, QStyledItemDelegate, QStyleOptionViewItem, QWidget


class ListFreeDelegate(QStyledItemDelegate):
  """
  Delegate for creating the line edit with lookup icon for the iri column in data hierarchy editor tables
  """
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
    return QLineEdit(parent)


  def setModelData(self, editor:QWidget, model:QAbstractItemModel, index:QModelIndex | QPersistentModelIndex) -> None:
    """
    Take over the entry; a property has either an item list or a free list

    Args:
      editor (QWidget): widget with the entry
      model (QAbstractItemModel): model to change
      index (Union[QModelIndex, QPersistentModelIndex]): Cell index
    """
    super().setModelData(editor, model, index)
    if index.data():
      model.setData(model.index(index.row(), 4), '')
