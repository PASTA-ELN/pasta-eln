""" This Widget is the right sidebar that shows the details of the currently selected item """
from __future__ import annotations
import json
import re
from enum import Enum
from pathlib import Path
from typing import Any, Literal, overload
from PySide6.QtCore import QUrl, Slot
from PySide6.QtGui import QDesktopServices, QFontMetrics, Qt
from PySide6.QtWidgets import QHBoxLayout, QMenu, QMessageBox, QScrollArea, QSplitter, QTextEdit, QVBoxLayout, QWidget
from pasta_eln.addons import waitForBackend
from pasta_eln.backend_worker.worker import Task
from pasta_eln.constants import SORTED_DB_KEYS, SQLiteTranslationDict
from pasta_eln.text_tools.string_changes import createDirName
from pasta_eln.ui.details.add_attachment_dialog import AddAttachmentDialog
from pasta_eln.ui.details.attachment_view import AttachmentView
from pasta_eln.ui.details.context import DetailContext, DetailOrigin
from pasta_eln.ui.details.details_hier_item import DetailsHierItem
from pasta_eln.ui.details.relationship_view import RelationshipView
from pasta_eln.ui.details.resize_image import ResizeImage
from pasta_eln.ui.gui_actions import action as addAction
from pasta_eln.ui.gui_communicate import Communicate
from pasta_eln.ui.gui_style import SPACE, Button, ButtonStyle, CollapsibleSection, Label, Widget, clearLayout
from pasta_eln.ui.message_dialog import MessageDialog, showMessage
from pasta_eln.ui.palette import nameColor


class Details(Widget):
  """The right sidebar that shows the details of the currently selected item"""
  ignoreScanMarker = '.pastaELN_ignore'

  def __init__(self, comm: Communicate):
    """Create a details pane on the right-hand side
    Args:
      comm (Communicate): Shared communication object
    """
    super().__init__()
    self.comm = comm
    self.docID = ''
    self.context = DetailContext()
    self.data: dict[str, Any] = {'content': ''}
    self.contentText: QTextEdit | None = None
    self.attachmentSection: CollapsibleSection | None = None

    ### HEADER WIDGETS
    self.titleLabel = Label('', 'h1')
    self.titleLabel.setWordWrap(False)
    self.editButton = Button('Edit', self, Command.EDIT, icon='ri.edit-2-fill', style=ButtonStyle.HIGHLIGHTED)
    self.openButton = Button('View', self,               icon='ri.external-link-line', style=ButtonStyle.PRIMARY)
    self.openMenu = QMenu(self)
    self.openMenu.aboutToShow.connect(self.paintOpenMenu)
    self.openButton.setMenu(self.openMenu)
    self.actionsButton = Button('Actions', self, icon='ri.more-fill', style=ButtonStyle.PRIMARY)
    self.actionsMenu   = QMenu(self)
    self.actionsMenu.aboutToShow.connect(self.paintActionsMenu)
    self.actionsButton.setMenu(self.actionsMenu)

    # Header Layout
    self.headerL = QVBoxLayout()
    self.headerL.addWidget(self.titleLabel)
    self.headerButtonsL = QHBoxLayout()
    self.headerButtonsL.addStretch()
    self.headerButtonsL.addWidget(self.editButton)
    self.headerButtonsL.addWidget(self.openButton)
    self.headerButtonsL.addWidget(self.actionsButton)
    self.headerL.addLayout(self.headerButtonsL)
    self.headerW = QWidget()
    self.headerW.setLayout(self.headerL)

    # Tags TODO
    # INFOS like doctype, status and hierarchy

    # Image/content Preview
    self.contentPreviewL = QVBoxLayout()
    self.contentPreviewL.setContentsMargins(0, 0, 0, 0)
    self.contentPreviewW = QWidget()
    self.contentPreviewW.setLayout(self.contentPreviewL)
    self.relationshipView = RelationshipView(self.comm, self)
    self.relationshipSection = CollapsibleSection('Relationships', self.relationshipView, expanded=False, outlined=True)
    self.relationshipSection.toggle.clicked.connect(self.requestRelationships)

    # Body (Shows all the details of the current item)
    self.bodyL = QVBoxLayout()
    self.bodyL.setContentsMargins(0, 0, 0, 0)
    self.bodyW = QWidget()
    self.bodyW.setLayout(self.bodyL)

    # Detail-Scrollarea (contains body)
    self.scrollarea = QScrollArea(widgetResizable=True)
    self.scrollarea.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
    self.scrollarea.setContentsMargins(0, 0, 0, 0)
    self.scrollarea.setWidget(self.bodyW)
    # Vertical Splitter to resize contentPreview
    self.splitter = QSplitter(Qt.Orientation.Vertical, handleWidth=3)
    self.splitter.addWidget(self.contentPreviewW)
    self.splitter.setStretchFactor(0, 1)
    self.splitter.addWidget(self.scrollarea)
    self.splitter.setStretchFactor(1, 1)
    self.splitter.setSizes([200, self.splitter.size().height() - 200])

    # Main Layout
    self.mainL = QVBoxLayout()
    self.mainL.setContentsMargins(SPACE.M, 0, 0, 0)
    self.mainL.addWidget(self.headerW)
    self.mainL.addWidget(self.splitter, stretch=0)
    self.setLayout(self.mainL)

    # Signals
    self.comm.changeDetails.connect(self.onDetailsChanged)
    self.comm.backendThread.worker.beSendDoc.connect(self.onGetData)


  @Slot(dict)
  def onGetData(self, data: dict[str, Any]) -> None:
    """ Function to handle the received data
    Args:
      data (dict): dictionary containing the document data
    """
    if 'id' in data and data['id'] == self.docID:
      self.data = data
      self.paint()


  @Slot()
  def requestRelationships(self) -> None:
    """Request relationship data when the section is expanded"""
    if self.docID and self.relationshipView.isVisible():
      self.comm.uiRequestRelationships.emit()


  def paint(self) -> None:
    """
    Fill in the things that change between displaying different items
    """
    (self.parentWidget() or self).show()                                             # dock in the main window
    dataHierarchyNode = self.comm.getDataHierarchyNode(self.data['type'])

    # HEADER
    # Show the filename indicator when every stored path differs from the item name
    paths = [branch['path'] for branch in self.data['branch']]
    differs = False
    filenames: list[str] = []
    if paths and all(isinstance(path, str) for path in paths):
      filenames = [Path(path).name for path in paths]
      if self.data['type'][0].startswith('x'):
        differs = any(createDirName(self.data, branch['child'], Path(branch['path']).parent,
                                    self.comm.basePath).casefold() != filename.casefold()
                      for branch, filename in zip(self.data['branch'], filenames))
      else:
        name = self.data['name'].casefold()
        differs = all(re.sub(r'^\d{3}_', '', filename).casefold() != name for filename in filenames)
    sourcePath = self.sourcePath()
    excluded = (self.data['type'][0].startswith('x') and sourcePath is not None
                and (sourcePath / self.ignoreScanMarker).is_file())
    tooltip = 'Folder is excluded from scans.\n\n' if excluded else ''
    if len(self.data['branch']) > 1:
      tooltip += f"Item is stored in {len(self.data['branch'])} locations. Metadata, tags, comments, and preview are shared.\n\n"
    if (differs or len(self.data['branch']) > 1) and filenames:
      tooltip += 'The local filenames are:\n' + '\n'.join(filenames)
    self.titleLabel.setToolTip(f'<span style="font-size: 11pt;">{tooltip.strip()}</span>' if tooltip else '')
    # create name that fits into the space by putting ... in the middle
    titleWidth = self.titleLabel.width() or self.width()
    indicatorWidth = QFontMetrics(self.titleLabel.font()).height()
    if differs:
      titleWidth -= indicatorWidth
    if len(self.data['branch']) > 1:
      titleWidth -= indicatorWidth
    if excluded:
      titleWidth -= indicatorWidth
    fontMetrics = QFontMetrics(self.titleLabel.font())
    fullTitle = self.data['name']
    elidedTitle = fontMetrics.elidedText(fullTitle, Qt.TextElideMode.ElideMiddle, max(0, titleWidth))
    title = (elidedTitle if fontMetrics.horizontalAdvance(elidedTitle) < fontMetrics.horizontalAdvance(fullTitle)
             else fullTitle)
    indicators = ''
    if differs:
      indicators += '<sup><span style="font-size: 24pt;">ℹ</span></sup>'
    if len(self.data['branch']) > 1:
      indicators += '<sup><span style="font-size: 20pt;">⚠</span></sup>'
    if excluded:
      indicators += '<sup><span style="font-size: 20pt;">⊘</span></sup>'
    self.titleLabel.setText(title + indicators)
    titleColor = nameColor(self.data.get('tags', []))
    self.titleLabel.setStyleSheet(f'color: {titleColor.name()};' if titleColor else '')

    self.paintOpenMenu()
    self.openButton.setVisible(not self.openMenu.isEmpty())            # no location, no file: nothing to view

    # BODY
    # clear old items
    self.contentText = None
    clearLayout(self.contentPreviewL)
    self.bodyL.removeWidget(self.relationshipSection)
    clearLayout(self.bodyL)
    self.attachmentSection = None
    self.contentPreviewW.hide()
    # Init the collapsible Items that contain all the details
    detailsItem = DetailsHierItem(self.comm, 'Details', dataHierarchyNode)
    userItem    = DetailsHierItem(self.comm, 'User metadata', dataHierarchyNode)
    vendorItem  = DetailsHierItem(self.comm, 'Vendor metadata', dataHierarchyNode, startCollapsed=True)
    elnItem     = DetailsHierItem(self.comm, 'ELN details', dataHierarchyNode, startCollapsed=True)
    # Populate the Content/Image
    for key in self.data:
      if key == 'name':
        continue
      if key == 'image':
        image = ResizeImage(self.data['image'], self.contentPreviewL)
        sourcePixmap = image.sourcePixmap
        if not sourcePixmap.isNull():
          imageHeight = sourcePixmap.height() * self.contentPreviewW.width() // sourcePixmap.width()
          self.splitter.setSizes([imageHeight, self.splitter.height() - imageHeight])
        self.contentPreviewW.show()
      elif key == 'content':
        self.contentText = QTextEdit()
        self.contentText.setMarkdown(self.data['content'])
        self.contentText.setReadOnly(True)
        self.contentPreviewL.addWidget(self.contentText)
        self.contentPreviewW.show()
        size = min([int(self.contentText.document().size().height()), self.splitter.size().height() // 2])
        self.splitter.setSizes([size, self.splitter.size().height() - size])
      elif key == 'metaVendor':
        vendorItem.addContent('metaVendor', self.data['metaVendor'])
      elif key == 'metaUser':
        userItem.addContent('metaUser', self.data['metaUser'])
      elif key == '_attachments':
        continue
      elif key in SORTED_DB_KEYS:
        elnItem.addContent(key, self.data[key])
      else:
        detailsItem.addContent(key, self.data[key])

    if detailsItem.content:
      self.bodyL.addWidget(detailsItem)
    if userItem.content:
      self.bodyL.addWidget(userItem)
    if vendorItem.content:
      self.bodyL.addWidget(vendorItem)
    attachments = self.data.get('_attachments', [])
    if self.comm.configuration['GUI']['detailsLevel'] == 'Advanced' and attachments:
      attachmentView = AttachmentView(attachments, self, Command.ADD_ATTACHMENT)
      self.attachmentSection = CollapsibleSection('Attachments', attachmentView, expanded=True, outlined=True)
      self.bodyL.addWidget(self.attachmentSection)
    self.bodyL.addWidget(self.relationshipSection)
    if elnItem.content:
      self.bodyL.addWidget(elnItem)
    self.bodyL.addStretch(0)

  def paintOpenMenu(self) -> None:
    """Build navigation and local-file actions for the selected item"""
    self.openMenu.clear()
    if not self.docID:
      return
    if self.context.origin in (DetailOrigin.PROJECT, DetailOrigin.LINK) and not self.data['type'][0].startswith('x'):
      addAction('View in list', self, Command.OPEN_LIST, self.openMenu)
    if self.context.origin in (DetailOrigin.TABLE, DetailOrigin.LINK) and self.currentBranch().get('stack'):
      addAction('View in project', self, Command.OPEN_PROJECT, self.openMenu)
    sourcePath = self.sourcePath()
    if sourcePath is not None:
      self.openMenu.addSeparator()
      if sourcePath.is_file():
        addAction('Open file in another application', self, Command.OPEN_EXTERNAL, self.openMenu)
      addAction('Open folder in file browser', self, Command.OPEN_FOLDER, self.openMenu)


  def paintActionsMenu(self) -> None:
    """Build item actions that are neither editing nor navigation"""
    self.actionsMenu.clear()
    if not self.docID:
      return
    path = self.currentBranch().get('path')
    documentType = self.data.get('type', [''])[0]
    if path and not documentType.startswith('x'):                                           # item with a file
      extractionMenu = self.actionsMenu.addMenu('Extraction')
      extractors = self.comm.configuration['projectGroups'][self.comm.projectGroup].get('addOns', {}).get('extractors', {})
      extensionExtractors = extractors.get(Path(path).suffix.removeprefix('.').lower(), {})
      extractorChoices = {recipe: label for recipe, label in extensionExtractors.items()
                          if recipe.startswith(documentType)}
      for recipe, label in extractorChoices.items():
        addAction(label, self, [Command.RERUN_EXTRACTOR, recipe], extractionMenu)
      if not extractorChoices:
        addAction('Rerun extractors',     self, Command.RERUN_EXTRACTOR,      extractionMenu)
      extractionMenu.addSeparator()
      addAction('Test extraction',        self, Command.TEST_EXTRACTION,      extractionMenu)
      if 'image' in self.data and self.sourcePath() is not None:
        addAction('Save image', self, Command.SAVE_EXTRACTED_IMAGE, extractionMenu)
      self.actionsMenu.addSeparator()
    sourcePath = self.sourcePath()
    if (self.comm.configuration['GUI']['detailsLevel'] == 'Advanced'
        and self.data.get('type', [''])[0].startswith('x')
        and sourcePath is not None and sourcePath.is_dir()):
      markerPath = sourcePath / self.ignoreScanMarker
      label = 'Include folder in scans' if markerPath.is_file() else 'Exclude folder from scans'
      addAction(label, self, Command.TOGGLE_SCAN, self.actionsMenu)
    addAction('Show history', self,  Command.SHOW_HISTORY, self.actionsMenu)
    hidden = any(not branch['show'][-1] for branch in self.data['branch'])
    addAction('Show item' if hidden else 'Hide item', self, Command.HIDE_ITEM, self.actionsMenu)
    addAction('Close Details', self, Command.CLOSE_DETAILS, self.actionsMenu)
    self.actionsMenu.addSeparator()
    addAction('Remove…', self,       Command.REMOVE,       self.actionsMenu)


  def execute(self, command: Command | list[Any]) -> None:
    """Handle commands emitted by the details controls
      Args:
        command (Command | list[Any]): command emitted by the associated control
    """
    commandType = command if isinstance(command, Command) else command[0]
    payload = [] if isinstance(command, Command) else command[1:]
    if commandType is Command.EDIT:
      self.onEditButtonClicked()
    elif commandType is Command.OPEN_PROJECT:
      self.comm.changeProject.emit(self.currentBranch()['stack'][0], self.docID)
    elif commandType is Command.OPEN_LIST:
      self.comm.changeTable.emit(self.data['type'][0], '', self.docID)
    elif commandType is Command.RERUN_EXTRACTOR:
      recipe = payload[0] if payload else ''
      self.comm.uiRequestTask.emit(Task.EXTRACTOR_RERUN, {'docIDs': [self.docID], 'recipe': recipe})
    elif commandType is Command.TEST_EXTRACTION:
      sourcePath = self.sourcePath(False)
      if sourcePath is not None:
        self.comm.uiRequestTask.emit(Task.EXTRACTOR_TEST, {
            'fileName': str(sourcePath), 'style': 'html', 'recipe': '', 'saveFig': ''})
    elif commandType is Command.SAVE_EXTRACTED_IMAGE:
      sourcePath = self.sourcePath()
      if sourcePath is None:
        return
      image = self.data.get('image', '')
      imageType = image[11:14] if isinstance(image, str) and image.startswith('data:image/') and len(image) > 14 and image[14] == ';' \
        else (image[11:15] if isinstance(image, str) and image.startswith('data:image/') else 'svg')
      destination = sourcePath.parent / f'{sourcePath.stem}_PastaExport.{imageType.lower()}'
      # rerun extractor to save at full resolution/quality; self.data['image'] is only a preview
      self.comm.uiRequestTask.emit(Task.EXTRACTOR_TEST, {
        'fileName': str(sourcePath), 'style': 'html', 'recipe': '/'.join(self.data['type']), 'saveFig': str(destination),
      })
    elif commandType in (Command.OPEN_FOLDER, Command.OPEN_EXTERNAL):
      sourcePath = self.sourcePath()
      if sourcePath is None:
        return
      if commandType is Command.OPEN_FOLDER and not sourcePath.is_dir():
        sourcePath = sourcePath.parent
      if not sourcePath.exists():
        errorMsg = f'The path does not exist:\n{sourcePath}'
      elif not QDesktopServices.openUrl(QUrl.fromLocalFile(str(sourcePath))):
        errorMsg = f'The operating system could not open:\n{sourcePath}\n\nCheck the default application for this type.'
      else:
        return
      showMessage(self, 'Could not open', errorMsg, 'Critical')
    elif commandType is Command.TOGGLE_SCAN:
      sourcePath = self.sourcePath()
      if sourcePath is None:
        return
      markerPath = sourcePath / self.ignoreScanMarker
      if markerPath.is_file():
        markerPath.unlink()
      else:
        markerPath.touch()
      self.paint()
    elif commandType is Command.ADD_ATTACHMENT:
      attachments = self.data.get('_attachments', [])
      dialog = AddAttachmentDialog(attachments, self)
      if dialog.exec():
        location, attachmentID, remark = dialog.selectedAttachment()
        self.addAttachment(location, attachmentID, remark)
    elif commandType is Command.SHOW_HISTORY:
      sqlCmd = 'SELECT date, change FROM changes WHERE id=? ORDER BY date DESC'
      try:
        _, df = waitForBackend(self.comm.backendThread.worker.beSendSQL,
                    lambda: self.comm.uiSendSQL.emit([{'type':'get_df', 'cmd':sqlCmd, 'list':[self.docID]}]),
                    lambda cmd, _: cmd == sqlCmd)
      except TimeoutError as error:
        showMessage(self, 'Error', str(error), 'Critical')
        return
      history:dict[str,Any] = {}
      for date, change in df.itertuples(index=False):
        for key, value in json.loads(change).items():
          if key in ('dateModified','client','user'):                                 # change with every save
            continue
          text = '(image)' if key == 'image' else '/'.join(value) if key == 'type' else str(value)
          for new, old in SQLiteTranslationDict.items():
            text = text.replace(old, new)
          history.setdefault(date[:19].replace('T', ' '), []).append(f'{key.removeprefix(".")}: {text}')
      if history:
        MessageDialog(self, 'History: previous values', history, minWidth=600,
                      style='QScrollArea{min-height:400px}').exec()
      else:
        showMessage(self, 'History', 'This item was not changed so far.')
    elif commandType is Command.HIDE_ITEM:
      self.comm.uiRequestTask.emit(Task.HIDE_SHOW, {'docID': self.docID})
      self.comm.changeDetails.emit(DetailContext())
      self.comm.reloadViews.emit()
    elif commandType is Command.REMOVE:
      message = QMessageBox(self)
      message.setWindowTitle('Remove item?')
      message.setText(f'Remove “{self.data["name"]}”?')
      everywhereButton = message.addButton('Remove everywhere', QMessageBox.ButtonRole.DestructiveRole)
      currentButton = None
      if self.context.treeStack:
        currentButton = message.addButton('Remove from current location', QMessageBox.ButtonRole.DestructiveRole)
      message.addButton(QMessageBox.StandardButton.Cancel)
      message.exec()
      if message.clickedButton() in (everywhereButton, currentButton):
        stack = self.context.treeStack if message.clickedButton() is currentButton else ''
        self.comm.uiRequestTask.emit(Task.DELETE_DOC, {'docID': self.docID, 'stack': stack})
        self.comm.changeDetails.emit(DetailContext())
        if stack:
          self.comm.changeProject.emit(stack.split('/')[0], '')
        else:
          self.comm.changeTable.emit(self.data['type'][0], self.comm.projectID, '')
    elif commandType is Command.CLOSE_DETAILS:
      self.comm.changeDetails.emit(DetailContext())                 # all widgets know that details are hidden


  @Slot(object)
  def onDetailsChanged(self, context: DetailContext) -> None:
    """
    What happens when the displayed item changes
    Args:
      context (DetailContext): Document, origin, and optional tree location to display
    """
    self.context = context
    if context.docID:
      self.docID = context.docID
      self.relationshipView.setRootID(self.docID)
      self.requestRelationships()
      self.comm.uiRequestDoc.emit(self.docID)
    else:
      self.docID = ''
      self.relationshipView.setRootID('')
      (self.parentWidget() or self).hide()                                           # dock in the main window


  def addAttachment(self, location: str, attachmentID: str, remark: str) -> None:
    """Request insertion of one immutable instrument attachment history record
      Args:
        location (str): attachment location
        attachmentID (str): attachment document identifier
        remark (str): attachment remark
    """
    self.comm.uiRequestTask.emit(Task.ADD_ATTACHMENT, {'docID': self.docID, 'location': location,
                                                       'attachmentID': attachmentID, 'remark': remark})


  @Slot()
  def onEditButtonClicked(self) -> None:
    """
    What happens, when the edit Button in the Top-right is clicked
    """
    self.comm.formDoc.emit({'id': self.docID})


# overload sourcePath such that type checking is successful and results in less isinstance ifs
  @overload
  def sourcePath(self, onlyLocal: Literal[True] = True) -> Path | None: ...

  @overload
  def sourcePath(self, onlyLocal: Literal[False]) -> Path | str | None: ...

  def sourcePath(self, onlyLocal: bool = True) -> Path | str | None:
    """Return the local source-file path, excluding database-only items
    Args:
      onlyLocal (bool): if to allow remote parts, if true only local paths get a path, and remote get a None
    Returns:
      (Path|str|None): None representing an invalid path, str is representing URLs, Path is
                   representing local files
    """
    path = self.currentBranch().get('path')
    if not path or not isinstance(path, str):
      return None
    if onlyLocal and path.startswith('http'):
      return None
    if not onlyLocal and path.startswith('http'):
      return path
    return self.comm.basePath / path


  def currentBranch(self) -> dict[str, Any]:
    """Return the branch selected in the project tree, or the first branch
      Returns:
        dict[str, Any]: Currently selected branch data
    """
    for branch in self.data.get('branch', []):
      if '/'.join(branch['stack'] + [self.docID]) == self.context.treeStack:
        return branch
    branches = self.data.get('branch', [])
    return branches[0] if branches else {}


class Command(Enum):
  """Commands handled by :class:`Details`"""
  EDIT                 = 1
  OPEN_PROJECT         = 2
  RERUN_EXTRACTOR      = 3
  TEST_EXTRACTION      = 4
  SAVE_EXTRACTED_IMAGE = 5
  OPEN_FOLDER          = 6
  HIDE_ITEM            = 7
  CLOSE_DETAILS        = 8
  OPEN_LIST            = 9
  OPEN_EXTERNAL        = 10
  REMOVE               = 11
  TOGGLE_SCAN          = 12
  ADD_ATTACHMENT       = 13
  SHOW_HISTORY         = 14
