""" widget that shows the table of the items """
import itertools
import logging
from enum import Enum
from pathlib import Path
from typing import Any
import pandas as pd
import qtawesome as qta
from PySide6.QtCore import QAbstractItemModel, QModelIndex, Qt, QUrl, Slot
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (QDialog, QFileDialog, QHBoxLayout, QMessageBox, QTableWidget, QTableWidgetItem,
                               QVBoxLayout, QWidget)
from ...addons import callAddOn
from ..gui_communicate import Communicate
from ..gui_style import SPACE, Button, ButtonStyle
from ..icon_button_delegate import IconButtonDelegate
from .terminology_lookup_dialog import TerminologyLookupDialog

COLUMN_NAMES = ['key','label','PURL','', '']
COLUMN_WIDTH = [200,  400,   250, 50, 50]

class Editor(QDialog):
  """ widget that shows the table of the items """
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
    self.data:pd.DataFrame = pd.DataFrame()
    self.df0:pd.DataFrame = pd.DataFrame()
    self.df1:pd.DataFrame = pd.DataFrame()
    self.terminologyDialog: TerminologyLookupDialog | None = None
    self.setMinimumWidth(1000)
    self.setWindowTitle('Definitions editor')

    ### GUI elements
    mainL = QVBoxLayout(self)
    mainL.setContentsMargins(SPACE.M, SPACE.M, SPACE.M, SPACE.M)
    mainL.setSpacing(SPACE.S)
    ### Table
    self.table = QTableWidget(1, 5)
    self.table.verticalHeader().hide()
    self.table.setAlternatingRowColors(True)
    self.table.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
    self.table.setHorizontalHeaderLabels(COLUMN_NAMES)
    for idx, width in enumerate(COLUMN_WIDTH):
      self.table.setColumnWidth(idx, width)
    self.linkOnlineDelegate = IconButtonDelegate('mdi.earth-arrow-right', _hasOnlineLink, _openOnlineLink)
    self.table.setItemDelegateForColumn(3, self.linkOnlineDelegate)
    self.lookupDelegate = IconButtonDelegate('fa5s.search', _hasKeyOrLabel, self.openTerminologyLookup)
    self.table.setItemDelegateForColumn(4, self.lookupDelegate)
    self.table.horizontalHeader().setStretchLastSection(True)
    mainL.addWidget(self.table)
    ### final button box
    buttonLineW = QWidget(self)
    buttonLineL = QHBoxLayout(buttonLineW)
    buttonLineL.setSpacing(SPACE.M)
    buttonLineL.setContentsMargins(0, 0, 0, 0)
    mainL.addWidget(buttonLineW)
    Button('Import CSV file', self, Command.IMPORT, buttonLineL, tooltip='Import definitions from CSV')
    Button('Export definitions as CSV', self, Command.EXPORT, buttonLineL, tooltip='Export definitions as CSV')
    buttonLineL.addStretch(1)
    projectGroup = self.comm.configuration['projectGroups'][self.comm.projectGroup]
    if 'definition' in projectGroup.get('addOns',{}) and projectGroup['addOns']['definition']:
      Button('Autofill PURL', self, Command.ADDON, buttonLineL, tooltip='Autofill PURL using add-on')
      buttonLineL.addStretch(1)
    self.saveBtn = Button('Save', self, Command.SAVE, buttonLineL, tooltip='Save changes',
                          style=ButtonStyle.HIGHLIGHTED)
    self.saveBtn.setShortcut('Ctrl+Return')
    Button('Cancel', self, Command.CANCEL, buttonLineL, tooltip='Discard changes')
    ### Data
    self.comm.uiSendSQL.emit([{'type':'get_df','cmd':'SELECT docType, PURL, title FROM docTypes'},
                              {'type':'get_df','cmd':'SELECT * FROM definitions'}])
    self.paint()


  @Slot(str, pd.DataFrame)
  def onGetData(self, cmd:str, data:pd.DataFrame) -> None:
    """ Handle data received from backend worker
    Args:
      cmd (str): command that was sent
      data (pd.DataFrame): DataFrame containing the data
    """
    if cmd == 'SELECT * FROM definitions':
      data = data[data['key'].str.contains(r'\.')]  #filter out rows that do not contain a . in the key column
      data['defType'] = 'attribute'
      self.df1 = data
    elif cmd == 'SELECT docType, PURL, title FROM docTypes':
      data['defType'] = 'class'
      self.df0 = data.rename({'docType':'key', 'title':'long'}, axis=1)
    self.data = pd.concat([self.df0,self.df1])[['key','long','PURL','defType']]
    self.data = self.data.rename({'long':'label'}, axis=1)
    self.paint()


  def execute(self, command:'Command') -> None:
    """
    Event if user clicks button in the center

    Args:
      command (list): list of commands
    """
    if command is Command.EXPORT:
      fileName = QFileDialog.getSaveFileName(self, 'Export definitions as CSV', str(Path.home()), '*.csv')[0]
      if fileName != '':
        self.getDataframe().to_csv(fileName, index=False)
    elif command is Command.IMPORT:
      fileName = QFileDialog.getOpenFileName(self, 'Import definitions from CSV', str(Path.home()), '*.csv')[0]
      if fileName != '':
        importedData = pd.read_csv(fileName, dtype=str).fillna('')
        requiredColumns = {'key', 'description', 'PURL', 'defType'}
        if set(importedData.columns) != requiredColumns:
          QMessageBox.warning(self, 'Invalid definitions file',
                              'The CSV file must contain exactly the columns: key, description, PURL, and defType (definition type).')
          return
        if not importedData['defType'].isin({'class', 'attribute'}).all():
          QMessageBox.warning(self, 'Invalid definitions file',
                              'The defType (definition type) column may contain only "class" or "attribute".')
          return
        self.data = importedData.rename({'description':'label'}, axis=1)[['key', 'label', 'PURL', 'defType']]
        self.paint()
    elif command is Command.ADDON:
      data = self.getDataframe().rename({'description':'label'}, axis=1)
      if (data := callAddOn('definition_autofill', self.comm, data, self)) is not None:
        self.data = data
        self.paint()
    elif command is Command.CANCEL:
      self.reject()
    elif command is Command.SAVE:
      df     = self.getDataframe()
      labels = df[df['defType']=='class']['description'].str.strip()
      if (labels=='').any() or labels.duplicated().any():
        QMessageBox.warning(self, 'Invalid labels', 'Each item type needs a label that no other item type has.')
        return
      tasks:list[dict[str,Any]] = []
      for _, row in df.iterrows():
        key, description, purl, dType = row.values
        if dType == 'class':
          tasks.append({'type':'one', 'cmd':'UPDATE docTypes SET PURL = ?, title = ? WHERE docType = ?',
                        'list':[purl, description, key]})
        else:
          tasks.append({'type':'one', 'cmd':'INSERT OR REPLACE INTO definitions VALUES (?, ?, ?);',
                        'list':[key, description, purl]})
      self.comm.uiSendSQL.emit(tasks)
      self.comm.start()                                               # reload labels of item types everywhere
      self.accept()
    else:
      logging.error('Command unknown: %s',command, exc_info=True)
    return


  def paint(self) -> None:
    """ Show data frame in the GUI """
    self.table.setRowCount(len(self.data))
    nRows, nCols = self.data.shape
    for i, j in itertools.product(range(nRows), range(nCols-1)):
      rowType = self.data.iloc[i, 3]
      icon = qta.icon('msc.symbol-class' if rowType=='class' else 'msc.symbol-property', scale_factor=1)
      item = QTableWidgetItem(self.data.iloc[i, j])
      if j==0:
        item.setIcon(icon)
        item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
      self.table.setItem(i, j, item)
    return


  def openTerminologyLookup(self, _: QAbstractItemModel, index: QModelIndex) -> None:
    """Show terminology lookup and store selected identifiers in the PURL column
      Args:
        index (QModelIndex): model index associated with the event
    """
    model = index.model()
    key = model.index(index.row(), 0).data()
    label = model.index(index.row(), 1).data()

    def setPURL(iris: list[str]) -> None:
      """Write the selected persistent URLs into the current definition row

      Args:
        iris (list[str]): Persistent identifiers selected by the terminology lookup
      """
      model.setData(model.index(index.row(), 2), ', '.join(iris))

    self.terminologyDialog = TerminologyLookupDialog(label or key, setPURL)
    self.terminologyDialog.show()


  def getDataframe(self) -> pd.DataFrame:
    """ Get dataframe from table
      Returns:
        pd.DataFrame: Dataframe represented by the editor table
    """
    model = self.table.model()
    data = []
    for row in range(model.rowCount()):
      rowRes = [model.index(row, column).data() for column in range(3)]
      data.append(rowRes)
    df = pd.DataFrame(data)
    df = df.rename({0:'key',1:'description',2:'PURL'}, axis=1)
    df = df.merge(self.data, how='left', left_on='key', right_on='key')
    df = df.drop(['label','PURL_y'], axis=1).rename({'PURL_x':'PURL'}, axis=1)
    # df['defType']=self.data['defType'].values    # ignore
    return df


  def _cleanup(self, _result: int) -> None:
    """Disconnect backend signals when the dialog closes """
    self.comm.backendThread.worker.beSendSQL.disconnect(self.onGetData)


def _hasOnlineLink(index: QModelIndex) -> bool:
  """Return whether the row contains a usable online identifier
    Args:
      index (QModelIndex): model index associated with the event
    Returns:
      bool: Whether the row has a usable online identifier
  """
  link = index.model().index(index.row(), 2).data()
  return bool(link and 'http' in link and '://' in link)


def _openOnlineLink(_: QAbstractItemModel, index: QModelIndex) -> None:
  """Open the first online identifier from the selected row
    Args:
      index (QModelIndex): model index associated with the event
  """
  QDesktopServices.openUrl(QUrl(index.model().index(index.row(), 2).data().split(', ')[0]))


def _hasKeyOrLabel(index: QModelIndex) -> bool:
  """Return whether terminology lookup has a search term
    Args:
      index (QModelIndex): model index associated with the event
    Returns:
      bool: Whether the row has a terminology lookup term
  """
  model = index.model()
  return bool(model.index(index.row(), 0).data() or model.index(index.row(), 1).data())


class Command(Enum):
  """ Commands used in this file """
  SAVE   = 1
  CANCEL = 2
  IMPORT = 3
  EXPORT = 4
  ADDON  = 5
