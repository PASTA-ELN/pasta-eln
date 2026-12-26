""" Edit properties of a docType """
import string
from enum import Enum, auto
from typing import Any
import qtawesome as qta
from PySide6.QtGui import QRegularExpressionValidator
from PySide6.QtWidgets import QComboBox, QDialog, QFormLayout, QHBoxLayout, QLabel, QLineEdit, QVBoxLayout, QWidget
from ...constants import allIcons, reservedDocTypeShortcuts
from ..gui_communicate import Communicate
from ..gui_style import SPACE, Button, ButtonStyle, shortcut
from ..message_dialog import showMessage


class DocTypeEditor(QDialog):
  """ Edit properties of a docType """
  def __init__(self, comm:Communicate, docTypes:dict[str,tuple[str,str,str]], docType:str):
    """
    Initialization

    Args:
      comm (Communicate): shared communication object
      docTypes (dict): title, icon and shortcut of all item types
      docType (str): item type to edit; empty for a new one
    """
    super().__init__()
    self.comm     = comm
    self.docTypes = docTypes
    self.docType  = docType
    self.tasks:list[dict[str,Any]] = []                      # SQL tasks for SchemeEditor.change, after accept
    mainL = QVBoxLayout(self)
    mainL.setContentsMargins(SPACE.M, SPACE.M, SPACE.M, SPACE.M)
    mainL.setSpacing(SPACE.S)
    self.mainForm = QFormLayout()
    self.mainForm.setSpacing(SPACE.S)
    self.mainForm.setContentsMargins(0, 0, 0, 0)
    mainL.addLayout(self.mainForm)
    self.setWindowTitle('Edit item type properties')
    self.setMinimumSize(456, 176)
    mainL.addStretch(1)
    footer = QHBoxLayout()
    footer.addStretch()
    Button('Cancel', self, Command.CANCEL, footer)
    Button('Save', self, Command.SAVE, footer, style=ButtonStyle.HIGHLIGHTED)
    footerWidget = QWidget()
    footerWidget.setLayout(footer)
    mainL.addWidget(footerWidget)
    self.saveShortcut = shortcut('Ctrl+Return', self, lambda: self.execute(Command.SAVE))
    label, icon, key = docTypes.get(docType, ('','',''))
    self.row1 = QLineEdit(docType)
    self.row1.setToolTip('Name of item type: lower case letters only. Must be unique.')
    if self.docType:
      self.row1.setDisabled(True)
    else:
      self.row1.setValidator(QRegularExpressionValidator(r'(^[a-wyz][\w\/]{3,}$)'))
    self.mainForm.addRow(QLabel('Item type name'), self.row1)

    self.row2 = QLineEdit(label)
    self.row2.setToolTip('Label shown to users. Start with an uppercase letter and end with s, as in "Samples".')
    self.mainForm.addRow(QLabel('Display label'), self.row2)

    row3W = QWidget(self)
    row3L = QHBoxLayout(row3W)
    row3L.setSpacing(SPACE.S)
    row3L.setContentsMargins(0, 0, 0, 0)
    # Label('type:', 'h2', row3L)
    # self.comboType = QComboBox()
    # self.comboType.addItems(set(i.split('.')[0] for i in allIcons))
    # row3L.addWidget(self.comboType)
    # Label('icon:', 'h2', row3L)
    self.comboIcon = QComboBox()
    self.comboIcon.addItem('')
    for iIcon in allIcons + ([icon] if icon and icon not in allIcons else []):              # keep others, too
      self.comboIcon.addItem(qta.icon(iIcon, scale_factor=1.5), iIcon)
    self.comboIcon.setCurrentText(icon)
    row3L.addWidget(self.comboIcon)
    if self.docType.startswith('x'):
      self.comboIcon.setDisabled(True)
    self.mainForm.addRow(QLabel('Icon'), row3W)

    self.row4 = QLineEdit(key)
    self.row4.setToolTip('One-letter shortcut used with Ctrl+. Must be unique and cannot be T or U.')
    if self.docType.startswith('x'):
      self.row4.setDisabled(True)
    else:
      shortcuts = [i[2] for iDocType, i in docTypes.items() if iDocType!=docType]
      dataSet = set(string.ascii_lowercase).difference(shortcuts).difference(reservedDocTypeShortcuts)
      self.row4.setValidator(QRegularExpressionValidator(f'^[{"".join(dataSet)}]$'))
    self.mainForm.addRow(QLabel('Shortcut'), self.row4)


  def closeDialog(self, save:bool) -> None:
    """Cancel or save entered data

    Args:
      save (bool): Whether to validate and save the edited item type
    """
    if not save:
      self.reject()
    else:
      label    = self.row2.text()
      if not label.strip() or label in [i[0] for docType, i in self.docTypes.items() if docType!=self.docType]:
        showMessage(self, 'Item type error', 'The display label is required and must be unique.', 'Critical')
        return
      icon     = '' if self.docType.startswith('x') else self.comboIcon.currentText()
      key      = '' if self.docType.startswith('x') else self.row4.text()
      if key and not self.row4.hasAcceptableInput():
        showMessage(self, 'Item type error', f'The shortcut "{key}" is reserved or used by another item type.', 'Critical')
        return
      if self.docType:                                                               # update existing docType
        self.tasks = [{'type':'one', 'cmd':'UPDATE docTypes SET title=?, shortcut=?, icon=? WHERE docType=?',
                       'list':[label, key, icon, self.docType]}]
      else:                                                  # create new docType, with default schema entries
        if not self.row1.hasAcceptableInput() or self.row1.text() in self.docTypes:
          showMessage(self, 'Item type error', 'The item type name exists already, or is not valid: it needs at least '
                      'four letters, starts with a lower case letter and not with x.', 'Critical')
          return
        self.docType = self.row1.text()
        self.tasks = [{'type':'one', 'cmd':'INSERT INTO docTypes VALUES (?, ?, ?, ?, ?, ?)',
                       'list':[self.docType, '', label, icon, key, '']},
                      {'type':'many', 'cmd':'INSERT INTO docTypeSchema VALUES (?, ?, ?, ?, ?, ?, ?)',
                       'list':[[self.docType, '', str(idx), name, '', '', '']
                               for idx, name in enumerate(('name','tags','comment'))]}]
      self.accept()
    return


  def execute(self, command:'Command') -> None:
    """Handle the dialog footer commands
      Args:
        command (Command): command emitted by the associated control
    """
    self.closeDialog(command is Command.SAVE)


class Command(Enum):
  """Commands available in the item-type properties dialog"""
  SAVE = auto()
  CANCEL = auto()
