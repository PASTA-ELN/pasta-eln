""" dialog to edit docType schema """
import sqlite3
from enum import Enum
from functools import partial
from pathlib import Path
from typing import Any
import numpy as np
import pandas as pd
from PySide6.QtCore import QAbstractItemModel, QModelIndex, Slot
from PySide6.QtWidgets import (QComboBox, QDialog, QFileDialog, QHBoxLayout, QInputDialog, QMessageBox,
                               QStyledItemDelegate, QTabBar, QTableWidget, QTableWidgetItem, QTabWidget, QVBoxLayout,
                               QWidget)
from ...backend_worker.sqlite import DOC_TYPE_SCHEMA, MAIN_ORDER
from ...backend_worker.worker import Task
from ..gui_communicate import Communicate
from ..gui_style import SPACE, Button, ButtonStyle, Label
from ..icon_button_delegate import IconButtonDelegate
from ..message_dialog import showMessage
from .doc_type_edit import DocTypeEditor
from .doc_types_eln import DocTypeSelectDialog, importDocTypes
from .list_free_delegate import ListFreeDelegate
from .list_item_delegate import ListItemDelegate
from .mandatory_column_delegate import MandatoryColumnDelegate
from .name_column_delegate import NameColumnDelegate

#                0       1            2      3           4      5         6
COLUMN_NAMES = ['name','description','unit','mandatory','item list','free list','move up','remove']
COLUMN_WIDTH = [100,   250,          60,    80,         150,        200,        60,       50]
# tables of the working copy and their primary keys
TABLES = {'docTypes':'docType', 'docTypeSchema':'docType, class, idx', 'definitions':'key'}
INSERT_SCHEMA = f"INSERT INTO docTypeSchema VALUES ({', '.join(['?']*len(DOC_TYPE_SCHEMA))})"


class SchemeEditor(QDialog):
  """ dialog to edit docType schema

  All changes are done in a working copy in memory and recorded. Save repeats them in the project group.
  """
  def __init__(self, comm:Communicate):
    """
    Initialization

    Args:
      comm (Communicate): Shared communication object
    """
    super().__init__()
    self.comm = comm
    self.comm.backendThread.worker.beSendSQL.connect(self.onGetData)
    self.finished.connect(self._cleanup)
    self.docType = ''
    self.labels:dict[str,str] = {}                                                     # docType: unique label
    self.inherited:set[tuple[str,str]] = set()                      # (group, name) of the nearest parent type
    self.workingCopy = sqlite3.connect(':memory:')                            # has all changes of this dialog
    self.tasks:list[dict[str,Any]] = []                             # the same changes, to be repeated on save
    self.closeButtons:list[Button] = []                                                # close buttons of tabs
    self.setWindowTitle('Item type editor')

    # GUI elements
    self.setMinimumWidth(int(np.sum(COLUMN_WIDTH))+80)
    self.setMinimumHeight(500)
    mainL = QVBoxLayout(self)
    mainL.setContentsMargins(SPACE.M, SPACE.M, SPACE.M, SPACE.M)
    mainL.setSpacing(SPACE.S)
    Label('Item type editor', 'h1', mainL)
    docTypeW = QWidget(self)
    docTypeL = QHBoxLayout(docTypeW)
    docTypeL.setSpacing(SPACE.S)
    docTypeL.setContentsMargins(0, 0, 0, 0)
    mainL.addWidget(docTypeW)
    Label('Item type:', '', docTypeL)
    self.selectDocType = QComboBox()
    self.selectDocType.currentIndexChanged.connect(self.changeDocType)
    self.selectDocType.setStyleSheet(self.comm.palette.get('secondaryText','color'))
    docTypeL.addWidget(self.selectDocType)
    docTypeL.addStretch(1)
    Button('', self, Command.NEW, docTypeL, icon='ri.add-line', tooltip='New item type', flat=True)
    Button('', self, Command.EDIT, docTypeL, icon='ri.edit-line', tooltip='Edit item type', flat=True)
    self.delButton = Button('', self, Command.DEL, docTypeL, icon='ri.delete-bin-line', tooltip='Remove item type',
                            flat=True)
    Button('', self, Command.IMPORT, docTypeL, icon='fa5s.download', tooltip='Import item types from ELN file',
           flat=True)
    Button('', self, Command.EXPORT, docTypeL, icon='fa5s.upload', tooltip='Export item types as ELN file',
           flat=True)

    # tabs: empty
    self.tabW = QTabWidget(self)
    self.tabW.tabBarDoubleClicked.connect(self.renameTab)
    self.tabW.tabBarClicked.connect(self.createNewTab)
    mainL.addWidget(self.tabW, stretch=10)
    self.delegates:list[QStyledItemDelegate] = []                                       # Qt does not own them
    self.newWidget = QTableWidget()
    # Final actions
    mainL.addStretch(1)
    footer = QHBoxLayout()
    footer.addStretch()
    Button('Cancel', self, Command.CANCEL, footer)
    Button('Save', self, Command.SAVE, footer, style=ButtonStyle.HIGHLIGHTED)
    mainL.addLayout(footer)
    #initialize
    self.comm.uiSendSQL.emit([{'type':'get_df', 'cmd':f'SELECT * FROM {table}'} for table in TABLES])
    return


  @Slot(str, pd.DataFrame)
  def onGetData(self, cmd:str, data:pd.DataFrame) -> None:
    """ Handle data received from backend worker
    Args:
      cmd (str): command that was sent
      data (pd.DataFrame): DataFrame containing the data
    """
    table = cmd.removeprefix('SELECT * FROM ')
    if table not in TABLES:
      return
    data.to_sql(table, self.workingCopy, index=False, dtype='str')
    self.workingCopy.execute(f'CREATE UNIQUE INDEX key_{table} ON {table} ({TABLES[table]})')
    if table == list(TABLES)[-1]:
      self.loadDocTypes('')


  def change(self, tasks:list[dict[str,Any]]) -> None:
    """ Change the working copy, and record the changes

    Args:
      tasks (list): SQL tasks as in BackendWorker.executeSQL, but only 'one' and 'many'
    """
    for task in tasks:
      if task['type'] == 'many':
        self.workingCopy.executemany(task['cmd'], task['list'])
      else:
        self.workingCopy.execute(task['cmd'], task['list'])
    self.tasks += tasks


  def readSchema(self) -> pd.DataFrame:
    """ Read the properties of all item types from the working copy

    Returns:
      pd.DataFrame: columns of docTypeSchema, and description
    """
    df = pd.read_sql_query('SELECT docTypeSchema.*, definitions.long AS description FROM docTypeSchema LEFT JOIN '
                           'definitions ON definitions.key = (docTypeSchema.class || "." || docTypeSchema.name)',
                           self.workingCopy).fillna('')
    return df.astype({'idx':int}).sort_values(['class','idx'])


  def loadDocTypes(self, docType:str) -> None:
    """ Fill the list of item types from the working copy and show one of them; unfinished tables are discarded

    Args:
      docType (str): item type to show; the first one, if it does not exist
    """
    rows   = self.workingCopy.execute('SELECT docType, title FROM docTypes').fetchall()
    titles = [title for _, title in rows]
    self.labels = {key:title if titles.count(title)==1 else f'{title} ({key})' for key, title in rows}
    self.selectDocType.blockSignals(True)
    self.selectDocType.clear()
    for key, label in self.labels.items():
      self.selectDocType.addItem(label, key)
    self.selectDocType.setCurrentIndex(max(0, self.selectDocType.findData(docType)))
    self.selectDocType.blockSignals(False)
    self.paint()


  def changeDocType(self, _:int) -> None:
    """ User selected another item type: keep the table of the previous one, if it is valid """
    if self.finishDocType():
      self.paint()
    else:
      self.selectDocType.blockSignals(True)
      self.selectDocType.setCurrentIndex(self.selectDocType.findData(self.docType))
      self.selectDocType.blockSignals(False)


  def paint(self) -> None:
    """ Show the selected item type, with all properties of its parent types """
    self.docType = self.selectDocType.currentData()
    self.delButton.setEnabled(not self.docType.startswith('x'))                              # project, folder
    df  = self.readSchema()
    own = df[df['docType']==self.docType]
    parts   = self.docType.split('/')
    parents = df[df['docType'].isin(['/'.join(parts[:i]) for i in range(1, len(parts))])]
    if not parents.empty:                               # nearest parent type already contains all higher ones
      parents = parents[parents['docType']==max(parents['docType'], key=len)]
    self.inherited = set(zip(parents['class'], parents['name']))
    df = pd.concat([own, _missingRows(own, parents, self.docType)])
    df['item list'] = df['list'].apply(lambda x: '' if ',' in x else self.labels.get(x, x))
    df['free list'] = df['list'].apply(lambda x: x  if ',' in x else '')
    # GUI
    self.tabW.clear()
    self.delegates.clear()
    self.tabW.addTab(self.newWidget, '+')
    for group in df['class'].unique():
      self.addGroup(group, df[df['class']==group][COLUMN_NAMES[:6]].values.tolist())
    self.tabW.setCurrentIndex(0)
    return


  def addGroup(self, group:str, rows:list[list[str]]) -> None:
    """ Add a tab with the properties of a group

    Args:
      group (str): name of the group; empty for the default group
      rows (list): properties, each with the first six columns
    """
    table = QTableWidget(len(rows)+1, 8)
    table.verticalHeader().hide()
    table.setAlternatingRowColors(True)
    table.setHorizontalHeaderLabels(COLUMN_NAMES)
    table.horizontalHeader().setStyleSheet('QHeaderView::section {padding: 1px; margin: 0px;}')
    table.horizontalHeader().setStretchLastSection(True)
    for idx, width in enumerate(COLUMN_WIDTH):
      table.setColumnWidth(idx, width)
    for idx, row in enumerate(rows):
      for col, value in enumerate(row):
        table.setItem(idx, col, QTableWidgetItem(value))
    #Delegates to give function to row
    fixedNames = {'name','tags','comment'} | {name for iGroup, name in self.inherited if iGroup==group}
    for col, delegate in {0: NameColumnDelegate(fixedNames), 3: MandatoryColumnDelegate(),
                          4: ListItemDelegate(list(self.labels.items())), 5: ListFreeDelegate(),
                          6: IconButtonDelegate('fa5s.arrow-up', _canMoveUp, _moveRowUp),
                          7: IconButtonDelegate('fa5s.trash', partial(_canDeleteRow, fixedNames=fixedNames),
                                                _deleteRow)}.items():
      table.setItemDelegateForColumn(col, delegate)
      self.delegates.append(delegate)
    idx = self.tabW.insertTab(self.tabW.count()-1, table, group or 'default')
    if group and group not in {i for i,_ in self.inherited}:                        # others cannot be removed
      self.closeButtons.append(Button('', self, (Command.DEL_GROUP, table), icon='ri.close-line',
                                      tooltip='Remove group', flat=True))
      self.tabW.tabBar().setTabButton(idx, QTabBar.ButtonPosition.RightSide, self.closeButtons[-1])


  def finishDocType(self) -> bool:
    """
    Finish a docType: check the tables on screen and take them over into the working copy

    Returns:
      bool: False if they are not valid; the user was told
    """
    docTypes = {label:docType for docType, label in self.labels.items()}
    rows     = []
    problem  = ''
    for tabID in range(self.tabW.count()-1):                                           # -1: ignore last tab +
      group  = '' if self.tabW.tabText(tabID)=='default' else self.tabW.tabText(tabID)
      widget:QTableWidget = self.tabW.widget(tabID)                                 # type: ignore[assignment]
      names:list[str] = []
      for row in range(widget.rowCount()):
        name, description, unit, mandatory, itemList, freeList = \
          ('' if (item := widget.item(row,col)) is None else item.text() for col in range(6))
        if not name.strip():
          continue                                  # empty rows (incl. the one for adding) are not properties
        if name in names:
          problem = f'Property names must be unique within a group: "{name}" exists twice.'
        if not group and name in set(MAIN_ORDER).difference({'name','comment','content'}).union({'branch'}):
          problem = f'Property names of the default group cannot be internal names: {name}. ' \
                    'Rename this property, e.g. "creator" instead of "user".'
        if freeList and len([i for i in freeList.split(',') if i.strip()]) < 2:
          problem = f'The free list of "{name}" needs at least two entries, separated by a comma.'
        rows.append([self.docType, group, str(len(names)), name, unit, mandatory,
                     freeList or docTypes.get(itemList, itemList), description]) # keep links to unknown types
        names.append(name)
    if problem:
      showMessage(self, 'Invalid item type', problem, 'Critical')
      return False
    if not rows:
      return True                                                                                # no data yet
    df = pd.DataFrame(rows, columns=DOC_TYPE_SCHEMA+['description'])
    known = dict(self.workingCopy.execute('SELECT key, long FROM definitions').fetchall())
    self.change([
      {'type':'many', 'cmd':"INSERT INTO definitions (key, long, PURL) VALUES (?, ?, '') ON CONFLICT(key) DO "
                            'UPDATE SET long = excluded.long', 'list':[(f'{i[1]}.{i[3]}', i[7]) for i in rows
                                    if known.get(f'{i[1]}.{i[3]}', '') != i[7]]},
      {'type':'one',  'cmd':'DELETE FROM docTypeSchema WHERE docType = ?', 'list':[self.docType]},
      {'type':'many', 'cmd':INSERT_SCHEMA, 'list':[i[:7] for i in rows]}])
    schema = self.readSchema()
    for docType in self.labels:                                                  # subtypes get all properties
      if docType.startswith(f'{self.docType}/'):
        missing = _missingRows(schema[schema['docType']==docType], df, docType)
        self.change([{'type':'many', 'cmd':INSERT_SCHEMA, 'list':missing[DOC_TYPE_SCHEMA].values.tolist()}])
    return True


  def execute(self, command:'Command | tuple[Command, QWidget]') -> None:
    """
    Event if user clicks button in the center

    Args:
      command (list): list of commands
    """
    action = command[0] if isinstance(command, tuple) else command
    docType = self.selectDocType.currentData()
    if action in (Command.NEW, Command.EDIT):
      if self.finishDocType():                                            # keep the table, it is loaded again
        docTypes = {i[0]:i[1:] for i in
                    self.workingCopy.execute('SELECT docType, title, icon, shortcut FROM docTypes')}
        dialog = DocTypeEditor(self.comm, docTypes, docType if action is Command.EDIT else '')
        if dialog.exec():
          self.change(dialog.tasks)
          self.loadDocTypes(dialog.docType)
    elif action is Command.IMPORT:
      if self.finishDocType():                               # keep the table: the import may change this type
        schema = self.readSchema()
        if tasks := importDocTypes(self, {i:schema[schema['docType']==i].to_dict('records') for i in self.labels}):
          self.change(tasks)
          self.loadDocTypes(docType)
    elif action is Command.EXPORT:
      selectDialog = DocTypeSelectDialog(self.comm, docType)
      if selectDialog.exec():                                                         # ELN file without items
        selected = selectDialog.selected
        defaultName = selected[0].replace('/', '_') if len(selected)==1 else 'item_types'
        if fileName := QFileDialog.getSaveFileName(self, 'Export item types as ELN',
                                                   str(Path.home()/f'{defaultName}.eln'), 'ELN file (*.eln)')[0]:
          self.comm.uiRequestTask.emit(Task.EXPORT_ELN, {'fileName':fileName, 'docIDs':[], 'docTypes':selected})
    elif action is Command.DEL:
      button = QMessageBox.question(self, 'Remove item type?', 'Do you really want to remove this item type?',
                                    QMessageBox.StandardButton.No | QMessageBox.StandardButton.Yes,
                                    QMessageBox.StandardButton.No)
      if button == QMessageBox.StandardButton.Yes:
        self.change([{'type':'one', 'cmd':f'DELETE FROM {table} WHERE docType = ?', 'list':[docType]}
                     for table in ('docTypes', 'docTypeSchema')])
        self.loadDocTypes(self.selectDocType.itemData(self.selectDocType.currentIndex()-1))
    elif action is Command.DEL_GROUP:
      button = QMessageBox.question(self, 'Remove group?', 'Do you really want to remove this group?',
                                    QMessageBox.StandardButton.No | QMessageBox.StandardButton.Yes,
                                    QMessageBox.StandardButton.No)
      if button == QMessageBox.StandardButton.Yes:
        self.tabW.removeTab(self.tabW.indexOf(command[1]))                               # type: ignore[index]
        self.tabW.setCurrentIndex(0)
    elif action is Command.CANCEL:
      self.reject()
    elif action is Command.SAVE and self.finishDocType():
      self.comm.uiSendSQL.emit(self.tasks)
      self.comm.start()                                                         # reload item types everywhere
      self.accept()
    return


  def askGroupName(self, title:str, text:str='') -> str:
    """ Ask for the name of a new or renamed group

    Args:
      title (str): title of the dialog
      text (str): present name

    Returns:
      str: valid name; empty if cancelled, unchanged or not valid
    """
    name = QInputDialog.getText(self, title, 'Enter new group name:', text=text)[0].strip()
    if '.' in name or name != text and name in [self.tabW.tabText(i) for i in range(self.tabW.count())]:
      showMessage(self, 'Invalid group name', f'The group name "{name}" exists already or contains a dot.', 'Critical')
      return ''
    return name


  def renameTab(self, idx:int) -> None:
    """ rename tab after double clicking

    Args:
      idx (int): index of the tab
    """
    if 0 < idx <self.tabW.count()-1:
      textOld = self.tabW.tabText(idx)
      if textOld in {group for group,_ in self.inherited}:
        showMessage(self, 'Group is inherited', f'"{textOld}" belongs to the parent item type. Rename it there.')
      elif textNew := self.askGroupName('Rename group', textOld):
        self.tabW.setTabText(idx, textNew)
    return


  def createNewTab(self, idx:int) -> None:
    """ Create new group

    Args:
      idx (int): index of the tab
    """
    if idx == self.tabW.count()-1 and (textNew := self.askGroupName('Create group')):
      self.addGroup(textNew, [['item', '', '', '', '', '']])
    return


  def _cleanup(self, _result: int) -> None:
    """Disconnect backend signals when the dialog closes
      Args:
        _result (int): dialog result code
    """
    self.comm.backendThread.worker.beSendSQL.disconnect(self.onGetData)
    self.workingCopy.close()


class Command(Enum):
  """ Commands used in this file """
  NEW          = 1
  DEL          = 2
  EDIT         = 3
  DEL_GROUP    = 4
  SAVE         = 5
  CANCEL       = 6
  IMPORT       = 7
  EXPORT       = 8


def _hasEditableName(index: QModelIndex) -> bool:
  """Return whether a schema row represents an editable property
    Args:
      index (QModelIndex): model index associated with the event
    Returns:
      bool: Whether the schema row has an editable name
  """
  return bool(index.model().index(index.row(), 0).data())


def _canMoveUp(index: QModelIndex) -> bool:
  """Return whether a schema row can be exchanged with the preceding one
    Args:
      index (QModelIndex): model index associated with the event
    Returns:
      bool: Whether the row is a property and not the first one
  """
  return index.row() > 0 and _hasEditableName(index)


def _canDeleteRow(index: QModelIndex, fixedNames:set[str]) -> bool:
  """Keep the schema's required name, tags, and comment rows, and rows inherited from the parent item type
    Args:
      index (QModelIndex): model index associated with the event
      fixedNames (set): names of these rows
    Returns:
      bool: Whether the schema row may be deleted
  """
  return _hasEditableName(index) and index.model().index(index.row(), 0).data() not in fixedNames


def _moveRowUp(model: QAbstractItemModel, index: QModelIndex) -> None:
  """Exchange a schema row with the preceding row
    Args:
      model (QAbstractItemModel): model being queried or updated
      index (QModelIndex): model index associated with the event
  """
  for column in range(7):
    top = model.index(index.row() - 1, column)
    current = model.index(index.row(), column)
    value = model.data(top)
    model.setData(top, model.data(current))
    model.setData(current, value)
  model.layoutChanged.emit()


def _deleteRow(model: QAbstractItemModel, index: QModelIndex) -> None:
  """Remove the selected schema row
    Args:
      model (QAbstractItemModel): model being queried or updated
      index (QModelIndex): model index associated with the event
  """
  model.removeRow(index.row())


def _missingRows(target:pd.DataFrame, source:pd.DataFrame, docType:str) -> pd.DataFrame:
  """Rows of source whose group and name are missing in target, numbered after the rows of target in each group
    Args:
      target (pd.DataFrame): schema rows of the receiving item type
      source (pd.DataFrame): schema rows of the parent item type
      docType (str): receiving item type
    Returns:
      pd.DataFrame: rows to add to target
  """
  if source.empty:
    return source
  present = set(zip(target['class'], target['name']))
  missing = source[[key not in present for key in zip(source['class'], source['name'])]]
  offset = missing['class'].map(target['class'].value_counts()).fillna(0).astype(int)
  return missing.assign(docType=docType, idx=(offset + missing.groupby('class').cumcount()).astype(str))
