"""
Central widget: The big toplevel Widget on the righthand side of the sidebar:
Manages the TabBar to switch between Project-Tree-View and DocType-Tables
"""
import pandas as pd
import qtawesome
from PySide6.QtCore import QSize, Slot
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QTabWidget, QVBoxLayout, QWidget
from pasta_eln.ui.body.tabBar import ProjectTabBar
from pasta_eln.ui.details.context import DetailContext
from pasta_eln.ui.details.details import Details
from pasta_eln.ui.gui_communicate import Communicate
from pasta_eln.ui.project.project import Project
from pasta_eln.ui.table.table import TableView

HIDDEN_TABLES = ('x0', 'x1')                     # tables of projects and folders: only shown when global list


class Body(QWidget):
  """
  Central widget: The big toplevel Widget on the righthand side of the sidebar:
  Manages the TabBar to switch between Project-Tree-View and DocType-Tables
  """

  def __init__(self, comm: Communicate):
    """Initialize the main body widget with its communication object

    Args:
      comm (Communicate): Shared communication object
    """
    super().__init__()
    self.comm = comm
    self._tableChangingInProgress = False

    # Tabwidget (Contains Project- and Table-views)
    self.tabWidget = QTabWidget()
    self.projectTabBar = ProjectTabBar(self.comm.palette.getThemeColor('foreground', 'base'))
    self.tabWidget.setTabBar(self.projectTabBar)
    self.tabWidget.setMovable(True)
    self.tabWidget.setContentsMargins(0, 0, 0, 0)
    self.tabWidget.setStyleSheet(f"""
    QTabWidget::pane {{
      border: none;
      border-top: 1px solid {self.comm.palette.getThemeColor('border', 'base')};
      margin: 0px;
    }}
    """)
    self.detailsW = Details(self.comm)                      # Details: main window places it in the right dock

    # Layout
    self.mainLayout = QVBoxLayout()
    self.mainLayout.setContentsMargins(0, 0, 0, 0)
    self.mainLayout.addWidget(self.tabWidget)
    self.setLayout(self.mainLayout)

    # Signals
    self.comm.docTypesChanged.connect(self.paint)
    self.comm.changeProject.connect(self.onChangeProject)
    self.comm.changeTable.connect(self.onChangeTable)
    self.comm.reloadViews.connect(self.onReloadViews)
    self.comm.backendThread.worker.beSendTable.connect(self.onGetData)
    self.tabWidget.currentChanged.connect(self.onTabChanged)


  @Slot()
  def paint(self) -> None:
    """
    Create the changeable things in the Widget
    """
    iconColor         = self.comm.palette.getThemeColor('foreground', 'base')
    selectedIconColor = self.comm.palette.getThemeColor('primary', 'base')
    # Remove tabs of a previous paint, e.g. before project group change
    self._tableChangingInProgress = True
    while self.tabWidget.count():
      widget = self.tabWidget.widget(0)
      self.tabWidget.removeTab(0)
      if widget is not None:
        widget.deleteLater()
    self._tableChangingInProgress = False
    # Add Project View - Tab
    projectView = Project(self.comm)
    homeIndex = self.tabWidget.addTab(projectView,
                                      self.createIcon('ri.home-2-fill', iconColor, selectedIconColor), 'Home')
    self.projectTabBar.markHomeTab(homeIndex)
    # Add Table Views - Tabs
    for doctype, docTypeDetails in self.comm.docTypesTitles.items():
      if (doctype[0] == 'x' and doctype not in HIDDEN_TABLES) or '/' in doctype:
        continue
      tableView = TableView(self.comm, doctype)
      iconName = 'ri.asterisk' if docTypeDetails['icon'] == '' else docTypeDetails['icon']
      icon     = self.createIcon(iconName, iconColor, selectedIconColor)
      label    = docTypeDetails['title']
      index    = self.tabWidget.addTab(tableView, icon, label)
      self.tabWidget.setTabVisible(index, doctype not in HIDDEN_TABLES)
    for docType, iconName, label in (('_tags_', 'ri.price-tag-3-line', 'Tags'),
                                     ('-', 'ri.question-line', 'Unidentified')):
      tableView = TableView(self.comm, docType)
      icon = self.createIcon(iconName, iconColor, selectedIconColor)
      self.tabWidget.addTab(tableView, icon, label)
    if self.comm.projectID:                                                     # new project id exist, reload
      self.comm.changeProject.emit(self.comm.projectID, '')


  def createIcon(self, iconName: str, color: str, selectedColor: str) -> QIcon:
    """Create a tab icon with distinct selected and unselected render states

    Args:
      iconName (str): name of the icon to create
      color (str): color of the icon
      selectedColor (str): color of the icon when selected

    Returns:
      QIcon: the created icon
    """
    tabIcon = QIcon()
    unselectedIcon = qtawesome.icon(iconName, color=color)
    selectedIcon   = qtawesome.icon(iconName, color=selectedColor)
    for mode in (QIcon.Mode.Normal, QIcon.Mode.Active, QIcon.Mode.Selected):
      tabIcon.addPixmap(unselectedIcon.pixmap(QSize(64, 64), mode), mode, QIcon.State.Off)
      tabIcon.addPixmap(selectedIcon.pixmap(QSize(64, 64), mode), mode, QIcon.State.On)
    return tabIcon


  @Slot(pd.DataFrame, str)
  def onGetData(self, projects: pd.DataFrame, docType: str) -> None:
    """Start again without a project if the one in Home was removed; the sidebar then opens the first one

    Args:
      projects (pd.DataFrame): all projects, incl. hidden ones
      docType (str): document type; only 'x0' is used here
    """
    home = self.tabWidget.widget(0)
    if docType == 'x0' and isinstance(home, Project) and home.projID and home.projID not in projects['id'].values:
      self.comm.projectID = ''
      self.comm.docTypesChanged.emit()


  @Slot(str, str)
  def onChangeProject(self, docID: str, projectID: str) -> None:
    """What happens when the currently chosen project is changed

    Args:
      docID (str): from Signal: Which doc should be shown
      projectID (str): from Signal: Which Project it was changed to
    """
    self.comm.changeDetails.emit(DetailContext())                                              # close details
    self._tableChangingInProgress = True                            # Project reloads itself via changeProject
    self.tabWidget.setCurrentIndex(0)
    self._tableChangingInProgress = False


  @Slot(str, str, str)
  def onChangeTable(self, docType: str, _projectID: str, docID: str) -> None:
    """Select the table tab targeted by a table-change request; subtypes use the tab of their base type
      Args:
        docType (str): document type to select or edit
        docID (str): document identifier
    """
    for index in range(self.tabWidget.count()):
      widget = self.tabWidget.widget(index)
      if isinstance(widget, TableView) and widget.docType.split('/')[0] == docType.split('/')[0]:
        widget.docType = docType                     # set before the table's own changeTable-slot compares it
        self.tabWidget.setTabVisible(index, True)
        self._tableChangingInProgress = True
        self.tabWidget.setCurrentIndex(index)
        self._tableChangingInProgress = False
        return


  @Slot()
  def onReloadViews(self) -> None:
    """Reload the sidebar and the open tab"""
    self.onTabChanged(self.tabWidget.currentIndex())


  @Slot(int)
  def onTabChanged(self, index: int) -> None:
    """What happens when tab is changed -> new table

    Args:
      index (int): index of the now active tab after change
    """
    for otherIndex in range(self.tabWidget.count()):                     # hide project/folder lists when left
      otherWidget = self.tabWidget.widget(otherIndex)
      if otherIndex != index and isinstance(otherWidget, TableView) and otherWidget.docType in HIDDEN_TABLES:
        self.tabWidget.setTabVisible(otherIndex, False)
    if self._tableChangingInProgress:
      return
    widget = self.tabWidget.widget(index)
    if isinstance(widget, Project):
      self.comm.changeDetails.emit(DetailContext())                                            # close details
      if widget.projID:                                       # reload: tables may have changed docs meanwhile
        self.comm.projectID = widget.projID                        # lists of the whole project group reset it
        self.comm.changeSidebar.emit('')
        widget.change(widget.projID, '')
    elif isinstance(widget, TableView):
      docType = widget.docType
      self.comm.changeTable.emit(docType, '', '')
      self.comm.changeSidebar.emit('')
