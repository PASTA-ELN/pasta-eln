""" Widget that shows the content of project in a electronic labnotebook """
from __future__ import annotations
import logging
import os
from enum import Enum
from typing import Any
from anytree import Node, PreOrderIter
from anytree.search import findall_by_attr
from PySide6.QtCore import QItemSelectionModel, QModelIndex, Qt, Slot
from PySide6.QtGui import QAction, QResizeEvent, QStandardItem, QStandardItemModel
from PySide6.QtWidgets import QFrame, QHBoxLayout, QInputDialog, QLabel, QMenu, QTextEdit, QVBoxLayout, QWidget
from ...addons import callAddOn
from ...backend_worker.worker import Task
from ...constants import DO_NOT_RENDER
from ...text_tools.handle_dictionaries import doc2markdown
from ..details.context import DetailContext, DetailOrigin
from ..form.form import Form
from ..gui_actions import action
from ..gui_communicate import Communicate
from ..gui_style import SPACE, Button, ButtonStyle, Label, Widget
from ..message_dialog import showMessage
from ..palette import nameColor
from .project_tree_view import TreeView


class Project(Widget):
  """ Widget that shows the content of project in a electronic labnotebook """
  def __init__(self, comm:Communicate):
    """Initialize the project widget and connect it to shared communication state

    Args:
      comm (Communicate): Shared communication object
    """
    super().__init__()
    self.comm = comm
    self.comm.changeProject.connect(self.change)
    self.comm.changeDetails.connect(self.onDetailsChanged)
    self.comm.backendThread.worker.beSendHierarchy.connect(self.onGetData)
    self.comm.backendThread.worker.beSendDoc.connect(self.onGetDoc)
    self.hierarchy = Node('__none__')
    self.docProj:dict[str,Any] = {}
    self.projID = ''
    self.docIDHighlight = ''
    self.detailsDocID = ''
    self.showAll = self.comm.configuration['uiState']['showHiddenProjectTreeItems']

    self.mainL = QVBoxLayout()
    self.setLayout(self.mainL)
    self.tree :TreeView | None             = None
    self.model:QStandardItemModel | None   = None
    self._modelItemChangedConnected        = False
    self.isDropping                        = False                 # only a drop moves items, not e.g. folding
    self.allDetails:QTextEdit | None       = None
    self.actHideDetail                     = QAction()
    self.actionFoldAll                     = QAction()
    self.showDetailsAll                    = False             # if all items of this project are in full view
    self.btnAddSubfolder:Button | None     = None
    self.btnMore:        Button | None     = None
    self.btnVisibility:  Button | None     = None
    self.lineSep = 20
    self.metaRole = Qt.ItemDataRole.UserRole + 1


  @Slot(Node, dict)
  def onGetData(self, hierarchy:Node, doc:dict[str,Any]) -> None:
    """
    Callback function to handle the received data

    Args:
      hierarchy (Node): hierarchy of the project
      doc (pd.DataFrame): DataFrame containing table
    """
    if doc:
      self.docProj = doc
    self.hierarchy = hierarchy
    self.paint()


  @Slot(dict)
  def onGetDoc(self, doc:dict[str,Any]) -> None:
    """Keep the names in the hierarchy up-to-date, e.g. after a folder was renamed; the tree updates itself

    Args:
      doc (dict): document sent by backend
    """
    for node in findall_by_attr(self.hierarchy, doc.get('id'), name='id'):
      node.name = doc['name']


  @Slot(str, str)
  def change(self, projID:str, docID:str) -> None:
    """ Change project to projID and docID
    Args:
      projID (str): project ID
      docID (str): document ID
    """
    self.docIDHighlight = docID
    self.projID = projID
    self.comm.uiRequestHierarchy.emit(projID, self.showAll)


  def paint(self) -> None:
    """
    What happens when user clicks to change project that is shown
    """
    if self.isHidden() and 'PYTEST_CURRENT_TEST' not in os.environ:
      return
    self._clearProjectWidgets()
    logging.debug('ProjectView elements at 1: %i',self.mainL.count())
    selectedIndex = None
    self.model = QStandardItemModel()
    self.tree = TreeView(self, self.comm, self.model)
    self.model.setParent(self.tree)
    # self.tree.setSelectionBehavior(QAbstractItemView.SelectRows)
    # self.tree.setSelectionMode(QAbstractItemView.SingleSelection)
    self.model.itemChanged.connect(self.modelChanged)
    self._modelItemChangedConnected = True
    self.tree.selectionModel().currentChanged.connect(self.onTreeSelectionChanged)
    self.tree.sameItemClicked.connect(self.onTreeSameItemClicked)
    rootItem = self.model.invisibleRootItem()
    #Populate model body of change project: start recursion
    if self.hierarchy is None:
      self.mainL.addWidget(self.tree)
      return
    if self.hierarchy.name == '__ERROR_in_getHierarchy__':
      showMessage(self, 'Project hierarchy error', 'There is an error in the project hierarchy: a parent of a node is incorrect.', 'Critical')
      return
    for node in PreOrderIter(self.hierarchy, maxlevel=2):
      if node is None or node.is_root:                                                        # Project header
        self.paintProjectHeader()
      else:
        rootItem.appendRow(self.iterateTree(node))
    # collapse / expand depending on stored value
    # by iterating each leaf, and converting item and index
    root = self.model.invisibleRootItem()
    self.setExpandedState(root)
    if selectedIndex is not None:
      self.tree.selectionModel().select(selectedIndex, QItemSelectionModel.Select)
      self.tree.setCurrentIndex(selectedIndex)
    self.mainL.addWidget(self.tree)
    logging.debug('ProjectView elements at 4: %i',self.mainL.count())
    if self.hierarchy is not None and len(self.hierarchy.children)>0 and self.btnAddSubfolder is not None:
      self.btnAddSubfolder.setVisible(False)
    self.tree.expanded.connect(self.onTreeExpanded)
    self.tree.collapsed.connect(self.onTreeCollapsed)
    if self.docIDHighlight:
      self.tree.scrollToDoc(self.docIDHighlight)
      self.docIDHighlight = ''                                                         # reset after scrolling
    return


  def paintProjectHeader(self) -> None:
    """
    Paint header of page
    """
    if not self.docProj:
      return
    # TOP LINE includes name on left, buttons on right
    topLineW = QWidget(self)
    topLineL = QHBoxLayout(topLineW)
    topLineL.setSpacing(SPACE.M)
    topLineL.setContentsMargins(0, 0, 0, 0)
    self.mainL.addWidget(topLineW)
    hidden, menuTextHidden = ('     \U0001F441', 'Show project') \
                       if [b for b in self.docProj['branch'] if False in b['show']] else ('', 'Hide project')
    titleColor = nameColor(self.docProj.get('tags', []))
    style=f'color: {titleColor.name()};' if titleColor else ''
    topLineL.addWidget(Label(self.docProj['name']+hidden, 'h2', style=style))
    showStatus = '(All items shown)' if self.showAll else '(Hidden items not shown)'
    topLineL.addWidget(QLabel(showStatus))
    topLineL.addStretch(1)
    # buttons in top line
    self.btnAddSubfolder = Button('Add child folder', self, Command.ADD_CHILD, topLineL,
                                  icon='ri.folder-add-line', style=ButtonStyle.HIGHLIGHTED)
    self.btnVisibility = Button('View', self, layout=topLineL,
                                icon='ri.eye-line', style=ButtonStyle.PRIMARY)
    visibilityMenu = QMenu(self)
    self.actHideDetail = action('Compact project header',self, [Command.SHOW_PROJ_DETAILS],visibilityMenu)
    menuTextItems = 'Hide hidden items' if self.showAll else 'Show hidden items'
    self.showDetailsAll = all(node.gui[0] for node in self.hierarchy.descendants)
    minimizeItems = 'Compact view' if self.showDetailsAll else 'Full view'
    action( menuTextItems,    self, [Command.HIDE_SHOW_ITEMS],  visibilityMenu)
    action( menuTextHidden,   self, [Command.HIDE],             visibilityMenu)
    self.actionFoldAll     = action( minimizeItems,    self, [Command.SHOW_DETAILS],     visibilityMenu)
    self.btnVisibility.setMenu(visibilityMenu)
    self.btnMore = Button('More', self, layout=topLineL,
                          icon='ri.more-fill', style=ButtonStyle.PRIMARY)
    moreMenu = QMenu(self)
    action('Edit project',              self, Command.EDIT,            moreMenu, icon='ri.edit-2-fill')
    action('Scan project',              self, Command.SCAN,            moreMenu, icon='fa5s.search')
    # “Details” is the name of the Details pane; keep its capitalization here
    action('Show project in Details',   self, Command.SHOW_IN_DETAILS, moreMenu, icon='ri.information-line')
    projectGroup = self.comm.configuration['projectGroups'][self.comm.projectGroup]
    if projectAddOns := projectGroup.get('addOns',{}).get('project',''):
      for label, description in sorted(projectAddOns.items(), key=lambda item: item[1].casefold()):
        action(description, self, [Command.ADD_ON, label], moreMenu)
    self.btnMore.setMenu(moreMenu)

    self.allDetails = QTextEdit(self)
    self.allDetails.setMarkdown(doc2markdown(self.docProj, DO_NOT_RENDER, self.comm.getDataHierarchyNode(['x0'])))
    if not self.comm.configuration['uiState']['showProjectDetails']:
      self.allDetails.hide()
      self.actHideDetail.setText('Full project header')
    self.allDetails.resizeEvent = self.commentResize                                            # type: ignore
    bgColor = f"background-color: {self.comm.palette.getThemeColor('background', 'base')};"
    fgColor = self.comm.palette.get('secondaryText', 'color')
    self.allDetails.setStyleSheet(f"border: none; padding: 0px; {bgColor} {fgColor}")
    self.allDetails.setReadOnly(True)
    self.allDetails.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
    self.allDetails.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
    self.mainL.addWidget(self.allDetails)
    if sum(node.docType[0].startswith('x') for node in PreOrderIter(self.hierarchy)) <= 5:
      hint = 'Drag files onto a folder to add them.'
      if not self.hierarchy.children:
        hint = 'Add a child folder, then drag files onto it.'
      hintLabel = QLabel(hint)
      hintLabel.setAlignment(Qt.AlignmentFlag.AlignCenter)
      hintLabel.setFrameShape(QFrame.Shape.StyledPanel)
      hintLabel.setStyleSheet(
          f'padding: {SPACE.M}px; border: 1px solid {self.comm.palette.getThemeColor("primary", "base")}; '
          f'background-color: {self.comm.palette.getThemeColor("background", "popup")};')
      self.mainL.addWidget(hintLabel)
    self.commentResize(None)
    return


  def execute(self, command: Command | list[Any]) -> None:
    """
    Event if user clicks button in the center

    Args:
      command (Command | list[Any]): command emitted by a button or menu action
    """
    commandType = command if isinstance(command, Command) else command[0]
    payload = [] if isinstance(command, Command) else command[1:]
    if commandType is Command.ADD_FILES:
      # alternative to file-manager use+scan and to drag-and-drop: user selects files and they are then insert
      folders = [node for node in PreOrderIter(self.hierarchy) if node.docType[0].startswith('x')]
      labels = ['/'.join(node.name for node in (*node.ancestors, node)) for node in folders]
      labels = [f'{label}   ({node.fPath})' if labels.count(label)>1 else label for label, node in zip(labels, folders)]
      selectedFolder = self.projID                                             # use project id as the default
      # if the user has selected another folder, use that as default
      if self.tree is not None and self.tree.currentIndex().isValid():
        item = self.model.itemFromIndex(self.tree.currentIndex()) if self.model is not None else None
        if item is not None and item.data()['docType'][0].startswith('x'):
          selectedFolder = item.data()['hierStack'].split('/')[-1]
      current = next((index for index, node in enumerate(folders) if node.id == selectedFolder), 0)
      label, accepted = QInputDialog.getItem(self, 'Add files', 'Copy files into folder', labels, current, False)
      if accepted:
        folder = folders[labels.index(label)]
        self.comm.uiRequestTask.emit(Task.DROP_EXTERNAL,
                                    {'docID': folder.id, 'items': payload[0], 'addToExisting': False})
    elif commandType is Command.EDIT:
      self.comm.formDoc.emit({'id':self.docProj['id']})
      self.change(self.projID,'')
      self.comm.changeSidebar.emit('redraw')
    elif commandType is Command.SHOW_IN_DETAILS:
      self.comm.changeDetails.emit(DetailContext(self.projID, origin=DetailOrigin.PROJECT))
    elif commandType is Command.SCAN:
      self.comm.uiRequestTask.emit(Task.SCAN, {'docID':self.projID, 'folderID':self.projID})
      self.comm.changeProject.emit(self.projID,'')
    elif commandType is Command.SHOW_PROJ_DETAILS:
      self.comm.saveUIState(showProjectDetails=not self.comm.configuration['uiState']['showProjectDetails'])
      if self.allDetails is not None and self.allDetails.isHidden():
        self.allDetails.show()
        self.actHideDetail.setText('Compact project header')
      elif self.allDetails is not None:
        self.allDetails.hide()
        self.actHideDetail.setText('Full project header')
    elif commandType is Command.HIDE:
      self.comm.uiRequestTask.emit(Task.HIDE_SHOW, {'docID':self.projID})
      self.comm.uiRequestHierarchy.emit(self.projID, self.showAll)
      self.comm.changeSidebar.emit('')
    elif commandType is Command.SHOW_DETAILS and self.tree is not None:
      def recursiveRowIteration(index:QModelIndex) -> None:
        """Visit descendants of a tree index and apply the current row action

        Args:
          index (QModelIndex): Parent index whose child rows should be traversed
        """
        for subRow in range(self.tree.model().rowCount(index)):                     # type: ignore[union-attr]
          subIndex = self.tree.model().index(subRow,0, index)                       # type: ignore[union-attr]
          subItem  = self.tree.model().itemFromIndex(subIndex)                      # type: ignore[union-attr]
          meta = subItem.data(self.metaRole)
          if not isinstance(meta, dict):
            continue
          docID    = meta['hierStack'].split('/')[-1]
          gui      = meta['gui']
          gui[0]   = not self.showDetailsAll
          subItem.setData({ **meta, **{'gui':gui}}, self.metaRole)
          self.comm.uiRequestTask.emit(Task.SET_GUI, {'docID':docID, 'gui':gui})
          recursiveRowIteration(subIndex)
      recursiveRowIteration(self.tree.model().index(-1,0))
      self.showDetailsAll = not self.showDetailsAll
      self.actionFoldAll.setText('Compact view' if self.showDetailsAll else 'Full view')
    elif commandType is Command.HIDE_SHOW_ITEMS:
      self.showAll = not self.showAll
      self.comm.saveUIState(showHiddenProjectTreeItems=self.showAll)
      self.comm.uiRequestHierarchy.emit(self.projID, self.showAll)
    elif commandType is Command.ADD_CHILD:
      self.addFolderAndEdit([self.projID])
      self.comm.uiRequestHierarchy.emit(self.projID, self.showAll)

    elif commandType is Command.ADD_ON:
      callAddOn(payload[0], self.comm, self.projID, self)
    else:
      logging.error('Project menu unknown: %s',command, exc_info=True)
    return


  def addFolderAndEdit(self, hierStack:list[str]) -> None:
    """Create a new folder below ``hierStack``; its edit form opens once the backend created it.

    Args:
      hierStack (list[str]): hierarchy stack of the parent
    """
    self.comm.backendThread.worker.beSendDoc.connect(self.onNewFolder)
    self.comm.uiRequestTask.emit(Task.ADD_DOC, {'hierStack':hierStack, 'docType':'x1', 'doc':{'name':'new item'}})
    return


  @Slot(dict)
  def onNewFolder(self, doc:dict[str,Any]) -> None:
    """Open the form for the newly created folder; delete the folder if the user cancels.
    - must be a method of a GUI-thread QObject: a plain function would run in the backend thread

    Args:
      doc (dict): document sent by backend; unrelated docs are ignored
    """
    if doc.get('name')!='new item' or not doc.get('id','').startswith('x'):
      return
    self.comm.backendThread.worker.beSendDoc.disconnect(self.onNewFolder)
    form = Form(self.comm, {'id':doc['id']})
    if form.exec() == 0 and 'id' in form.doc:                         # no id: user saved via 'Duplicate item'
      self.comm.uiRequestTask.emit(Task.DELETE_DOC, {'docID':doc['id'], 'stack':''})
    self.comm.uiRequestHierarchy.emit(self.projID, self.showAll)      # folder has its name now or was deleted
    return


  def _clearProjectWidgets(self) -> None:
    """Disconnect and delete old project widgets on the GUI thread"""
    if self.tree is not None:
      try:
        self.tree.selectionModel().currentChanged.disconnect(self.onTreeSelectionChanged)
      except (RuntimeError, TypeError):
        pass
      try:
        self.tree.sameItemClicked.disconnect(self.onTreeSameItemClicked)
      except (RuntimeError, TypeError):
        pass
      try:
        self.tree.expanded.disconnect(self.onTreeExpanded)
      except (RuntimeError, TypeError):
        pass
      try:
        self.tree.collapsed.disconnect(self.onTreeCollapsed)
      except (RuntimeError, TypeError):
        pass
    if self.model is not None and self._modelItemChangedConnected:
      try:
        self.model.itemChanged.disconnect(self.modelChanged)
      except (RuntimeError, TypeError):
        pass
      self._modelItemChangedConnected = False
    while self.mainL.count():
      item = self.mainL.takeAt(0)
      widget = None if item is None else item.widget()
      if widget is not None:
        widget.deleteLater()
    self.tree = None
    self.model = None
    self.allDetails = None


  def commentResize(self, event:QResizeEvent | None) -> None:
    """ called if comment is resized because widget initially/finally knows its size
    - comment widget height fits the rendered text, hence no scrollbars
    """
    if self.allDetails is None:
      return
    if event is not None:                                        # None: direct call after painting the header
      QTextEdit.resizeEvent(self.allDetails, event)                       # let QTextEdit re-wrap to new width
    height = int(self.allDetails.document().size().height())
    self.allDetails.setFixedHeight(height+2*self.allDetails.frameWidth())
    return


  @Slot(QModelIndex)
  def onTreeExpanded(self, index:QModelIndex) -> None:
    """Persist the expanded state of a folder item
      Args:
        index (QModelIndex): model index associated with the event
    """
    self.actionExpandCollapse(index, True)


  @Slot(QModelIndex)
  def onTreeCollapsed(self, index:QModelIndex) -> None:
    """Persist the collapsed state of a folder item
      Args:
        index (QModelIndex): model index associated with the event
    """
    self.actionExpandCollapse(index, False)


  @Slot(QModelIndex, QModelIndex)
  def onTreeSelectionChanged(self, current:QModelIndex, _:QModelIndex) -> None:
    """Show the selected project item in the shared details pane
      Args:
        current (QModelIndex): newly selected model index
    """
    if not current.isValid():                                # hide details when user clicks in between leaves
      self.comm.changeDetails.emit(DetailContext())
      return
    meta = current.data(self.metaRole)
    docID = meta['hierStack'].split('/')[-1]
    self.comm.changeDetails.emit(DetailContext(docID, meta['hierStack'], DetailOrigin.PROJECT))


  @Slot(object)
  def onDetailsChanged(self, context:DetailContext) -> None:
    """Track in this project.py the document currently shown in the shared details pane
      Args:
        context (DetailContext): Details-pane context
    """
    self.detailsDocID = context.docID


  @Slot(QModelIndex)
  def onTreeSameItemClicked(self, index:QModelIndex) -> None:
    """Toggle details when the current project item is clicked again
    -'' = close when self.detailsDocID == docID
    - docID = open else
    Args:
      index (QModelIndex): model index associated with the event
    """
    docID = index.data(self.metaRole)['hierStack'].split('/')[-1]
    self.comm.changeDetails.emit(DetailContext() if self.detailsDocID == docID
                      else DetailContext(docID, index.data(self.metaRole)['hierStack'], DetailOrigin.PROJECT))


  def setExpandedState(self, node:QStandardItem) -> None:
    """ Recursive function to set the expanded state of nodes

    Args:
      node (QStandardItem): node to process
    """
    if self.model is None or self.tree is None:
      return
    for iRow in range(node.rowCount()):
      item = node.child(iRow)
      data = item.data(self.metaRole)
      if data['hierStack'].split('/')[-1][0]=='x':
        index = self.model.indexFromItem(item)
        self.tree.setExpanded(index, data['gui'][1])
      self.setExpandedState(item)
    return


  def actionExpandCollapse(self, index:QModelIndex, flag:bool) -> None:
    """ Action upon expansion or collapsing of folder (showing its children)

    Args:
      index (QModelIndex): index that send the signal
      flag (bool): true=expand=show-children, false=collapse=hide-children
    """
    if self.model is None:
      return
    meta = index.data(self.metaRole)
    if not isinstance(meta, dict):
      return
    gui  = [meta['gui'][0]]+[flag]
    docID = meta['hierStack'].split('/')[-1]
    self.model.itemFromIndex(index).setData({ **meta, **{'gui':gui}}, self.metaRole)
    self.comm.uiRequestTask.emit(Task.SET_GUI, {'docID':docID, 'gui':gui})
    return


  def modelChanged(self, item:QStandardItem) -> None:
    """
    Autocalled after drag-drop and other changes, record changes to backend and database directly

    Args:
      item (QStandardItem): item changed, new location
    """
    meta = item.data(self.metaRole)
    if not self.isDropping or not isinstance(meta, dict):
      return
    self.isDropping = False                                         # first change of a drop is the moved item
    # gather old information
    stackOld = meta['hierStack'].split('/')[:-1]
    docID    = meta['hierStack'].split('/')[-1]
    childOld = meta['childNum']
    # gather new information
    stackNew = []                                                                             #create reversed
    currentItem = item
    while currentItem.parent() is not None:
      currentItem = currentItem.parent()
      metaParent = currentItem.data(self.metaRole)
      docIDj = metaParent['hierStack'].split('/')[-1]
      stackNew.append(docIDj)
    stackNew = [self.projID] + stackNew[::-1]                                      #add project id and reverse
    childNew = item.row()
    logging.debug('Change project: docID %s | old stack %s child %i | new stack %s child %i'\
                  , docID, str(stackOld), childOld, str(stackNew), childNew)
    self.comm.uiRequestTask.emit(Task.MOVE_LEAVES, {'docID':docID, 'stackOld':stackOld, 'stackNew':stackNew,
                                                    'childOld':childOld, 'childNew':childNew, 'showAll':self.showAll,
                                                    'fileName':meta['fPath'].split('/')[-1]})
    self.docIDHighlight = docID
    self.comm.uiRequestHierarchy.emit(self.projID, self.showAll)# locations of this item and its children are new
    return


  def iterateTree(self, nodeHier:Node) -> QStandardItem:
    """
    Recursive function to translate the hierarchical node into a tree-node

    Args:
      nodeHier (Anytree.Node): anytree node

    Returns:
      QtTreeWidgetItem: tree node
    """
    #prefill docID
    hierStack = '/'.join([i.id for i in nodeHier.ancestors]+[nodeHier.id])
    gui = nodeHier.gui
    nodeTree = QStandardItem(nodeHier.name)
    nodeTree.setData({'hierStack':hierStack, 'docType':nodeHier.docType, 'gui':gui, 'childNum':nodeHier.childNum,
                      'fPath':nodeHier.fPath}, self.metaRole)
    if nodeHier.id[0]=='x' or nodeHier.fPath == '*':
      nodeTree.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable | Qt.ItemIsDragEnabled | Qt.ItemIsDropEnabled)# type: ignore
    else:
      nodeTree.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable | Qt.ItemIsDragEnabled)          # type: ignore
    children = []
    for childHier in nodeHier.children:
      childTree = self.iterateTree(childHier)
      children.append(childTree)
    if children:
      nodeTree.appendRows(children)
    return nodeTree


class Command(Enum):
  """ Commands used in this file """
  EDIT              = 1
  SHOW_IN_DETAILS   = 2
  SCAN              = 3
  HIDE              = 4
  SHOW_PROJ_DETAILS = 5
  HIDE_SHOW_ITEMS   = 6
  SHOW_DETAILS      = 7
  ADD_CHILD         = 8
  ADD_ON            = 10
  ADD_FILES         = 11
