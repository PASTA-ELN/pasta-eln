""" dialog to edit docType schema """
from enum import Enum
from functools import partial
from pathlib import Path
import numpy as np
import pandas as pd
from PySide6.QtCore import QAbstractItemModel, QModelIndex, Slot
from PySide6.QtWidgets import (QComboBox, QDialog, QFileDialog, QHBoxLayout, QInputDialog, QMessageBox, QTabBar,
                               QTableWidget, QTableWidgetItem, QTabWidget, QVBoxLayout, QWidget)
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


class SchemeEditor(QDialog):
  """ dialog to edit docType schema """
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
    self.docLabel= ''
    self.cmd     = ''
    self.df      = pd.DataFrame()
    self.parentRows = pd.DataFrame()           # schema of the nearest parent type: subtypes have all its rows
    self.inherited:set[tuple[str,str]] = set()                                   # (group, name) of parentRows
    self.docTypesLabels = [(k,v['title']) for k,v in self.comm.docTypesTitles.items()]
    self.closeButtons:list[Button] = []                                                # close buttons of tabs
    self.setWindowTitle('Item type editor')

    # GUI elements
    self.setMinimumWidth(int(np.sum(COLUMN_WIDTH))+80)
    self.setMinimumHeight(500)
    mainL = QVBoxLayout(self)
    mainL.setContentsMargins(SPACE.M, SPACE.M, SPACE.M, SPACE.M)
    mainL.setSpacing(SPACE.S)
    Label('Item type editor', 'h1', mainL)
    Label('Changes to an item type are saved immediately.', 'h3', mainL)
    docTypeW = QWidget(self)
    docTypeL = QHBoxLayout(docTypeW)
    docTypeL.setSpacing(SPACE.S)
    docTypeL.setContentsMargins(0, 0, 0, 0)
    mainL.addWidget(docTypeW)
    Label('Item type:', '', docTypeL)
    self.selectDocType = QComboBox()
    self.selectDocType.currentTextChanged.connect(self.changeDocType)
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
    self.nameColumnDelegates     :list[NameColumnDelegate]      = []
    self.mandatoryColumnDelegates:list[MandatoryColumnDelegate] = []
    self.listItemDelegates       :list[ListItemDelegate]        = []
    self.listFreeDelegates       :list[ListFreeDelegate]        = []
    self.iconButtonDelegates     :list[IconButtonDelegate]      = []
    self.newWidget = QTableWidget()
    # Final actions
    mainL.addStretch(1)
    footer = QHBoxLayout()
    footer.addStretch()
    Button('Cancel', self, Command.CANCEL, footer)
    Button('Save', self, Command.SAVE, footer, style=ButtonStyle.HIGHLIGHTED)
    mainL.addLayout(footer)
    #initialize
    _ = [self.selectDocType.addItem(v,k) for k,v in self.docTypesLabels]
    self.selectDocType.setCurrentIndex(0)
    return


  @Slot(str, pd.DataFrame)
  def onGetData(self, cmd:str, data:pd.DataFrame) -> None:
    """ Handle data received from backend worker
    Args:
      cmd (str): command that was sent
      data (pd.DataFrame): DataFrame containing the data
    """
    if cmd==self.cmd:                               # Get one docType and its parent types, add inherited rows
      parents = data[data['docType']!=self.docType]
      if not parents.empty:                             # nearest parent type already contains all higher ones
        parents = parents[parents['docType']==max(parents['docType'], key=len)]
      self.parentRows = parents
      self.inherited = set(zip(parents['class'], parents['name']))
      own = data[data['docType']==self.docType]
      missing = _missingRows(own, parents, self.docType)
      if not missing.empty:                                                  # save inherited rows immediately
        self.comm.uiSendSQL.emit([{'type':'df', 'table':'docTypeSchema', 'df':missing[DOC_TYPE_SCHEMA]}])
      self.df = pd.concat([own, missing])
      self.paint()


  def changeDocType(self, label:str) -> None:
    """ Change the item / document type

    Args:
      label (str): label of item / document type
    """
    # get data frame
    if not label:
      return
    if self.docType:
      self.finishDocType()
    self.docLabel= label
    self.delButton.setEnabled(not str(self.selectDocType.currentData()).startswith('x'))     # project, folder
    fittingDocTypes = [k for k,v in self.docTypesLabels if v==label]
    self.docType = fittingDocTypes[0]
    parts = self.docType.split('/')
    docTypes = ', '.join(f'"{"/".join(parts[:i])}"' for i in range(1, len(parts)+1)) # itself and parent types
    self.cmd = 'SELECT docTypeSchema.docType, docTypeSchema.class, docTypeSchema.idx, docTypeSchema.name, '\
          'docTypeSchema.unit, docTypeSchema.mandatory, docTypeSchema.list, definitions.long '\
          'FROM docTypeSchema LEFT JOIN definitions ON definitions.key = (docTypeSchema.class || "." || docTypeSchema.name) '\
          f'WHERE docTypeSchema.docType IN ({docTypes})'
    self.comm.uiSendSQL.emit([{'type':'get_df', 'cmd':self.cmd}])


  def paint(self) -> None:
    """ Paint the dialog with the data """
    df = self.df.rename(columns={'long':'description'})
    df['item list'] = df['list'].apply(lambda x: '' if ',' in x or not x else self.comm.docTypesTitles[x]['title']
                                       if x in self.comm.docTypesTitles else 'Unknown docType')
    df['free list'] = df['list'].apply(lambda x: x  if ',' in x else '')
    df = df.drop('list', axis=1)
    df['idx'] = df['idx'].astype('int')
    # GUI
    self.tabW.clear()
    self.iconButtonDelegates.clear()
    for group in df['class'].unique():
      data  = df[df['class']==group]
      table = QTableWidget(len(data)+1, 8)
      table.verticalHeader().hide()
      table.setAlternatingRowColors(True)
      table.setHorizontalHeaderLabels(COLUMN_NAMES)
      table.horizontalHeader().setStyleSheet('QHeaderView::section {padding: 1px; margin: 0px;}')
      table.horizontalHeader().setStretchLastSection(True)
      for idx, width in enumerate(COLUMN_WIDTH):
        table.setColumnWidth(idx, width)
      for _,row in data.iterrows():
        idx = int(row['idx'])
        for col in range(6):
          table.setItem(idx, col, QTableWidgetItem(row[COLUMN_NAMES[col]]))
      #Delegates to give function to row
      self.nameColumnDelegates.append(NameColumnDelegate())
      table.setItemDelegateForColumn(0, self.nameColumnDelegates[-1])
      self.mandatoryColumnDelegates.append(MandatoryColumnDelegate())
      table.setItemDelegateForColumn(3, self.mandatoryColumnDelegates[-1])
      self.listItemDelegates.append(ListItemDelegate(self.docTypesLabels))
      table.setItemDelegateForColumn(4, self.listItemDelegates[-1])
      self.listFreeDelegates.append(ListFreeDelegate())
      table.setItemDelegateForColumn(5, self.listFreeDelegates[-1])
      self.iconButtonDelegates.append(IconButtonDelegate('fa5s.arrow-up', _hasEditableName, _moveRowUp))
      table.setItemDelegateForColumn(6, self.iconButtonDelegates[-1])
      self.iconButtonDelegates.append(IconButtonDelegate('fa5s.trash', partial(_canDeleteRow, group=group,
                                                                    inherited=self.inherited), _deleteRow))
      table.setItemDelegateForColumn(7, self.iconButtonDelegates[-1])
      self.tabW.addTab(table, group or 'default')
    # define close buttons on some of the tabs: inherited groups cannot be removed
    inheritedGroups = {group for group,_ in self.inherited}
    self.closeButtons.clear()
    for idx in range(1, self.tabW.count()):
      if self.tabW.tabText(idx) in inheritedGroups:
        continue
      self.closeButtons.append(Button('', self, (Command.DEL_GROUP, idx), icon='ri.close-line',
                                      tooltip='Remove group', flat=True))
      self.tabW.tabBar().setTabButton(idx, QTabBar.ButtonPosition.RightSide, self.closeButtons[-1])
    self.tabW.addTab(self.newWidget, '+')
    return


  def finishDocType(self) -> None:
    """
    Finish a docType and save to DB,
    - either by selecting another docType or by pressing save
    """
    df = self.table2schema()
    df = pd.concat([df, _missingRows(df, self.parentRows.rename(columns={'long':'description'}), self.docType)])
    # verification: uniqueness in names. etc
    unique = ( df.groupby('class')['name'].nunique() == df.groupby('class')['name'].count()  ).all()
    if not unique:
      showMessage(self, 'Invalid item type', 'Within each item type, property names must be unique. For example, '
                  'two "tags" properties are not allowed.', 'Critical')
      return
    reserved = set(MAIN_ORDER).difference({'name','comment','content'}).union({'branch'})
    if clash := ', '.join(df.loc[(df['class']=='') & df['name'].isin(reserved), 'name']):
      showMessage(self, 'Invalid item type', 'Property names of the default group cannot be '
                  f'internal names: {clash}. Rename these properties, e.g. "creator" instead of "user".', 'Critical')
      return
    # SAVE DATA
    dfSchema = df.drop('description', axis=1)
    dfDef = df[['class','name','description']]
    dfDef['key'] = dfDef['class']+'.'+dfDef['name']
    dfDef = dfDef.drop(['name','class'], axis=1)[['key','description']]
    dfDef = dfDef.rename(columns={'description':'long'})
    nonUnique = dict(dfDef.groupby(['key'])['long'].apply(lambda x: len(np.unique(x))))
    if nonUniqueStr:= ', '.join(k for k,v in nonUnique.items() if v>1):
      button = QMessageBox.question(self, 'Flatten non-unique definitions?',
                                  f'The definitions are non-unique for {nonUniqueStr}. Do you want to flatten?',
                                  QMessageBox.StandardButton.No | QMessageBox.StandardButton.Yes,
                                  QMessageBox.StandardButton.No)
      if button == QMessageBox.StandardButton.No:
        return
    dfDef = dfDef.groupby(['key']).first()
    listDef = list(dfDef.itertuples(name=None))
    # save to sqlite
    self.comm.uiSendSQL.emit([
      {'type':'many', 'cmd':'INSERT INTO definitions (key, long, PURL) VALUES (?, ?, "") ON CONFLICT(key) DO '
                            'UPDATE SET long = excluded.long;', 'list':listDef},
      {'type':'one',  'cmd':'DELETE FROM docTypeSchema WHERE docType == ?', 'list':[self.docType]},
      {'type':'df',   'table':'docTypeSchema', 'df':dfSchema}])
    self.comm.dataHierarchyNodes[self.docType] = dfSchema.to_dict('records')
    for docType, nodes in self.comm.dataHierarchyNodes.items():                  # subtypes get all properties
      if docType.startswith(f'{self.docType}/'):
        if not (missing := _missingRows(pd.DataFrame(nodes), dfSchema, docType)[DOC_TYPE_SCHEMA]).empty:
          self.comm.uiSendSQL.emit([{'type':'df', 'table':'docTypeSchema', 'df':missing}])
          self.comm.dataHierarchyNodes[docType] = nodes + missing.to_dict('records')
    return


  def closeDialog(self, save:bool) -> None:
    """Close the editor, optionally persisting the current item type
      Args:
        save (bool): whether to persist changes before closing
    """
    if save:
      self.finishDocType()
    self.comm.start()                                # reload item types: deletions etc. are saved immediately
    if save:
      self.accept()
    else:
      self.reject()
    return


  def execute(self, command:'Command | tuple[Command, int]') -> None:
    """
    Event if user clicks button in the center

    Args:
      command (list): list of commands
    """
    action = command[0] if isinstance(command, tuple) else command
    if action is Command.NEW:
      dialog = DocTypeEditor(self.comm, '', self.createdNewDocType)
      dialog.exec()
    elif action is Command.IMPORT:
      self.finishDocType()                                       # save edits: the import may change this type
      if imported := importDocTypes(self.comm, self):
        self.docType = ''                                   # do not save the old table over the imported type
        for docType, title in imported:
          if (index := self.selectDocType.findData(docType)) == -1:
            self.docTypesLabels.append((docType, title))
            self.selectDocType.addItem(title, docType)
          else:
            self.docTypesLabels[index] = (docType, title)
            self.selectDocType.setItemText(index, title)
        self.docType = ''                                     # renaming the current type may have reloaded it
        self.changeDocType(self.selectDocType.currentText())                        # show the imported fields
    elif action is Command.EXPORT:
      self.finishDocType()                                             # export what is shown, including edits
      selectDialog = DocTypeSelectDialog(self.comm, self.docType)
      if selectDialog.exec():                                                         # ELN file without items
        selected = selectDialog.selected
        defaultName = selected[0].replace('/', '_') if len(selected)==1 else 'item_types'
        if fileName := QFileDialog.getSaveFileName(self, 'Export item types as ELN',
                                                   str(Path.home()/f'{defaultName}.eln'), 'ELN file (*.eln)')[0]:
          self.comm.uiRequestTask.emit(Task.EXPORT_ELN, {'fileName':fileName, 'docIDs':[], 'docTypes':selected})
    elif action is Command.EDIT:
      dialog = DocTypeEditor(self.comm, self.selectDocType.currentData())
      dialog.exec()
    elif action is Command.DEL:
      button = QMessageBox.question(self, 'Remove item type?', 'Do you really want to remove this item type?',
                                    QMessageBox.StandardButton.No | QMessageBox.StandardButton.Yes,
                                    QMessageBox.StandardButton.No)
      if button == QMessageBox.StandardButton.No:
        return
      docType = self.selectDocType.currentData()
      self.comm.uiSendSQL.emit([
        {'type':'one', 'cmd':'DELETE FROM docTypes WHERE docType == ?',      'list':[docType]},
        {'type':'one', 'cmd':'DELETE FROM docTypeSchema WHERE docType == ?', 'list':[docType]}
      ])
      self.docTypesLabels = [(k,v) for k,v in self.docTypesLabels if k!=docType]
      self.docType = ''                                # prevent finishDocType from re-saving the deleted type
      self.selectDocType.removeItem(self.selectDocType.currentIndex())       # selects and loads the next type
    elif action is Command.DEL_GROUP:
      docLabel = str(self.docLabel)
      button = QMessageBox.question(self, 'Remove group?', 'Do you really want to remove this group?',
                                    QMessageBox.StandardButton.No | QMessageBox.StandardButton.Yes,
                                    QMessageBox.StandardButton.No)
      if button == QMessageBox.StandardButton.Yes:
        group = self.tabW.tabBar().tabText(command[1])                                   # type: ignore[index]
        self.comm.uiSendSQL.emit([{'type':'one', 'cmd':'DELETE FROM docTypeSchema WHERE docType == ? AND class == ?',
                                   'list':[self.docType, group]}])
        self.tabW.removeTab(command[1])                                                  # type: ignore[index]
        self.changeDocType(docLabel)
    elif action is Command.CANCEL:
      self.closeDialog(False)
    elif action is Command.SAVE:
      self.closeDialog(True)
    return


  def table2schema(self) -> pd.DataFrame:
    """ save text content of tables
      Returns:
        pd.DataFrame: Schema dataframe built from the editor table
    """
    df = pd.DataFrame()
    lastRow = 0
    for tabID in range(self.tabW.count()-1):                                           # -1: ignore last tab +
      group = self.tabW.tabBar().tabText(tabID)
      group = '' if group=='default' else group
      widget:QTableWidget = self.tabW.widget(tabID)                                 # type: ignore[assignment]
      idx = 0
      for row in range(widget.rowCount()):
        nameItem = widget.item(row, 0)
        if nameItem is None or not nameItem.text().strip():
          continue                                  # empty rows (incl. the one for adding) are not properties
        df.at[lastRow, 'docType'] = self.docType
        df.at[lastRow, 'class']   = group
        df.at[lastRow, 'idx']     = str(idx)
        idx += 1
        for col in range(6):
          item = widget.item(row,col)
          value = '' if item is None else item.text()
          if COLUMN_NAMES[col]=='item list' and value:
            value = [k for k,v in self.comm.docTypesTitles.items() if v['title']==value][0]
          df.at[lastRow, COLUMN_NAMES[col]] = value
        lastRow += 1
    df['list'] = df['item list']+df['free list']
    df = df.drop(['item list','free list'], axis=1)
    return df


  def renameTab(self, idx:int) -> None:
    """ rename tab after double clicking

    Args:
      idx (int): index of the tab
    """
    if 0 < idx <self.tabW.count()-1:
      textOld = self.tabW.tabText(idx)
      textNew, ok = QInputDialog.getText(self, 'Rename group', 'Enter new group name:', text=textOld)
      if ok and textNew.strip():
        self.tabW.setTabText(idx, textNew.strip())
    return


  def createNewTab(self, idx:int) -> None:
    """ Create new group

    Args:
      idx (int): index of the tab
    """
    if idx == self.tabW.count()-1:
      textNew, ok = QInputDialog.getText(self, 'Create group', 'Enter new group name:', text='')
      if ok and textNew.strip():
        self.comm.uiSendSQL.emit([{'type':'one',
                                   'cmd':f"INSERT INTO docTypeSchema VALUES ({', '.join(['?']*7)})",
                                   'list':[self.docType, textNew.strip(), '0', 'item', '', '', '']}])
        self.docType = ''                               # prevent self.finishDocType from deleting new entries
        self.changeDocType(self.docLabel)
    return


  def createdNewDocType(self,label:str, docType:str) -> None:
    """ Callback function to change docType after creating a new one

    Args:
      label (str): label of the new docType
      docType (str): name of the new docType
    """
    if docType not in [self.selectDocType.itemData(i) for i in range(self.selectDocType.count())]:
      self.docTypesLabels.append((docType, label))
      self.selectDocType.addItem(label, docType)
    self.selectDocType.setCurrentText(label)
    return

  def _cleanup(self, _result: int) -> None:
    """Disconnect backend signals when the dialog closes
      Args:
        _result (int): dialog result code
    """
    self.comm.backendThread.worker.beSendSQL.disconnect(self.onGetData)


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


def _canDeleteRow(index: QModelIndex, group:str, inherited:set[tuple[str,str]]) -> bool:
  """Keep the schema's required name, tags, and comment rows, and rows inherited from the parent item type
    Args:
      index (QModelIndex): model index associated with the event
      group (str): group of the table
      inherited (set): (group, name) of the inherited rows
    Returns:
      bool: Whether the schema row may be deleted
  """
  name = index.model().index(index.row(), 0).data()
  return _hasEditableName(index) and name not in ['name', 'tags', 'comment'] and (group, name) not in inherited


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
