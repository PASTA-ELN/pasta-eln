""" New/Edit dialog (dialog is blocking the main-window, as opposed to create a new widget-window)"""
from __future__ import annotations
import copy
import json
import logging
import re
from enum import Enum
from pathlib import Path
from typing import Any
import pandas as pd
from PySide6.QtCore import QSize, Qt, QTimer, Slot
from PySide6.QtGui import QKeyEvent, QRegularExpressionValidator
from PySide6.QtWidgets import (QComboBox, QDialog, QFormLayout, QHBoxLayout, QInputDialog, QLabel, QLayout, QLineEdit,
                               QMenu, QMessageBox, QScrollArea, QSizePolicy, QSplitter, QTextEdit, QVBoxLayout, QWidget)
from ...addons import callAddOn
from ...backend_worker.sqlite import MAIN_ORDER
from ...backend_worker.worker import Task
from ...constants import SQLiteTranslationDict, minimalDocInForm
from ...text_tools.string_changes import createDirName, markdownEqualizer
from .._context_menu import CommandMenu, executeContextMenu, initContextMenu
from ..gui_actions import action
from ..gui_communicate import Communicate
from ..gui_style import SPACE, Button, ButtonStyle, Label, image, shortcut
from ..message_dialog import showMessage
from .flow_layout import FlowLayout
from .form_section import FormSection
from .text_editor import TextEditor


class TagComboBox(QComboBox):
  """Editable combobox where Enter confirms a tag and does not trigger the dialog's default button"""
  def keyPressEvent(self, event: QKeyEvent) -> None:
    """Handle key press and consume Enter/Return

    Args:
      event (QKeyEvent): key event
    """
    super().keyPressEvent(event)
    if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
      event.accept()


class Form(QDialog):
  """ New/Edit dialog (dialog is blocking the main-window, as opposed to create a new widget-window)"""
  def __init__(self, comm:Communicate, doc:dict[str,Any]):
    """
    Initialization

    Args:
      comm (Communicate): Shared communication object
      doc (dict):  document to change / create
    """
    super().__init__()
    self.comm = comm

    # get data into shape
    self.doc:dict[str,Any] = copy.deepcopy(doc)
    self.hierStack: list[str] | None = self.doc.pop('_hierStack', None)
    self.allDocIDs = self.doc.get('_ids', [self.doc['id']] if 'id' in self.doc else [])
    self.allDocIDsCopy = list(self.allDocIDs)
    self.flagNewDoc = 'id' not in self.doc and '_ids' not in self.doc
    self.groupEdit = '_ids' in self.doc
    self.allowDocTypeChange = self.doc.get('id',' ')[0] != 'x'
    if len(self.allDocIDs)>1:                                                                   #if group edit
      self.allowDocTypeChange = all(docID[0] != 'x' for docID in self.allDocIDs)
    self.allowDocTypeChange = self.allowDocTypeChange and not self.flagNewDoc
    self.allowProjectChange = doc['type'][0]!='x0' if self.flagNewDoc else True              # allow to change
    if self.hierStack is not None:
      self.allowProjectChange = False
    self.allowProjectUnassign = True # samples can get unassigned, folders can change but cannot be unassigned

    # GUI elements
    if self.flagNewDoc:
      self.setWindowTitle('Create new item')
    else:
      self.setWindowTitle('Edit item')
    self.setMinimumSize(QSize(800, 600))
    self.mainL = QVBoxLayout(self)
    self.mainL.setContentsMargins(SPACE.M, SPACE.M, SPACE.M, SPACE.M)
    self.mainL.setSpacing(SPACE.S)
    self.visibilityText = QLabel()

    self.splitter = QSplitter(Qt.Orientation.Horizontal)                                 # filled during paint
    self.splitter.setHandleWidth(10)
    self.splitter.setContentsMargins(0, 0, 0, 0)
    self.mainL.addWidget(self.splitter, stretch=2)

    # Button box: uncommon commands live in More
    buttonLineW = QWidget()
    buttonLineL = QHBoxLayout(buttonLineW)
    buttonLineL.setContentsMargins(0, SPACE.S, 0, 0)
    buttonLineL.addWidget(self.visibilityText)
    buttonLineL.addStretch()
    moreButton = Button('More', self, layout=buttonLineL, icon='ri.more-fill', style=ButtonStyle.PRIMARY)
    moreMenu = QMenu(self)
    moreButton.setMenu(moreMenu)
    action('Add key-value pair', self, Command.FORM_ADD_KV, moreMenu)
    action('Show advanced fields', self, Command.SHOW_ADVANCED, moreMenu)
    if not self.flagNewDoc:                                                                  #existing dataset
      self.duplicateAction = action('Duplicate item', self, Command.FORM_SAVE_DUPL, moreMenu)
      self.duplicateAction.setVisible(False)                                             # until item is known
    self.cancelBtn = Button('Cancel', self, Command.FORM_CANCEL, buttonLineL, tooltip='Discard changes')
    self.saveBtn = Button('Save', self, Command.FORM_SAVE, buttonLineL, tooltip='Save changes',
                          style=ButtonStyle.HIGHLIGHTED)
    self.saveShortcut = shortcut('Ctrl+Return', self, lambda: self.execute(Command.FORM_SAVE))
    if self.flagNewDoc:                                                                           #new dataset
      self.saveNextBtn = Button('Save && Next', self, Command.FORM_SAVE_NEXT, buttonLineL,
                                tooltip='Save this and handle next')
    self.mainL.addWidget(buttonLineW)
    self.setStyleSheet(f"QLineEdit, QComboBox {{ {self.comm.palette.get('secondaryText', 'color')} }}")

    #GUI elements, filled later
    self.tagsBarMainW                         = QWidget()
    self.gradeChoices                         = QComboBox()
    self.tagsBarSubL:QLayout|None             = None
    self.otherChoices                         = QComboBox()
    self.keyValueListW                        = QWidget()
    self.keyValueListL:QFormLayout|None       = None
    self.keyValueLabel                        = QLabel()
    self.projectComboBox                      = QComboBox()
    self.skipKeys  = ['image','metaVendor','metaUser','dataHash','extractorHash','._projectID','._ids','.name','.elnIdentifier']
    self.keyLabels: list[QLineEdit]           = []
    self.values:    list[QLineEdit]           = []
    self.imageL:QLayout|None                  = None
    self.dataHierarchyNode:list[dict[str,str]]= [{}]
    self.advancedSection: FormSection | None  = None
    self.formsL:list[QLayout]                 = []
    self.allUserElements:list[tuple[str,str]] = []
    self.docTypeComboBox                      = QComboBox()
    self.checkThreadTimer                     = QTimer(self)
    self.tagsAllList: list[str] = []
    self.comboBoxDocTypeList:dict[str, list[QComboBox]] = {}               # docType: comboBoxes linking to it
    self.projectTableData:pd.DataFrame|None = None
    self.showAdvanced = False
    self.autosavePath = Path.home()/'.pastaELN.temp'
    self.unsaved:dict[str,Any] = {}                       # entries to restore when onGetData painted the form

    # Request data
    if not self.flagNewDoc:
      self.comm.backendThread.worker.beSendDoc.connect(self.onGetData)    # do not wait for data if not needed
    self.comm.backendThread.worker.beSendTable.connect(self.onGetTable)               # tags, docTypes to link
    for docID in self.allDocIDs:
      self.comm.uiRequestDoc.emit(docID)
    self.comm.uiRequestTable.emit('_tags_','', True)
    self.comm.uiRequestTable.emit('x0','', True)

    # do main paint before including autosave
    self.paint()

    # setup Autosave, start it and paint form
    if self.autosavePath.is_file():
      content = json.loads(self.autosavePath.read_text(encoding='utf-8'))
      if (autosaveKey := ' '.join(sorted(self.allDocIDsCopy))) in content:
        ret = QMessageBox.information(self, 'Restore unsaved changes?', 'Unsaved changes were found from a form that '+
                  'closed unexpectedly. Do you want to restore them?\nIf not, they will be removed.',
                QMessageBox.StandardButton.No | QMessageBox.StandardButton.Yes,
                QMessageBox.StandardButton.Yes)
        if ret==QMessageBox.StandardButton.Yes:
          self.unsaved = content[autosaveKey]
          if not self.allDocIDs:                                        # else: restored once the data arrived
            self.restoreEntries(self.unsaved)
        del content[autosaveKey]
      self.autosavePath.write_text(json.dumps(content, ensure_ascii=False), encoding='utf-8')
    self.checkThreadTimer.setInterval(1*60*1000)                                                       # 1 min
    self.checkThreadTimer.timeout.connect(self.autosave)
    self.checkThreadTimer.start()
    self.finished.connect(self._cleanup)


  @Slot(dict)
  def onGetData(self, doc:dict[str,Any]) -> None:
    """
    Get data from the backend

    Args:
      doc (dict):  document to change / create
    """
    if not doc or doc.get('id') not in self.allDocIDs:                 # ignore docs this form did not request
      return
    self.allDocIDs.remove(doc['id'])
    if not self.groupEdit:                                                   # also if data is requested again
      self.doc = doc
    else:
      intersection = set(self.doc).intersection(set(doc))
      #remove keys that should not be group edited and build dict
      intersection = intersection.difference({'branch', 'user', 'client', 'metaVendor', 'dataHash', 'extractorHash', 'id', 'type',
                         'metaUser', 'rev', 'name', 'dateCreated', 'dateModified', 'image', 'gui', ''})
      docType = list(self.doc['type'])
      self.doc = {i:'' for i in intersection}
      self.doc['tags'] = []
      self.doc['type'] = docType
    self.allowProjectChange = self.allowProjectChange and self.doc['type'][0]!='x0'# none of the items can be a project
    if doc['branch'][0]['path']:
      self.allowProjectUnassign = False
    if len(self.allDocIDs)==0:
      self.paint()
      self.restoreEntries(self.unsaved)
      self.unsaved = {}
      self.setEnabled(True)


  def _fillProjectComboBox(self, data: pd.DataFrame) -> None:
    """Replace the project selector contents with projects from a data frame

    Args:
      data (pd.DataFrame): Table containing the project names and docIDs to display
    """
    selected = self.projectComboBox.currentData()                                       # None if first filled
    self.projectComboBox.clear()
    if self.groupEdit:
      self.projectComboBox.addItem('- no change -',    userData='')
    elif self.allowProjectUnassign:
      self.projectComboBox.addItem('- not assigned -', userData='NONE')
    for iDocID, iName in data[['id','name']].values.tolist():             # add all projects incl. the present
      self.projectComboBox.addItem(iName, userData=iDocID)
      stack = self.doc.get('branch',[{}])[0].get('stack', [])
      proj  = stack[0] if stack else ''
      if iDocID in (self.doc.get('_projectID',''), proj):
        self.projectComboBox.setCurrentIndex(self.projectComboBox.count()-1)
    if selected is not None and self.projectComboBox.findData(selected) >= 0:
      self.projectComboBox.setCurrentIndex(self.projectComboBox.findData(selected))


  @Slot(pd.DataFrame, str)
  def onGetTable(self, data:pd.DataFrame, docType:str) -> None:
    """
    - Get tags from the backend
    - get list of projects and other docTypes and fill the comboBoxes

    Args:
      data (pd.DataFrame):  DataFrame containing tags
      docType (str): document type
    """
    if docType == '_tags_':
      self.tagsAllList = data['tag'].unique()
      self.updateTagsBar()
      return
    if docType == 'x0':
      self.projectTableData = data
      self._fillProjectComboBox(data)
    for iComboBox in self.comboBoxDocTypeList.get(docType, []):
      value = iComboBox.currentData()
      iComboBox.clear()
      iComboBox.addItem('- no link -', userData='')
      for iDocID, iName in data[['id','name']].values.tolist():
        iComboBox.addItem(iName, userData=iDocID)
      if iComboBox.findData(value) < 0:                                           # linked item does not exist
        iComboBox.addItem(f'- please select (was: {value}) -', userData=value)
      iComboBox.setCurrentIndex(iComboBox.findData(value))


  def paint(self) -> None:
    """ Paint the form with all the elements """
    if 'type' not in self.doc:
      return
    if '_attachments' in self.doc:
      del self.doc['_attachments']
    for i in reversed(range(self.splitter.count())):                        # remove all widgets from splitter
      widget = self.splitter.widget(i)
      if widget is not None:
        widget.setParent(None)
    self.comboBoxDocTypeList = {}                                                  # reset comboBoxDocTypeList
    self.allUserElements     = []
    self.keyLabels           = []
    self.values              = []
    self.doc = copy.deepcopy(minimalDocInForm) | self.doc
    self.projectComboBox = QComboBox()
    if self.projectTableData is not None:
      self._fillProjectComboBox(self.projectTableData)
    if self.flagNewDoc:
      self.doc['name'] = ''
    if 'branch' in self.doc:                                                      # same file is the same item
      self.duplicateAction.setVisible(all(branch['path'] is None for branch in self.doc['branch']))
      visibilityIcon = all(all(branch['show']) for branch in self.doc['branch'])
      self.visibilityText.setText('' if visibilityIcon else 'Hidden')

    # Image preview and scrollable sectioned editor
    if 'image' in self.doc:
      imageWSA = QScrollArea()
      imageWSA.setWidgetResizable(True)
      imageW = QWidget()
      self.imageL = QVBoxLayout(imageW)
      self.imageL.setContentsMargins(SPACE.S, SPACE.S, SPACE.S, SPACE.S)
      width= self.comm.configuration['GUI']['imageSizeDetails'] if hasattr(self.comm,'configuration') else 300
      image(self.doc['image'], self.imageL, anyDimension=width)
      if 'id' in self.doc:
        imageW.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        imageW.customContextMenuRequested.connect(lambda pos: initContextMenu(self, pos))
      imageWSA.setWidget(imageW)
      self.splitter.addWidget(imageWSA)
      self.setMinimumWidth(1100)
      self.setMinimumHeight(600)
    else:
      self.setMinimumWidth(600)

    bodyW = QWidget()
    bodyL = QVBoxLayout(bodyW)
    bodyL.setContentsMargins(0, 0, 0, 0)
    bodyL.setSpacing(SPACE.S)
    editorScroll = QScrollArea(widgetResizable=True)
    editorScroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
    editorScroll.setWidget(bodyW)
    self.splitter.addWidget(editorScroll)
    if 'image' in self.doc:
      # Start image forms evenly split; the user can still drag the handle afterwards
      self.splitter.setStretchFactor(0, 1)
      self.splitter.setStretchFactor(1, 1)
      self.splitter.setSizes([1, 1])

    # create data hierarchy node: data structure
    dataHierarchyNodeRaw = self.comm.getDataHierarchyNode(self.doc['type'])
    self.dataHierarchyNode = copy.deepcopy([dict(i) for i in dataHierarchyNodeRaw])
    keysDataHierarchy = [f"{i['class']}.{i['name']}" for i in self.dataHierarchyNode]
    keysDocOrg = [[str(x) for x in (f'{k}.{k1}' for k1 in self.doc[k])] if isinstance(self.doc[k], dict) else [f'.{k}']
               for k in self.doc if k not in MAIN_ORDER+['branch','qrCodes','tags']]
    for keyInDocNotHierarchy in {i for row in keysDocOrg for i in row}.difference(keysDataHierarchy):
      group = keyInDocNotHierarchy.split('.')[0]
      key = keyInDocNotHierarchy.split('.')[1]
      if not key:
        continue
      idx = len([1 for i in self.dataHierarchyNode if i['class']==group])
      self.dataHierarchyNode.append({'docType': self.doc['type'][0], 'class':group, 'idx':str(idx), 'name':key,
                                     'list':'', 'mandatory':'', 'unit':''})
    #TODO: TEMPORARY CHECK: REMOVE 2026
    allKeys = {'docType', 'class', 'idx', 'name', 'unit', 'mandatory', 'list'}
    if any(allKeys.difference(i.keys()) for i in self.dataHierarchyNode):
      #mask = [allKeys.difference(i.keys()) for i in self.dataHierarchyNode]
      raise ValueError('dataHierarchyNode is not complete. Missing keys')
    # END TEMPORARY CHECK

    groups = {i['class'] for i in self.dataHierarchyNode}.difference({'metaVendor','metaUser'})
    orderedGroups = [''] + sorted(groups.difference({''}))
    self.formsL = []

    # Create a stable, vertically scrollable section for every hierarchy group
    for group in orderedGroups:
      section = FormSection('General' if group == '' else group, expanded=group == '')
      bodyL.addWidget(section)
      self.formsL.append(section.formL)
      dataframe = pd.DataFrame(self.dataHierarchyNode)
      dataframe = dataframe[dataframe['class']==group]
      dataframe = dataframe.sort_values('idx')
      sectionHasTextArea = False
      for row in dataframe.itertuples(index=False):
        key = f"{group}.{row.name}"
        defaultValue = self.doc['qrCodes'] if key=='.qrCodes' and 'qrCodes' in self.doc else \
                       self.doc.get(group, {}).get(row.name, ('','','',''))#tags, name, comment are handled separately
        elementName = f"key_{len(self.allUserElements)}"

        # case list
        if key == '.name' and not self.groupEdit:
          setattr(self, elementName, QLineEdit(self.doc.get('name','')))
          getattr(self, elementName).setValidator(QRegularExpressionValidator('[\\w\\ .-]+'))
          nameW = QWidget()
          nameL = QHBoxLayout(nameW)
          nameL.setContentsMargins(0, 0, 0, 0)
          nameL.setSpacing(SPACE.S)
          nameL.addWidget(getattr(self, elementName))
          filenameIndicator = QLabel('ℹ')
          filenameIndicator.setStyleSheet('font-size: 14pt;')
          nameL.addWidget(filenameIndicator, alignment=Qt.AlignmentFlag.AlignTop)
          section.formL.addRow('Name', nameW)
          self.allUserElements.append(('name','LineEdit'))
          getattr(self, elementName).textChanged.connect(self.updateFilenameIndicator)
          self.updateFilenameIndicator()
        elif key in self.skipKeys or (key == '.content' and self.groupEdit):            #skip non desired ones
          continue
        elif key == '.tags':
          self.tagsBarMainW = QWidget()
          tagsBarMainL = QHBoxLayout(self.tagsBarMainW)
          tagsBarMainL.setContentsMargins(0, 0, 0, 0)
          tagsBarMainL.setSpacing(SPACE.S)
          self.gradeChoices = QComboBox()                                     #part/combobox that shows grades
          self.gradeChoices.setMaximumWidth(95)
          self.gradeChoices.setStyleSheet('padding: 3px;')
          self.gradeChoices.setIconSize(QSize(0,0))
          self.gradeChoices.addItems(['none','\u2605','\u2605'*2,'\u2605'*3,'\u2605'*4,'\u2605'*5])
          gradeTag = [i for i in self.doc['tags'] if re.match(r'^_\d$', i)]
          gradeTagStr = '\u2605'*int(gradeTag[0][1]) if gradeTag else ''
          self.gradeChoices.setCurrentText(gradeTagStr)
          tagsBarMainL.addWidget(self.gradeChoices)
          tagsBarMainL.addWidget(QLabel('Tags:'))
          tagsBarSubW = QWidget()
          flow = FlowLayout(spacing=5)
          flow.setContentsMargins(0, 7, 0, 0)
          tagsBarSubW.setLayout(flow)
          tagsBarSubW.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
          self.tagsBarSubL = flow
          tagsBarMainL.addWidget(tagsBarSubW)
          self.otherChoices = TagComboBox()                           #part/combobox that allow user to select
          self.otherChoices.setToolTip('Select a tag or type a new one')
          self.otherChoices.setEditable(True)
          self.otherChoices.setMinimumWidth(80)
          self.otherChoices.setValidator(QRegularExpressionValidator('[a-zA-Z]\\w{1,12}'))
          self.otherChoices.setIconSize(QSize(0,0))
          self.otherChoices.setInsertPolicy(QComboBox.InsertPolicy.InsertAtBottom)
          self.otherChoices.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
          tagsBarMainL.addWidget(self.otherChoices)
          section.formL.addRow(QLabel('Rating & tags:' + ('\n(replace existing)' if self.groupEdit else '')),
                               self.tagsBarMainW)
          self.allUserElements.append(('tags',''))
          self.updateTagsBar()
          self.otherChoices.currentIndexChanged.connect(self.addTag)   #connect to slot after painting is done

        elif key in ['.comment', '.content']:
          sectionHasTextArea = True
          key = key[1:]
          labelW = QWidget()
          labelL = QVBoxLayout(labelW)
          labelL.setContentsMargins(0, 0, 0, 0)
          labelL.setSpacing(SPACE.S)
          labelL.addWidget(QLabel(key.capitalize()))
          Button('Preview', self, [Command.PREVIEW, key], labelL, checkable=True)
          projectGroup = self.comm.configuration['projectGroups'][self.comm.projectGroup]
          if 'form' in projectGroup.get('addOns',{}) and projectGroup['addOns']['form']:
            Button('Auto', self, [Command.AUTO_COMMENT, key], labelL)
          rightSideW = QWidget()
          rightSideW.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
          rightSideL = QVBoxLayout(rightSideW)
          rightSideL.setContentsMargins(0, 0, 0, 0)
          rightSideL.setSpacing(SPACE.S)
          setattr(self, f'buttonBarW_{key}', QWidget())
          getattr(self, f'buttonBarW_{key}').hide()
          buttonBarL = QHBoxLayout(getattr(self, f'buttonBarW_{key}'))
          buttonBarL.setContentsMargins(0, 0, 0, 0)
          for name, tooltip in [['bold','Bold text'],['italic','Italic text'],['list-ul','Bullet list'],\
                                      ['list-ol','Numbered list']]:
            Button(name.replace('list-', ''), self, [Command.BUTTON_BAR, name, key], buttonBarL, tooltip=tooltip)
          for i in range(1,4):
            Button(f'H{i}', self, [Command.BUTTON_BAR, f'heading{str(i)}', key], buttonBarL, tooltip=f'Heading {i}')
          rightSideL.addWidget(getattr(self, f'buttonBarW_{key}'))
          textStr = self.doc.get(key, '')
          if key == 'content' and 'branch' in self.doc:
            for branch in self.doc['branch']:
              if branch['path'] is not None and branch['path'].endswith('.md'):
                with open(self.comm.basePath/branch['path'], encoding='utf-8') as fIn:
                  textStr = fIn.read()
          for k,v in SQLiteTranslationDict.items():
            textStr = textStr.replace(v,k)
          textEditor = TextEditor(textStr, self.comm.configuration['GUI']['spellcheckLanguage'])
          inputBackground = self.comm.palette.getThemeColor('background', 'input')
          textEditor.setStyleSheet(f'background-color: {inputBackground};')
          setattr(self, f'textEdit_{key}', textEditor)
          getattr(self, f'textEdit_{key}').setAccessibleName(key)
          getattr(self, f'textEdit_{key}').textChanged.connect(self.textChanged)
          setattr(self, f'textShow_{key}', QTextEdit())
          getattr(self, f'textShow_{key}').setMarkdown(markdownEqualizer(textStr))
          getattr(self, f'textShow_{key}').setReadOnly(True)
          splittedEditor = QSplitter()
          splittedEditor.setSizePolicy(QSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding))
          splittedEditor.addWidget(getattr(self, f'textEdit_{key}'))
          splittedEditor.addWidget(getattr(self, f'textShow_{key}'))
          getattr(self, f'textShow_{key}').hide()
          rightSideL.addWidget(splittedEditor)
          section.formL.addRow(labelW, rightSideW)
          self.allUserElements.append((key, 'comment'))
        elif isinstance(defaultValue, list):                                 #list of items, qrCodes in sample
          if len(defaultValue)>0 and isinstance(defaultValue[0], str):
            setattr(self, elementName, QLineEdit(' '.join(defaultValue)))
            self.allUserElements.append((key,'LineEdit'))
            section.formL.addRow(QLabel(key), getattr(self, elementName))
          else:
            logging.info('Cannot display value of key=%s: %s. Write unknown value for docID=%s',
                         key, str(defaultValue), self.doc['id'])
        elif (isinstance(defaultValue, tuple) and len(defaultValue)==4 and isinstance(defaultValue[0], str)) or \
              isinstance(defaultValue, str):                                                  #string or tuple
          dataHierarchyItem = [i for i in self.dataHierarchyNode if i['class']==group and f"{i['class']}.{i['name']}"==key]
          if len(dataHierarchyItem)!=1:
            raise ValueError('more than one dataHierarchyItem')
          label = dataHierarchyItem[0]['name']
          if isinstance(defaultValue, str):
            value = defaultValue
          else:                                                                                         #tuple
            value = defaultValue[0]
            label += f' [{defaultValue[1]}]' if defaultValue[1] is not None and defaultValue[1]!='' else \
                     f' [{dataHierarchyItem[0]["unit"]}]' if dataHierarchyItem[0]['unit']!='' else \
                     ''
            label += '' if defaultValue[3] is None or defaultValue[3]=='' else f'&nbsp;<b><a href="{defaultValue[3]}">&uArr;</a></b>'
          if dataHierarchyItem[0]['list']:                                                    #choice dropdown
            setattr(self, elementName, QComboBox())
            if ',' in dataHierarchyItem[0]['list']:                             #dataHierarchy-defined choices
              choices = [choice.strip() for choice in dataHierarchyItem[0]['list'].split(',')]
              if value not in choices:                             # userData is saved, if nothing is selected
                getattr(self, elementName).addItem('- no change -' if self.groupEdit else '- please select -' if not value
                                                   else f'- please select (was: {value}) -', userData=value)
              getattr(self, elementName).addItems(choices)
              getattr(self, elementName).setCurrentText(value)
            else:                                                                        #choice among docType
              listDocType = dataHierarchyItem[0]['list'] or dataHierarchyItem[0]['docType']
              if listDocType not in self.comboBoxDocTypeList:                 # request table once per docType
                self.comboBoxDocTypeList[listDocType] = []
                self.comm.uiRequestTable.emit(listDocType, '', True)
              getattr(self, elementName).addItem('', userData=value)                     # until table arrives
              self.comboBoxDocTypeList[listDocType].append(getattr(self, elementName))
            self.allUserElements.append((key,'ComboBox'))
          else:
            setattr(self, elementName, QLineEdit(value))
            self.allUserElements.append((key,'LineEdit'))
          if key not in [f"{i['class']}.{i['name']}" for i in dataHierarchyNodeRaw]:
            formLabelW = Label(label, 'h3', None, self.formLabelClicked, key)
          else:
            formLabelW = Label(label, 'h3', None)
          formLabelW.setOpenExternalLinks(True)
          formLabelW.setTextInteractionFlags(Qt.TextInteractionFlag.LinksAccessibleByMouse)
          section.formL.addRow(formLabelW, getattr(self, elementName))
        else:
          logging.warning('dialogForm: unknown value type. key:%s, type:%s', key, type(defaultValue))
        if group in self.doc and row.name in self.doc[group]:
          del self.doc[group][row.name]
          if not self.doc[group]:
            del self.doc[group]
      if group == '':
        # individual key-value items
        self.keyValueListW = QWidget()
        self.keyValueListL = QFormLayout(self.keyValueListW)
        self.keyValueListL.setContentsMargins(0, 0, 0, 0)
        self.keyValueListL.setSpacing(SPACE.S)
        self.keyValueListW.hide()
        self.keyValueLabel = QLabel('Key-value pairs')
        self.keyValueLabel.hide()
        section.formL.addRow(self.keyValueLabel, self.keyValueListW)
      if sectionHasTextArea:
        bodyL.setStretch(bodyL.indexOf(section), 1)
    self.paintAdvancedSection(bodyL)
    bodyL.addStretch()


  def paintAdvancedSection(self, bodyLayout: QVBoxLayout) -> None:
    """Add infrequent project and item-type controls after the regular metadata
    Args:
      bodyLayout (QVBoxLayout): layout to add section to
    """
    self.advancedSection = FormSection('Advanced', expanded=True)
    self.advancedSection.setVisible(self.showAdvanced)
    bodyLayout.addWidget(self.advancedSection)
    advancedLayout = self.advancedSection.formL
    if self.allowProjectChange:
      advancedLayout.addRow('Project', self.projectComboBox)
    if self.allowDocTypeChange:
      self.docTypeComboBox = QComboBox()
      self.docTypeComboBox.addItem('- no change -', userData='')
      for key, value in self.comm.docTypesTitles.items():
        if not key.startswith('x'):
          self.docTypeComboBox.addItem(value['title'], userData=key)
      self.docTypeComboBox.addItem('_UNIDENTIFIED_', userData='-')
      advancedLayout.addRow('Item type', self.docTypeComboBox)


  def updateFilenameIndicator(self) -> None:
    """Show the filename indicator when every stored path differs from the edited name"""
    if ('name', 'LineEdit') not in self.allUserElements:
      return
    nameInput = getattr(self, f"key_{self.allUserElements.index(('name', 'LineEdit'))}")
    filenameIndicator = nameInput.parentWidget().layout().itemAt(1).widget()
    paths = [branch['path'] for branch in self.doc.get('branch', [])]
    if not paths or any(path is None for path in paths):
      filenameIndicator.hide()
      return
    filenames = [Path(path).name for path in paths]
    if self.doc['type'][0].startswith('x'):
      differs = any(createDirName(self.doc, branch['child'], Path(branch['path']).parent,
                                  self.comm.basePath).casefold() != filename.casefold()
                    for branch, filename in zip(self.doc['branch'], filenames))
    else:
      name = nameInput.text().casefold()
      differs = all(re.sub(r'^\d{3}_', '', filename).casefold() != name for filename in filenames)
    filenameIndicator.setVisible(differs)
    filenameIndicator.setToolTip('The local filename is:\n' +
                                 '\n'.join(filenames) if differs else '')


  def formLabelClicked(self, _:str, key:str) -> None:
    """ Form label clicked to allow to edit the key
    Args:
      key (str): key that was clicked
    """
    if len(self.allDocIDsCopy)==1:
      res, ok = QInputDialog.getText(self, 'Edit key', 'Enter new key. The key is renamed immediately, also if you cancel the form.')
      if ok:
        keyNew = f"{key.split('.')[0]}.{res.strip()}"
        if not re.fullmatch(r'\w+', res.strip(), re.ASCII) or \
            keyNew.removeprefix('.') in [k.removeprefix('.') for k,_ in self.allUserElements]:
          showMessage(self, 'Item validation error', 'The key was not renamed. Use a new key that only has letters, numbers and _')
          return
        self.comm.uiSendSQL.emit([{'type':'one', 'cmd':'UPDATE properties SET key=? WHERE key=? AND id=?',
                                   'list':[keyNew, key, self.allDocIDsCopy[0]]}])
        self.unsaved = self.currentEntries()
        self.unsaved[keyNew] = self.unsaved.pop(key)
        self.allDocIDs = list(self.allDocIDsCopy)
        self.setEnabled(False)                                                               # until onGetData
        self.comm.uiRequestDoc.emit(self.allDocIDs[0])
    return


  def currentEntries(self) -> dict[str,Any]:
    """ Everything the user can enter in the form, also unsaved changes

    Returns:
      dict: values of the elements by key; keys starting with '_' are not in allUserElements
    """
    entries:dict[str,Any] = {'_rating':self.gradeChoices.currentText(),
                             '_pairs':[[key.text(), value.text()] for key, value in zip(self.keyLabels, self.values)]}
    if self.showAdvanced:
      entries |= {'_project':self.projectComboBox.currentData(), '_docType':self.docTypeComboBox.currentData()}
    for idx, (key, guiType) in enumerate(self.allUserElements):
      if key == 'tags':
        entries[key] = list(self.doc['tags'])
      elif guiType == 'comment':
        entries[key] = getattr(self, f'textEdit_{key}').toPlainText()
      elif guiType == 'ComboBox':
        data = getattr(self, f'key_{idx}').currentData()  # docID of link, or stored value if nothing selected
        entries[key] = getattr(self, f'key_{idx}').currentText() if data is None else data
      else:                                                                                 #normal text field
        entries[key] = getattr(self, f'key_{idx}').text().strip()
    return entries


  def restoreEntries(self, entries:dict[str,Any]) -> None:
    """ Put entries back into the painted form

    Args:
      entries (dict): from currentEntries, possibly of a form with other elements
    """
    for idx, (key, guiType) in enumerate(self.allUserElements):
      if key not in entries:
        continue
      if key == 'tags':
        self.doc['tags'] = entries[key]
        self.updateTagsBar()
      elif guiType == 'comment':
        editor = getattr(self, f'textEdit_{key}')
        if editor.toPlainText() != entries[key]:
          editor.setPlainText(entries[key])
          editor.document().setModified(True)                          # setPlainText resets it; save needs it
      elif guiType == 'ComboBox':
        comboBox = getattr(self, f'key_{idx}')
        if (index := max(comboBox.findData(entries[key]), comboBox.findText(entries[key]))) >= 0:
          comboBox.setCurrentIndex(index)
        elif comboBox.itemText(0)=='':                      # linked items not here yet: onGetTable selects it
          comboBox.setItemData(0, entries[key])
      else:
        getattr(self, f'key_{idx}').setText(entries[key])
    self.gradeChoices.setCurrentText(entries.get('_rating', ''))
    for pair in entries.get('_pairs', []):
      self.execute(Command.FORM_ADD_KV)
      self.keyLabels[-1].setText(pair[0])
      self.values[-1].setText(pair[1])
    if '_project' in entries:
      self.execute(Command.SHOW_ADVANCED)
      for comboBox, value in ((self.projectComboBox, entries['_project']), (self.docTypeComboBox, entries['_docType'])):
        if comboBox.findData(value) >= 0:
          comboBox.setCurrentIndex(comboBox.findData(value))


  def autosave(self, store:bool=True) -> None:
    """ Store entries in the temporary file, or remove those stored earlier

    Args:
      store (bool): store; else only remove
    """
    if self.comm.configuration['GUI']['autosave'] == 'No' if store else not self.autosavePath.is_file():
      return
    content = json.loads(self.autosavePath.read_text(encoding='utf-8')) if self.autosavePath.is_file() else {}
    autosaveKey = ' '.join(sorted(self.allDocIDsCopy))
    content.pop(autosaveKey, None)
    if store:
      content[autosaveKey] = self.currentEntries()
    self.autosavePath.write_text(json.dumps(content, ensure_ascii=False), encoding='utf-8')
    return


  def reject(self) -> None:
    """ Cancel, Escape and window button: discard. Only if autosave is on, offer to store the entries """
    if self.comm.configuration['GUI']['autosave'] == 'Yes':
      ret = QMessageBox.critical(self, 'Unsaved changes?', 'You will lose the entered changes. Do you want to '+
        'save everything to a temporary location?',
        QMessageBox.StandardButton.Cancel | QMessageBox.StandardButton.No | QMessageBox.StandardButton.Yes,
        QMessageBox.StandardButton.No)
      if ret==QMessageBox.StandardButton.Cancel:
        return
      self.autosave(ret==QMessageBox.StandardButton.Yes)
    super().reject()


  def execute(self, command: Command | list[Any]) -> None:
    """
    Event if user clicks button

    Args:
      command (Command | list[Any]): command and optional payload
    """
    commandType = command if isinstance(command, Command) else command[0]
    payload = [] if isinstance(command, Command) else command[1:]
    if isinstance(command, list) and isinstance(commandType, CommandMenu):
      executeContextMenu(self, command)
      if commandType in (CommandMenu.HIDE, CommandMenu.CHANGE_EXTRACTOR):
        self.unsaved = self.currentEntries()
        self.allDocIDs = list(self.allDocIDsCopy)
        self.setEnabled(False)                          # until onGetData: a save would undo the new extractor
        self.comm.uiRequestDoc.emit(self.allDocIDs[0])

    elif commandType is Command.BUTTON_BAR:
      cursor = getattr(self, f'textEdit_{payload[1]}').textCursor()
      lines  = cursor.selectedText().split('\u2029')            # Qt's line separator; without selection: ['']
      if payload[0] in ('bold','italic'):
        mark = '**' if payload[0] == 'bold' else '*'
        text = '\n'.join(f'{mark}{line}{mark}' if line else '' for line in lines) if cursor.hasSelection() else f'{mark}TEXT{mark}'
      elif payload[0] in ('list-ul','list-ol'):
        mark = '-' if payload[0] == 'list-ul' else '1.'
        text = '\n' + '\n'.join(f'{mark} {line}' for line in (lines if cursor.hasSelection() else ['item 1','item 2']))
      else:
        text = '#' * int(payload[0][-1]) + ' ' + ('\n'.join(lines) if cursor.hasSelection() else 'Heading\n')
      cursor.insertText(text)

    elif commandType is Command.PREVIEW:
      preview = getattr(self, f'textShow_{payload[0]}')
      preview.setVisible(not preview.isVisible())
      getattr(self, f'buttonBarW_{payload[0]}').setVisible(preview.isVisible())

    elif commandType is Command.SHOW_ADVANCED:
      self.showAdvanced = True
      if self.advancedSection is not None:
        self.advancedSection.show()

    elif commandType is Command.AUTO_COMMENT:
      if (reply := callAddOn('form_auto', self.comm, self.doc, self)) is not None:
        cursor = getattr(self, f'textEdit_{payload[0]}').textCursor()
        cursor.clearSelection()                                             # do not replace the selected text
        cursor.insertText(f'\n{"-"*20}\n{reply}\n{"-"*20}\n')

    elif commandType is Command.FORM_CANCEL:
      self.reject()

    elif commandType in (Command.FORM_SAVE, Command.FORM_SAVE_NEXT, Command.FORM_SAVE_DUPL):
      # tag that is still typed
      tagInput = self.otherChoices.lineEdit()
      if tagInput is not None and tagInput.hasAcceptableInput() and tagInput.text() not in self.doc['tags']:
        self.doc['tags'].append(tagInput.text())
        self.updateTagsBar()
      # check everything before anything is changed
      keyValueList = [] if self.keyValueListL is None else \
                     [self.keyValueListL.itemAt(i).widget().text() for i in range(self.keyValueListL.count())]# type: ignore[union-attr]
      keyValues = [(k,v) for k,v in zip(keyValueList[::2], keyValueList[1::2]) if k and v]
      usedKeys  = [key.removeprefix('.') for key,_ in self.allUserElements] + [k for k,_ in keyValues]
      if doubleKeys := sorted({k for k,_ in keyValues if usedKeys.count(k)>1}):
        showMessage(self, 'Item validation error', f'These keys exist already: {", ".join(doubleKeys)}. '
                    'Change the existing entry or use another key.')
        return
      mandatory = {(i['class'], i['name']) for i in self.dataHierarchyNode if i['mandatory']=='T'}
      missing   = []
      for idx, (key, guiType) in enumerate(self.allUserElements):
        group, subItem = key.split('.', 1) if '.' in key else ('', key)
        if key == 'tags':
          value = ' '.join(i for i in self.doc['tags'] if not re.match(r'^_\d$', i))
        elif key in ('comment','content'):
          value = getattr(self, f'textEdit_{key}').toPlainText()
        elif guiType == 'ComboBox':
          value = getattr(self, f'key_{idx}').currentText()
          value = '' if value.startswith('- ') else value                                   # nothing selected
        else:
          value = getattr(self, f'key_{idx}').text()
        if (group, subItem) in mandatory and not value.strip():
          missing.append(subItem)
      if missing and not self.groupEdit:                                   # group edit: empty means no change
        showMessage(self, 'Item validation error', f'Please fill in the mandatory: {", ".join(missing)}.')
        return
      self.checkThreadTimer.stop()
      self.autosave(False)

      # loop through all the subitems
      # rating
      rating = self.gradeChoices.currentText()
      self.doc['tags'] = [i for i in self.doc['tags'] if not re.match(r'^_\d$', i)]   # filter out old ratings
      if rating != 'none':
        self.doc['tags'].append(f'_{len(rating)}')
      for idx, (key, guiType) in enumerate(self.allUserElements):
        elementName = f"key_{idx}"
        valueOld = self.doc.get(key, '')
        if key=='name':
          self.doc['name'] = getattr(self, elementName).text().strip()
        elif key == 'tags':                                                            #tags are already saved
        #     'image', 'metaVendor', 'metaUser' or not hasattr(self, f'key_{key}') and not hasattr(self, f'textEdit_{key}')):
          continue
        elif key == '.qrCodes':
          self.doc['qrCodes'] = getattr(self, elementName).text().split()
        elif key == 'comment':
          self.doc[key] = self.textEdit_comment.toPlainText().strip()             # type: ignore[attr-defined]
        elif key == 'content':
          if self.textEdit_content.document().isModified():                       # type: ignore[attr-defined]
            self.doc[key] = self.textEdit_content.toPlainText()                   # type: ignore[attr-defined]
            for branch in self.doc.get('branch', []):
              if branch['path'] is not None and branch['path'].endswith('.md'):
                with open(self.comm.basePath/branch['path'], 'w', encoding='utf-8') as fOut:
                  fOut.write(self.doc['content'])
                logging.debug('Wrote new content to %s',branch['path'])
              elif branch['path'] is not None:
                showMessage(self, 'Information', 'Updated the database but not the local file, since PASTA-ELN cannot write this format')
        elif isinstance(valueOld, list):                     #items that are comma separated in the text-field
          self.doc[key] = getattr(self, elementName).text().strip().split(' ')
        elif isinstance(valueOld, str):
          if guiType=='ComboBox':
            dataNew = getattr(self, elementName).currentData()# docID of link, or stored value if nothing selected
            self.doc[key] = getattr(self, elementName).currentText() if dataNew is None else dataNew
          else:                                                                             #normal text field
            self.doc[key] = getattr(self, elementName).text().strip()
        # elif valueOld is None and key in self.doc:  #important entry, set to empty string
        #   self.doc[key]=''
        #   print('Is this really needed?')
        else:
          logging.error('Unknown value type %s %s',key, valueOld, exc_info=True)
      # ---- if project changed: only branch save; remaining data still needs saving
      if self.hierStack is not None:
        newProjID = self.hierStack
      elif self.doc['type'][0] == 'x0':
        newProjID = []
      else:
        newProjID = [self.projectComboBox.currentData()] if self.projectComboBox.currentData() else []
      # ---- if docType changed: save; no further save to db required ----
      if self.docTypeComboBox.currentData() != '' and self.docTypeComboBox.currentData() is not None:
        self.doc['type'] = self.docTypeComboBox.currentData().split('/')

      docBackup = copy.deepcopy(self.doc)                                           # for duplicate, save&next
      self.doc |= {f'.{k}':v for k,v in keyValues}         # not in backup: next item uses the pairs on screen
      if self.groupEdit:                                                                        # group update
        if 'name' in self.doc:
          del self.doc['name']
        if not self.doc['tags']:
          del self.doc['tags']                                # remove empty tags to not overwrite already set
        if not self.docTypeComboBox.currentData():             # keep each item's own (sub)type unless changed
          del self.doc['type']
        self.doc = {k:v for k,v in self.doc.items() if v} | {'_groupEdit':True}       # filter out empty items
        for docID in self.allDocIDsCopy:
          self.comm.uiRequestTask.emit(Task.EDIT_DOC, {'doc':self.doc|{'id':docID}, 'newProjID':newProjID})
      elif 'id' in self.doc:                                                          # default update on item
        self.comm.uiRequestTask.emit(Task.EDIT_DOC, {'doc':self.doc, 'newProjID':newProjID})
      else:                                                                               # create new dataset
        if newProjID==['NONE']:
          newProjID = []
        self.comm.uiRequestTask.emit(Task.ADD_DOC, {'hierStack':newProjID, 'docType':'/'.join(self.doc['type']),
                                                    'doc':self.doc})
      self.doc = docBackup
      #!!! NO updates / redraw here since one does not know from where form came
      # e.g. sequential edit cannot have redraw here
      if commandType in [Command.FORM_SAVE_NEXT, Command.FORM_SAVE_DUPL]:
        if commandType is Command.FORM_SAVE_DUPL and 'id' in self.doc:
          self.doc['_unitsOf'] = self.doc['id']                                 # duplicate has the same units
          self.allDocIDsCopy = []                                          # form shows a new item from now on
        for delKey in [i for i in self.doc if i.startswith('meta') or         # these belong to the saved item
                       i in ('id','branch','externalId','dateCreated','dateSync')]:
          del self.doc[delKey]
        if commandType is Command.FORM_SAVE_NEXT:
          self.comm.changeTable.emit(self.doc['type'][0], '', '')
        else:                                                                 # show duplicate in project view
          self.doc.pop('qrCodes', None)                                  # a code belongs to one physical item
          if ('.qrCodes','LineEdit') in self.allUserElements:
            getattr(self, f"key_{self.allUserElements.index(('.qrCodes','LineEdit'))}").clear()
          self.comm.uiRequestHierarchy.emit(self.comm.projectID,
                                            self.comm.configuration['uiState']['showHiddenProjectTreeItems'])
        self.checkThreadTimer.start()
      else:
        self.accept()                                                                                   #close
        self.close()

    elif commandType is Command.FORM_ADD_KV and self.keyValueListL is not None:
      self.keyValueLabel.show()
      self.keyValueListW.show()
      self.keyLabels.append(QLineEdit(''))
      self.keyLabels[-1].setPlaceholderText('key')
      self.keyLabels[-1].setToolTip('Key (leave empty to remove key-value pair)')
      self.keyLabels[-1].setValidator(QRegularExpressionValidator('[a-zA-Z0-9_]+'))
      self.values.append(QLineEdit(''))
      self.values[-1].setPlaceholderText('value')
      self.keyValueListL.addRow(self.keyLabels[-1], self.values[-1])

    else:
      logging.error('Unknown Command %s', command, exc_info=True)
    return


  def textChanged(self) -> None:
    """
    Text changed in editor -> update the display on the right
    """
    key = self.sender().accessibleName()                                                        # type: ignore
    getattr(self, f'textShow_{key}').setMarkdown(markdownEqualizer(getattr(self, f'textEdit_{key}').toPlainText()))
    return

  def delTag(self, _:str, tag:str) -> None:
    """
    Clicked button to delete tag
    Args:
      tag (str): tag to remove
    """
    self.doc['tags'].remove(tag)
    self.updateTagsBar()
    return

  def addTag(self, tag:str|int) -> None:
    """
    Clicked to add tag. Since one needs to use indexChanged to allow the user to enter text, that delivers a int. To allow to differentiate
    between both comboboxes, they cannot be the same (both int), hence grades has to be textChanged

    Args:
      tag (str, int): index (otherTags) or text (grades)
    """
    if isinstance(tag, str):                                                                # text from grades
      if tag!='':
        self.doc['tags'] = [i for i in self.doc['tags'] if not re.match(r'^_\d$', i)]
        self.doc['tags'] += [f'_{len(tag)}']
        self.gradeChoices.setCurrentText('')
    elif tag<1:                                                                   # zero index from other-tags
      return
    else:
      tag = self.otherChoices.currentText()
      if tag not in self.doc['tags']:
        self.doc['tags'] += [tag]
      self.otherChoices.setCurrentText('')
    self.updateTagsBar()
    return

  def updateTagsBar(self) -> None:
    """
    After creation, tag removal, tag addition: update the information on screen
    """
    if self.tagsBarSubL is None:
      return
    #update tags
    for i in reversed(range(self.tagsBarSubL.count())):
      item = self.tagsBarSubL.itemAt(i)
      widget = None if item is None else item.widget()
      if widget is not None:
        widget.setParent(None)
    for tag in sorted(self.doc['tags'] if 'tags' in self.doc else []):
      if not re.match(r'^_\d$', tag):
        Label(tag, 'h3', self.tagsBarSubL, self.delTag, tag, 'click to remove')
    #update choices in combobox
    tagsSet = {i for i in self.tagsAllList if i[0]!='_'}
    newChoicesList = ['']+list(tagsSet.difference([i for i in self.doc['tags'] if i[0]!='_']))
    self.otherChoices.clear()
    self.otherChoices.addItems(sorted(newChoicesList))
    return


  def _cleanup(self, _result: int) -> None:
    """Stop timers and disconnect backend signals when the dialog closes """
    if hasattr(self.comm, 'backendThread') and self.comm.backendThread.worker is not None:
      if not self.flagNewDoc:
        try:
          self.comm.backendThread.worker.beSendDoc.disconnect(self.onGetData)
        except RuntimeError:
          pass
      try:
        self.comm.backendThread.worker.beSendTable.disconnect(self.onGetTable)
      except RuntimeError:
        pass
    self.checkThreadTimer.stop()


class Command(Enum):
  """ Commands used in this file """
  BUTTON_BAR     = 1
  PREVIEW        = 2
  AUTO_COMMENT   = 3
  FORM_SAVE      = 4
  FORM_CANCEL    = 5
  FORM_ADD_KV    = 6
  FORM_SAVE_NEXT = 7
  FORM_SAVE_DUPL = 8
  SHOW_ADVANCED  = 9
