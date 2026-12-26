""" Communication class that sends signals between widgets and the backend worker"""
import logging
import os
import sqlite3
import sys
from contextlib import closing
from pathlib import Path
from typing import Any
from PySide6.QtCore import QObject, Signal, Slot
from PySide6.QtWidgets import QMessageBox
from ..backend_worker.sqlite import DATABASE_VERSION
from ..backend_worker.worker import BackendThread, Task
from ..configuration_file import getConfiguration, saveConfiguration
from ..constants import defaultDataHierarchyNode
from .palette import Palette
from .wait_dialog import WaitDialog, Worker


class Communicate(QObject):
  """ Communication class that sends signals between widgets and the backend worker"""
  # General concept of the signals
  # - signals are defined either
  #   - here (signals / data send within the GUI or send data from GUI to backend worker)
  #   - in backend_worker/worker.py (signals = data send from backend worker to GUI)
  # - try to connect straight to those signals
  #   - only data that is common to two or more widgets is saved here here

  # BE SPECIFIC ABOUT WHAT THIS ACTION DOES
  # signals request a change within the UI elements:
  changeSidebar      = Signal(str)              # redraw sidebar after hide/show of project in table, focus on this projectID
  changeTable        = Signal(str, str, str)    # send docType, projectID, optional docID to the main table
                                                #      can also be used for hiding the details on right side if nothing to show
  changeDetails      = Signal(object)           # DetailContext sent from the project tree or a table to Details
  changeProject      = Signal(str, str)         # send docID,projectID from sidebar or main-table to projects
  reloadViews        = Signal()                 # reload sidebar and open tab, e.g. after synchronization
  stopSequentialEdit = Signal()                 # in sequential edit, stop if there is a cancel
  # send data or data-request to backend
  commSendConfiguration = Signal(dict, str, bool)# send configuration, project-group-name, allowMigration to backend
  uiRequestDataHierarchy= Signal(str)           # get all entries in the data hierarchy for this docType
  uiRequestTable        = Signal(str, str, bool)# table: send docType, projectID, showAll to backend to get table
  uiRequestHierarchy    = Signal(str, bool)     # send project ID to backend
  uiRequestDoc           = Signal(str)          # request doc
  uiRequestRelationships = Signal()             # request project-group relationship graph
  uiRequestTask         = Signal(Task, dict)    # request to execute a task
  uiSendSQL             = Signal(list)          # request to execute SQL commands directly
  # signals that are emitted from this comm that data changed
  docTypesChanged    = Signal()                 # redraw main window, e.g. after change of docType titles
  themeUpdated       = Signal()                 # emitted when color-theme is changed (palette) for updating without restarting

  # unclear
  formDoc            = Signal(dict)             # send doc from details to new/edit dialog: dialogForm
  testExtractor      = Signal()                 # execute extractorTest in widgetDetails

  # Workplan Creator Signals
  storageUpdated         = Signal(str) # When the Procedure Storage is updated, param: docID (to identify)
  activeProcedureChanged = Signal(str, str, dict, object) # Change active procedure in central widget
  activeProcedureChangedOnlyProcID = Signal(str)
  addProcedure = Signal(str, str,
    dict)  # add a procedure to the workplan on the right side. Params: procedure, sample, parameters

  def __init__(self, projectGroup:str=''):
    """Initialize the signals and shared state used by the GUI and backend

    Args:
      projectGroup (str): Configuration key identifying the active project group
    """
    super().__init__()
    self.waitDialog            = WaitDialog()
    self.worker:Worker|None    = None
    self.palette                                = Palette(self, '')               #reset to real one later
    self.configuration, self.projectGroup = getConfiguration(projectGroup)
    if not self.configuration:
      return
    self.basePath  = Path()                                                                   # set in start()
    self.addOnPath = ''

    # Data storage for all widgets
    self.docTypesTitles:dict[str,dict[str,str]] = {}# docType: {'title':title,'icon':icon,'shortcut':shortcut}
    self.dataHierarchyNodes:dict[str,list[Any]] = {}
    self.projectID                              = ''
    self.storage: Any                           = None

    if self.configuration:
      # Backend worker thread
      self.backendThread = BackendThread(self)
      # connect backend worker to configuration signals: send GUI->backend
      #   has to be here, else worker needs comm which has to be passed through thread, is uninitialized, ...)
      # connect backend worker SLOTS to GUI signals: group B
      self.commSendConfiguration.connect(self.backendThread.worker.initialize)
      self.uiRequestTable.connect(self.backendThread.worker.returnTable)
      self.uiRequestHierarchy.connect(self.backendThread.worker.returnHierarchy)
      self.uiRequestDoc.connect(self.backendThread.worker.returnDoc)
      self.uiRequestRelationships.connect(self.backendThread.worker.returnRelationships)
      self.uiRequestTask.connect(self.backendThread.worker.returnTaskReport)
      self.uiSendSQL.connect(self.backendThread.worker.executeSQL)

      # connect GUI SLOTS to backend worker signals: group C
      self.backendThread.worker.beSendDataHierarchyNode.connect(self.onGetDataHierarchyNode)
      self.backendThread.worker.beSendDocTypes.connect(self.onGetDocTypes)

      # connect waiting dialog
      self.uiRequestTask.connect(self.progressWindow)
      self.backendThread.worker.beSendProgress.connect(self.waitDialog.updateProgressBar)
      self.backendThread.worker.beSendTaskReport.connect(self.waitDialog.hide)

      # start thread now that everything is linked up
      self.backendThread.start()
      self.start()


  @Slot(dict)
  def onGetDocTypes(self, data: dict[str, dict[str, str]]) -> None:
    """ Handle data received from backend worker
    Args:
      data (dict): dictionary with docType: {'title':title,'icon':icon,'shortcut':shortcut}
    """
    self.docTypesTitles = data
    self.docTypesChanged.emit()


  @Slot(str, list)
  def onGetDataHierarchyNode(self, docType:str, data:list[Any]) -> None:
    """ Handle data received from backend worker
    Args:
      docType (str): document type
      data (list): list of nodes in the hierarchy for this docType
    """
    self.dataHierarchyNodes[docType] = data


  def getDataHierarchyNode(self, docType:list[str]) -> list[Any]:
    """ Get the fields of the most specific defined (sub-)docType, else the default fields
    Args:
      docType (list): document type of an item, e.g. ['measurement','image','crop'] or ['device/extension']

    Returns:
      list: nodes in the hierarchy for this docType
    """
    docType = '/'.join(docType).split('/')
    for i in range(len(docType), 0, -1):
      if nodes := self.dataHierarchyNodes.get('/'.join(docType[:i])):
        return nodes
    return defaultDataHierarchyNode


  def start(self, projectGroup:str='') -> bool:
    """
    Start the backend thread

    Args:
      projectGroup (str): project group to use, if empty use the one from initialization

    Returns:
      bool: False if the user declined to upgrade an old database: nothing changed
    """
    dbPath = Path(self.configuration['projectGroups'][projectGroup or self.projectGroup]['local']['path'])/'pastaELN.db'
    allowMigration = False
    if dbPath.is_file():
      with closing(sqlite3.connect(f'{dbPath.as_uri()}?mode=ro', uri=True)) as connection:
        databaseVersion = connection.execute('PRAGMA user_version').fetchone()[0]
      if databaseVersion < DATABASE_VERSION:
        allowMigration = QMessageBox.question(None, 'Upgrade database?',
          'This database was created by an older PASTA-ELN version and has to be upgraded. All data files are '
          'hashed again, which can take a while for large project groups. A backup copy is saved next to the '
          'database first.\n\nUpgrade now?') == QMessageBox.StandardButton.Yes
        if not allowMigration:
          if not self.docTypesTitles:                                    # program start: no usable database
            sys.exit(0)
          return False                                                            # keep current project group
    self.projectGroup = projectGroup or self.projectGroup
    if dbPath.parent != self.basePath:                        # the open project is not in the new data folder
      self.projectID = ''
    if self.addOnPath and self.addOnPath in sys.path:      # drop previous folder; '' at first call is the cwd
      sys.path.remove(self.addOnPath)
    configProjectGroup = self.configuration['projectGroups'][self.projectGroup]
    self.basePath  = Path(configProjectGroup['local']['path'])
    self.addOnPath = configProjectGroup['addOnDir']
    # WARNING: if an add-on imports a helper file by its plain name (e.g. 'import common'), Python keeps the
    #   first project group's copy in sys.modules. Restart the application to load the new group's helper.
    sys.path.insert(0, self.addOnPath)                                                  # for frontend process
    logging.info('Project group %s: basePath %s, addOnPath %s', self.projectGroup, self.basePath, self.addOnPath)
    self.commSendConfiguration.emit(self.configuration, projectGroup or self.projectGroup, allowMigration)
    return True


  def shutdownBackendThread(self) -> None:
    """
    Shutdown backend thread
    """
    if self.backendThread is not None:
      if self.backendThread.isRunning():
        self.backendThread.quit()
      if not self.backendThread.wait(5000):
        pass
      self.backendThread.deleteLater()
    self.waitDialog.close()


  def progressWindow(self, task:Task, _:dict[str,Any]) -> None:
    """ Show a progress window and execute function
    Args:
      task (Task): task to execute
    """
    if task.msgWaitDialog == '' or 'PYTEST_CURRENT_TEST' in os.environ:
      return
    self.waitDialog.count = 0
    self.waitDialog.closeButton.hide()
    self.waitDialog.text.setMarkdown(task.msgWaitDialog)
    if task is Task.SYNC_ELAB:
      self.waitDialog.text.setFixedHeight(450)
      self.waitDialog.setFixedHeight(500)
      self.waitDialog.progressBar.setRange(0, 100)
      self.waitDialog.progressBar.setValue(0)
    else:
      self.waitDialog.text.setFixedHeight(30)
      self.waitDialog.setFixedHeight(100)
      self.waitDialog.progressBar.setRange(0, 0)  # Indeterminate
    self.waitDialog.show()


  def saveUIState(self, **changes: Any) -> None:
    """Update and persist global GUI state

    Args:
      changes (Any): State keys and their new values to merge into ``uiState``
    """
    self.configuration.setdefault('uiState', {}).update(changes)
    saveConfiguration(self.configuration)
