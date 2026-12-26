""" Graphical user interface houses all widgets """
from __future__ import annotations
import importlib.util
import json
import logging
import sys
import tempfile
from enum import Enum
from pathlib import Path
from typing import Any
from PySide6.QtCore import QByteArray, QEvent, QObject, Qt, QTimer, QUrl, Slot
from PySide6.QtGui import QDesktopServices, QIcon, QKeyEvent, QPixmap
from PySide6.QtWidgets import QApplication, QDockWidget, QFileDialog, QLabel, QMainWindow, QMessageBox, QWidget
from pasta_eln import __version__
from pasta_eln.addons import installPythonPackages, updateAddOnList
from pasta_eln.backend_worker.worker import Task
from pasta_eln.configuration_file import saveConfiguration
from pasta_eln.constants import aboutMessage, shortcuts
from pasta_eln.installation_tools import hardRestart
from pasta_eln.ui.body.body import Body
from pasta_eln.ui.config.main import Configuration
from pasta_eln.ui.config.setup import ConfigurationSetup
from pasta_eln.ui.data_hierarchy.doc_types_eln import importDocTypes
from pasta_eln.ui.data_hierarchy.editor import SchemeEditor
from pasta_eln.ui.definitions.editor import Editor as DefinitionsEditor
from pasta_eln.ui.details.context import DetailContext
from pasta_eln.ui.form.form import Form
from pasta_eln.ui.gui_actions import action
from pasta_eln.ui.gui_communicate import Communicate
from pasta_eln.ui.message_dialog import MessageDialog, showMessage
from pasta_eln.ui.palette import Palette
from pasta_eln.ui.project.project import Command as ProjectCommand, Project
from pasta_eln.ui.repositories.upload_gui import UploadGUI
from pasta_eln.ui.sidebar.sidebar import ProjectSidebar


class MainWindow(QMainWindow):
  """ Graphical user interface includes all widgets """

  def __init__(self, comm: Communicate) -> None:
    """ Init main window
    Args:
      comm (Communicate): Shared communication object
    """
    # global setting
    super().__init__()
    self.comm = comm
    self.application = QApplication.instance()
    if self.comm.configuration:
      self.comm.palette = Palette(comm, self.comm.configuration['GUI']['theme'])
      # Apply the Qt palette before constructing child widgets
      self.comm.palette.setTheme()
      self.comm.docTypesChanged.connect(self.paint)
    else:
      ConfigurationSetup(self.comm).exec()
      self.setCentralWidget(QLabel('Error: No configuration is available.'))
      return
    self.comm.formDoc.connect(self.formDoc)
    self.comm.changeSidebar.connect(self.paint)
    self.comm.backendThread.worker.beSendTaskReport.connect(self.showReport)

    # GUI
    self.setWindowTitle(f"PASTA-ELN {__version__}")
    self.resize(self.screen().size())                                # self.setWindowState(Qt.WindowMaximized)
    # TODO https://bugreports.qt.io/browse/PYSIDE-2706 https://bugreports.qt.io/browse/QTBUG-124892
    resourcesDir = Path(__file__).parent / 'Resources'
    self.setWindowIcon(QIcon(QPixmap(resourcesDir / 'Icons' / 'favicon64.png')))
    menu = self.menuBar()
    projectMenu = menu.addMenu('&Project')
    self.projectActions = [
        action('Add files…',               self, Command.ADD_FILES, projectMenu),
        action('&Export project as ELN',   self, Command.EXPORT_ELN,   projectMenu),
        action('&Import ELN into project', self, Command.IMPORT_ELN,   projectMenu),
        action('&Upload project to repository', self, Command.REPOSITORY, projectMenu),
    ]
    projectMenu.addSeparator()
    self.projectActions.append(action('&Remove current project…', self, Command.DELETE_PROJECT, projectMenu))
    projectMenu.aboutToShow.connect(self.paintProjectActions)
    projectMenu.addSeparator()
    action('&Exit',                     self, Command.EXIT, projectMenu)

    self.viewMenu = menu.addMenu('Common &Lists')

    systemMenu = menu.addMenu('Project &group')
    self.changeProjectGroups = systemMenu.addMenu('&Change project group')
    syncMenu = systemMenu.addMenu('&Synchronize')
    action('Upload all',              self, Command.SYNC_SEND_ALL, syncMenu)
    action('Upload',                  self, Command.SYNC_SEND, syncMenu, keySequence='F5')
    if 'develop' in self.comm.configuration:
      action('Download all',            self, Command.SYNC_GET_ALL, syncMenu)
      action('Download',                self, Command.SYNC_GET, syncMenu, keySequence='F4')
      action('Smart sync',              self, Command.SYNC_SMART, syncMenu)
    configureMenu = systemMenu.addMenu('&Configure')
    action('&Item type editor',         self, Command.SCHEMA, configureMenu, keySequence='F8')
    action('&Definitions editor',       self, Command.DEFINITIONS, configureMenu)
    addOnsMenu = systemMenu.addMenu('&Add-ons')
    action('Update add-on list',            self, Command.UPDATE, addOnsMenu)
    action('Test extraction from a file',   self, Command.TEST1, addOnsMenu)

    helpMenu = menu.addMenu('&Other')
    action('&Website',                  self, Command.WEBSITE, helpMenu)
    action('&Changelog',                self, Command.CHANGELOG, helpMenu)
    action('Shortcuts',                 self, Command.SHORTCUTS, helpMenu)
    action('About',                     self, Command.ABOUT, helpMenu)
    helpMenu.addSeparator()
    action('&Configuration',            self, Command.CONFIG, helpMenu, keySequence='Ctrl+0')
    developerMenu = helpMenu.addMenu('&Developer tools')
    action('Verify database',           self, Command.CHECK_DB, developerMenu, keySequence='Ctrl+?')
    action('Setup',                     self, Command.SETUP, developerMenu)
    action('Restart application',       self, Command.RESTART, developerMenu, keySequence='F9')
    action('Capture window screenshot', self, Command.SCREENSHOT, developerMenu, keySequence='F12')
    # F12 must remain available while a modal dialog (for example Form) is open
    if self.application is not None:
      self.application.installEventFilter(self)

    # GUI elements
    # Project and table views in the center; sidebar and Details as fixed docks to allow docking next to them
    self.body = Body(self.comm)                                                        # body with information
    self.setCentralWidget(self.body)
    self.sidebar = ProjectSidebar(self.comm)                                            # sidebar with buttons
    for corner, area in ((Qt.Corner.TopLeftCorner,     Qt.DockWidgetArea.LeftDockWidgetArea),
                         (Qt.Corner.BottomLeftCorner,  Qt.DockWidgetArea.LeftDockWidgetArea),
                         (Qt.Corner.TopRightCorner,    Qt.DockWidgetArea.RightDockWidgetArea),
                         (Qt.Corner.BottomRightCorner, Qt.DockWidgetArea.RightDockWidgetArea)):
      self.setCorner(corner, area)                                       # sidebar and Details use full height
    fixedDocks = []
    for name, widget, area in (('sidebarDock', self.sidebar,       Qt.DockWidgetArea.LeftDockWidgetArea),
                               ('detailsDock', self.body.detailsW, Qt.DockWidgetArea.RightDockWidgetArea)):
      dock = QDockWidget(self)
      dock.setObjectName(name)
      dock.setWidget(widget)
      dock.setTitleBarWidget(QWidget())                                       # no title bar: no drag and drop
      dock.setFeatures(QDockWidget.DockWidgetFeature.NoDockWidgetFeatures)
      self.addDockWidget(area, dock)
      fixedDocks.append(dock)
    # Lab companion: only if configured by hand and the provider package is installed
    self.labCompanionDock: QDockWidget | None = None
    llm = self.comm.configuration.get('llm', {})
    llmProfile = llm.get('profiles', {}).get(llm.get('active', ''), {})
    if llmProfile.get('model') and llmProfile.get('provider') in ('anthropic', 'openai') \
        and importlib.util.find_spec(llmProfile['provider']):
      from pasta_eln.lab_companion.main import LabCompanion
      self.labCompanionDock = QDockWidget(f"Lab companion ({llm['active']})", self)
      self.labCompanionDock.setObjectName('labCompanionDock')
      self.labCompanionDock.setWidget(LabCompanion(self.comm))
      self.addDockWidget(Qt.DockWidgetArea.BottomDockWidgetArea, self.labCompanionDock)
      helpMenu.addAction(self.labCompanionDock.toggleViewAction())

    self.paint()
    def _restoreDocks() -> None:
      """Restore dock sizes and positions from the GUI configuration"""
      if dockState:= self.comm.configuration['uiState']['dockState']:
        self.restoreState(QByteArray.fromBase64(dockState.encode()))
      else:
        self.resizeDocks(fixedDocks, [280, 360], Qt.Orientation.Horizontal)
      fixedDocks[1].hide()                                                       # Details: shown on selection
    QTimer.singleShot(0, _restoreDocks)


  @Slot(str)
  def paint(self, _: str = '') -> None:
    """ Process things that might change """
    # Things that are inside the List menu
    self.viewMenu.clear()
    for key, value in self.comm.docTypesTitles.items():
      shortcutValue = value['shortcut'].strip()
      shortcut = None if shortcutValue == '' else f'Ctrl+{shortcutValue.upper()}'
      action(value['title'], self, [Command.VIEW, key], self.viewMenu, keySequence=shortcut)
    self.viewMenu.addSeparator()
    action('&Tags', self, [Command.VIEW, '_tags_'], self.viewMenu, keySequence='Ctrl+T')
    action('&Unidentified', self, [Command.VIEW, '-'], self.viewMenu, keySequence='Ctrl+U')
    # Things that are related to project group
    self.changeProjectGroups.clear()
    for name in self.comm.configuration['projectGroups'].keys():
      action(name, self, [Command.CHANGE_PG, name], self.changeProjectGroups)
    return


  def paintProjectActions(self) -> None:
    """Enable project-scoped menu actions only when a project is open"""
    for projectAction in self.projectActions:
      projectAction.setEnabled(bool(self.comm.projectID))


  def closeEvent(self, event: QEvent) -> None:
    """
    Handle window close event - cleanup of backend thread

    Args:
      event (QEvent): close event
    """
    if self.application is not None:
      self.application.removeEventFilter(self)
    if self.comm.configuration:
      self.comm.saveUIState(dockState=bytes(self.saveState().toBase64().data()).decode())
    if self.comm and hasattr(self.comm, 'backendThread') and self.comm.backendThread:
      self.comm.shutdownBackendThread()
    event.accept()


  def eventFilter(self, watched: QObject, event: QEvent) -> bool:
    """Handle F12 even when a modal dialog owns the keyboard focus
    Args:
      watched (QObject): object that was watched
      event (QEvent): event
    Returns:
      bool: True if the event was handled, False otherwise
    """
    if (isinstance(event, QKeyEvent) and event.type() == QEvent.Type.KeyPress
        and event.key() == Qt.Key.Key_F12 and not event.isAutoRepeat()):
      self.execute(Command.SCREENSHOT)
      return True
    return super().eventFilter(watched, event)


  @Slot(dict)
  def formDoc(self, doc: dict[str, Any]) -> None:
    """
    What happens when new/edit dialog is shown

    Args:
      doc (dict): document
    """
    formWindow = Form(self.comm, doc)
    ret = formWindow.exec()
    if ret == 0:
      self.comm.stopSequentialEdit.emit()
    return


  def execute(self, command: Command | list[Any]) -> None:
    """Action after clicking menu item
    Args:
      command (Command | list[Any]): command to execute
    """
    # file menu
    commandType = command if isinstance(command, Command) else command[0]
    payload = [] if isinstance(command, Command) else command[1:]
    projectCommands = (Command.ADD_FILES, Command.EXPORT_ELN, Command.IMPORT_ELN, Command.REPOSITORY,
                       Command.DELETE_PROJECT)
    if commandType in projectCommands and not self.comm.projectID:
      logging.critical('Open a project before using this action.')
      return
    if commandType is Command.ADD_FILES:
      fileNames, _ = QFileDialog.getOpenFileNames(self, 'Add files', str(Path.home()), 'All files (*)')
      project = self.body.tabWidget.widget(0)
      if fileNames and isinstance(project, Project):
        project.execute([ProjectCommand.ADD_FILES, fileNames])
    elif commandType is Command.EXPORT_ELN:
      fileName = QFileDialog.getSaveFileName(self, 'Export project as ELN', str(Path.home()), '*.eln')[0]
      if fileName != '':
        docTypes = [i for i in self.comm.docTypesTitles if i[0] != 'x']
        self.comm.uiRequestTask.emit(Task.EXPORT_ELN,
                                     {'fileName': fileName, 'projID': self.comm.projectID, 'docTypes': docTypes})
    elif commandType is Command.IMPORT_ELN:
      fileName = QFileDialog.getOpenFileName(self, 'Import ELN file', str(Path.home()), '*.eln')[0]
      if fileName != '':
        schemas = {docType: self.comm.dataHierarchyNodes[docType] for docType in self.comm.docTypesTitles}
        tasks = importDocTypes(self, schemas, fileName)                 # docTypes that differ from this group
        if tasks is None:
          return
        if tasks:
          self.comm.uiSendSQL.emit(tasks)
          self.comm.start()                                                                  # reload docTypes
        self.comm.uiRequestTask.emit(Task.IMPORT_ELN, {'fileName': fileName, 'projID': self.comm.projectID})
        self.comm.changeProject.emit(self.comm.projectID, '')
    elif commandType is Command.REPOSITORY:
      dialogR = UploadGUI(self.comm)
      dialogR.exec()
    elif commandType is Command.DELETE_PROJECT:
      confirmation = QMessageBox.critical(self, 'Remove project?', 'Do you want to remove the current project?',
          QMessageBox.StandardButton.No | QMessageBox.StandardButton.Yes,  QMessageBox.StandardButton.No)
      if confirmation == QMessageBox.StandardButton.Yes:
        self.comm.uiRequestTask.emit(Task.DELETE_DOC, {'docID': self.comm.projectID, 'stack': self.comm.projectID})
        self.comm.changeSidebar.emit('redraw')
        self.comm.changeDetails.emit(DetailContext())
    elif commandType is Command.EXIT:
      self.close()
    # view menu
    elif commandType is Command.VIEW:
      self.comm.projectID = ''
      self.comm.changeTable.emit(payload[0], '', '')
      self.comm.changeSidebar.emit('')
    # system menu
    elif commandType is Command.CHANGE_PG:
      if self.comm.start(payload[0]):
        self.comm.configuration['defaultProjectGroup'] = payload[0]
        saveConfiguration(self.comm.configuration)
    elif commandType is Command.SYNC_SEND_ALL:
      self.comm.uiRequestTask.emit(Task.SYNC_ELAB, {'projGroup': self.comm.projectGroup, 'subtask': 'sA'})
    elif commandType is Command.SYNC_SEND:
      self.comm.uiRequestTask.emit(Task.SYNC_ELAB, {'projGroup': self.comm.projectGroup, 'subtask': 's'})
    elif commandType is Command.SYNC_GET_ALL:
      self.comm.uiRequestTask.emit(Task.SYNC_ELAB, {'projGroup': self.comm.projectGroup, 'subtask': 'gA'})
    elif commandType is Command.SYNC_GET:
      self.comm.uiRequestTask.emit(Task.SYNC_ELAB, {'projGroup': self.comm.projectGroup, 'subtask': 'g'})
    elif commandType is Command.SYNC_SMART:
      self.comm.uiRequestTask.emit(Task.SYNC_ELAB, {'projGroup': self.comm.projectGroup, 'subtask': ''})
    elif commandType is Command.SCHEMA:
      dialogS = SchemeEditor(self.comm)
      dialogS.exec()
    elif commandType is Command.DEFINITIONS:
      DefinitionsEditor(self.comm).exec()
    elif commandType is Command.TEST1:
      fileName = QFileDialog.getOpenFileName(self, 'Open file for extractor test', str(Path.home()), '*.*')[0]
      if fileName is not None:
        self.comm.uiRequestTask.emit(Task.EXTRACTOR_TEST,
                                     {'fileName': fileName, 'style': 'html', 'recipe': '', 'saveFig': ''})
    elif commandType is Command.UPDATE:
      configProjecGroup = self.comm.configuration['projectGroups'][self.comm.projectGroup]
      installPythonPackages(configProjecGroup['addOnDir'])
      reportDict = updateAddOnList(self.comm.projectGroup)
      MessageDialog(self, 'Add-on list updated', {'main': reportDict}, minWidth=600,
                    style='QScrollArea{min-height:400px}').exec()
      hardRestart()
    elif commandType is Command.CONFIG:
      dialogC = Configuration(self.comm)
      dialogC.exec()
      if self.labCompanionDock is not None:                                 # profile switched without restart
        self.labCompanionDock.setWindowTitle(f"Lab companion ({self.comm.configuration['llm']['active'] or 'off'})")
    # remainder
    elif commandType is Command.WEBSITE:
      QDesktopServices.openUrl(QUrl('https://pasta-eln.github.io/pasta-eln/'))
    elif commandType is Command.CHANGELOG:
      QDesktopServices.openUrl(QUrl('https://github.com/PASTA-ELN/pasta-eln/blob/main/CHANGELOG.md'))
    elif commandType is Command.CHECK_DB:
      self.comm.uiRequestTask.emit(Task.CHECK_DB, {'style': 'json'})
    elif commandType is Command.SHORTCUTS:
      showMessage(self, 'Keyboard shortcuts', shortcuts, 'Information')
    elif commandType is Command.ABOUT:
      showMessage(self, 'About', f'{aboutMessage}Environment: {sys.prefix}\n', 'Information')
    elif commandType is Command.SETUP:
      ConfigurationSetup(self.comm).exec()
    elif commandType is Command.RESTART:
      hardRestart()
    elif commandType is Command.SCREENSHOT:
      screenshotPath = Path(tempfile.gettempdir()) / 'pasta-eln-current-window.png'
      if self.grab().save(str(screenshotPath), 'PNG'):
        showMessage(self, 'Screenshot saved', f'Window screenshot saved to:\n{screenshotPath}', 'Information')
      else:
        logging.error('Could not save UI screenshot to %s', screenshotPath)
    else:
      logging.error('Gui menu unknown: %s', command, exc_info=True)
    return


  @Slot(Task, str, str, str)
  def showReport(self, task: Task, reportText: str, image: str, path: str) -> None:
    """ Show a report from backend worker
    Args:
      task (Task): task name
      reportText (str): text of the report
      image (str): base64 encoded image, svg image
      path (str): path to the file/folder that should be opened
    """
    if task is Task.OPEN_EXTERNAL and path:
      QDesktopServices.openUrl(QUrl.fromLocalFile(path))
      return
    if task is Task.ERROR:
      showMessage(self, 'Error', reportText, 'Critical')
      return
    if task in (Task.SCAN, Task.DROP_EXTERNAL, Task.SEND_REPOSITORY):
      self.comm.changeProject.emit(self.comm.projectID, '')
    elif task is Task.CHECK_DB:
      MessageDialog(self, 'Database verification', json.loads(reportText),
                    style='QScrollArea { min-height: 400px; }').exec()
      return
    elif task not in (Task.EXTRACTOR_TEST, Task.EXTRACTOR_RERUN, Task.DELETE_DOC, Task.EXPORT_ELN, Task.IMPORT_ELN,
                      Task.SYNC_ELAB):                              # e.g. extractor tests work out of the box
      logging.error('Unknown task in showReport: %s', task, exc_info=True)
    showMessage(self, 'Report', reportText, image=image)


class Command(Enum):
  """ Commands used in this file """
  EXPORT_ELN     = 1
  IMPORT_ELN     = 2
  EXIT           = 3
  VIEW           = 4
  CHANGE_PG      = 5
  SYNC_SEND      = 6
  SYNC_GET       = 7
  SYNC_SMART     = 8
  SCHEMA         = 9
  TEST1          = 10
  UPDATE         = 11
  CONFIG         = 12
  WEBSITE        = 13
  CHANGELOG      = 14
  CHECK_DB       = 15
  SHORTCUTS      = 16
  RESTART        = 17
  SCREENSHOT     = 18
  ABOUT          = 19
  DEFINITIONS    = 20
  REPOSITORY     = 21
  SYNC_SEND_ALL  = 22
  SYNC_GET_ALL   = 23
  DELETE_PROJECT = 24
  ADD_FILES      = 25
  SETUP          = 26
