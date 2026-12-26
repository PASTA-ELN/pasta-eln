""" Config tab on project groups: folders and eLabFTW server """
import copy
import json
import logging
import re
import shutil
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any
import qrcode
import requests
from PIL.ImageQt import ImageQt
from PySide6.QtGui import QPixmap, Qt
from PySide6.QtWidgets import (QComboBox, QFileDialog, QGridLayout, QHBoxLayout, QInputDialog, QLabel, QLineEdit,
                               QMessageBox, QSizePolicy, QSpacerItem, QTextEdit, QVBoxLayout, QWidget)
from ...backend_worker.elab_ftw_api import ElabFTWApi
from ...backend_worker.elab_ftw_sync import ELAB_STATE_ARCHIVED, PROJECT_GROUP_NOTICE, parseDataHierarchy
from ...backend_worker.sqlite import DOC_TYPE_SCHEMA, DOC_TYPES
from ..gui_communicate import Communicate
from ..gui_style import SPACE, Button, Label
from ..message_dialog import showMessage
from .tab import ConfigurationTab

HIDDEN_KEY = '--- API key hidden ---'


class ProjectGroup(ConfigurationTab):
  """ Config tab on project groups: folders and eLabFTW server """
  def __init__(self, comm:Communicate):
    """
    Initialization

    Args:
      comm (Communicate): shared communication object
    """
    super().__init__(comm)
    self.configuration = copy.deepcopy(self.comm.configuration)
    self.verified:dict[str,dict[str,Any]] = {         # group: last verified server; stored ones count as such
      name: copy.deepcopy(config['remote']) for name, config in self.configuration['projectGroups'].items()}
    self.elabApi: ElabFTWApi|None = None
    self.requireHardRestart = False

    # GUI elements
    mainL = QVBoxLayout(self)
    Label('Project group editor', 'h1', mainL)

    # Keep the QR preview independent from the form's grid row heights
    contentL = QHBoxLayout()
    contentL.setContentsMargins(0, 0, 0, 0)
    contentL.setSpacing(SPACE.L)
    mainL.addLayout(contentL)
    formW = QWidget()
    self.formL = QGridLayout(formW)
    self.formL.setContentsMargins(SPACE.M, SPACE.M, SPACE.M, SPACE.M)
    self.formL.setSpacing(SPACE.M)
    contentL.addWidget(formW, stretch=1)
    self.selectGroup = QComboBox()
    self.selectGroup.addItems(self.configuration['projectGroups'].keys())
    self.selectGroup.currentTextChanged.connect(self.changeProjectGroup)
    self.formL.addWidget(self.selectGroup, 0, 0)
    self.newButton = Button('', self, [Command.NEW], icon='ri.add-line', tooltip='New project group', flat=True)
    self.formL.addWidget(self.newButton, 0, 2)
    self.delButton = Button('', self, [Command.DEL], icon='ri.delete-bin-line', tooltip='Remove project group', flat=True)
    self.formL.addWidget(self.delButton, 0, 3)

    self.directoryLabel = QLabel('label')
    self.directoryLabel.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse|Qt.TextInteractionFlag.TextSelectableByKeyboard)
    self.formL.addWidget(self.directoryLabel, 1, 0, 1, 2)
    self.row1Button = Button('', self, [Command.CHANGE_DIR], icon='ri.edit-line', tooltip='Edit data folder', flat=True)
    self.formL.addWidget(self.row1Button, 1, 3)

    self.addOnLabel = QLabel('add-on')
    self.addOnLabel.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse|Qt.TextInteractionFlag.TextSelectableByKeyboard)
    self.formL.addWidget(self.addOnLabel, 2, 0, 1, 2)
    self.row2Button = Button('', self, [Command.CHANGE_ADDON], icon='ri.edit-line', tooltip='Edit add-on folder', flat=True)
    self.formL.addWidget(self.row2Button, 2, 3)

    self.formL.addItem(QSpacerItem(0, 5, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Fixed), 3, 0, 1,
                       self.formL.columnCount())
    self.formL.addWidget(QLabel('Central eLabFTW server'), 4, 0)

    self.formL.addWidget(QLabel('\tServer address:'),      5, 0)
    self.serverLabel = QLineEdit('server')
    self.serverLabel.setPlaceholderText('Enter server address')
    self.serverLabel.textChanged.connect(self.changeServer)
    self.formL.addWidget(self.serverLabel,                 5, 1)
    self.row3Button = Button('Verify', self, [Command.TEST_SERVER], tooltip='Verify server')
    self.formL.addWidget(self.row3Button,                  5, 3)

    self.formL.addWidget(QLabel('\tAPI key:'),             6, 0)
    self.apiKeyLabel = QTextEdit()
    self.apiKeyLabel.setPlaceholderText('Enter API key')
    self.apiKeyLabel.setFixedHeight(48)
    self.apiKeyLabel.textChanged.connect(self.changeServer)
    # self.apiKeyLabel.setValidator(QRegularExpressionValidator(r"\d+-[0-9a-f]{85}"))
    self.formL.addWidget(self.apiKeyLabel,                 6, 1)
    self.row4Button1 = Button('', self, [Command.TEST_API_HELP], icon='ri.question-line', tooltip='Help on obtaining API key', flat=True)
    self.formL.addWidget(self.row4Button1,                 6, 2)
    self.row4Button2 = Button('Verify', self, [Command.TEST_APIKEY], tooltip='Verify API key')
    self.formL.addWidget(self.row4Button2,                 6, 3)

    self.formL.addWidget(QLabel('\tStorage block:'),       7, 0)
    self.serverProjectGroupLabel = QComboBox()
    self.serverProjectGroupLabel.setPlaceholderText('- please select -')
    self.serverProjectGroupLabel.activated.connect(self.changeStorageBlock)
    self.formL.addWidget(self.serverProjectGroupLabel,     7, 1)
    self.row5Button1 = Button('', self, [Command.LOAD_HIERARCHY], icon='ri.download-line',
                              tooltip='Load data hierarchy from storage block', flat=True)
    self.formL.addWidget(self.row5Button1,                 7, 2)
    self.row5Button2 = Button('Verify', self, [Command.TEST_SERVERPG], tooltip='Verify access to storage block')
    self.formL.addWidget(self.row5Button2,                 7, 3)

    self.formL.addItem(QSpacerItem(0, 25, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Fixed), 8, 0, 1,
                       self.formL.columnCount())

    self.formL.addWidget(QLabel('Folder for common files:'),9, 0)
    self.commonFolder = QLineEdit('commonFiles')
    self.commonFolder.setPlaceholderText('Enter folder for common files in project group. Leave empty to disable.')
    self.commonFolder.textEdited.connect(self.changeCommonFolder)
    self.formL.addWidget(self.commonFolder,                9, 1)
    self.row4Button = Button('Create', self, [Command.CREATE_FOLDER], tooltip='Create folder')
    self.formL.addWidget(self.row4Button,                  9, 3)

    # Right-side QR panel
    qrW = QWidget()
    qrL = QVBoxLayout(qrW)
    qrL.setContentsMargins(0, SPACE.M, SPACE.M, 0)
    qrL.setSpacing(SPACE.M)
    contentL.addWidget(qrW)
    self.qrButton = Button('Create QR code', self, [Command.CREATE_QRCODE])
    qrL.addWidget(self.qrButton)
    self.image = QLabel()
    self.image.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignHCenter)
    qrL.addWidget(self.image)
    qrL.addStretch()

    mainL.addStretch(1)

    #initialize
    if hasattr(self.comm, 'projectGroup'):
      self.selectGroup.setCurrentText(self.comm.projectGroup)
      self.selectGroup.currentTextChanged.emit(self.comm.projectGroup)
    self.setStyleSheet(f"QLineEdit, QComboBox {{ {self.comm.palette.get('secondaryText', 'color')} }}")


  def check(self) -> str:
    """
    Check all project groups, and select the one with a problem

    Returns:
      str: message to the user, if the entries cannot be saved; else empty
    """
    for name, config in self.configuration['projectGroups'].items():
      message = ''
      if not config['local']['path']:
        message = f'The data folder of project group "{name}" is not set.'
      elif config['remote'] and config['remote'] != self.verified.get(name):
        message = f'The eLabFTW server of project group "{name}" was changed. Verify the server address, API key and ' \
                  'storage block. To remove the server, empty the server address and API key.'
      if message:
        self.selectGroup.setCurrentText(name)
        return message
    return ''


  def save(self, configuration:dict[str,Any]) -> str:
    """
    Store the entries

    Args:
      configuration (dict): configuration to change

    Returns:
      str: reason for a restart; empty if none is required
    """
    configuration['projectGroups'] = self.configuration['projectGroups']
    if configuration['defaultProjectGroup'] not in configuration['projectGroups']:
      configuration['defaultProjectGroup'] = list(configuration['projectGroups'])[0]
    return ''


  def changeServer(self) -> None:
    """ Store server address and API key: they have to be verified again """
    config = self.configuration['projectGroups'][self.selectGroup.currentText()]
    config['remote']['url'] = self.serverLabel.text().strip()
    if (apiKey := self.apiKeyLabel.toPlainText().strip()) != HIDDEN_KEY:
      config['remote']['key'] = apiKey
    if not config['remote']['url'] and not config['remote'].get('key'):                        # remove server
      config['remote'] = {}
      self.serverProjectGroupLabel.clear()
    self.elabApi = None
    for button in (self.row3Button, self.row4Button2, self.row5Button2):
      button.setTestResult(None)


  def changeStorageBlock(self) -> None:
    """ Store the storage block that the user selected: it has to be verified again """
    config = self.configuration['projectGroups'][self.selectGroup.currentText()]
    config['remote']['config'] = self.serverProjectGroupLabel.currentData()
    self.row5Button2.setTestResult(None)


  def changeCommonFolder(self, folder:str) -> None:
    """
    Store the folder for common files

    Args:
      folder (str): name of the folder
    """
    self.configuration['projectGroups'][self.selectGroup.currentText()]['commonFolder'] = folder.strip()


  def execute(self, command:list[Any]) -> None:
    """
    Event if user clicks button in the center

    Args:
      command (list): list of commands
    """
    key = self.selectGroup.currentText()
    config = self.configuration['projectGroups'][key]

    if command[0] in (Command.TEST_SERVER, Command.TEST_APIKEY):
      url = self.serverLabel.text().strip()
      if not url or (command[0] is Command.TEST_APIKEY and not config['remote'].get('key')):
        showMessage(self, 'Configuration error', 'Enter the server address and API key first.')
        return
      if not url.endswith('/'):
        url += '/'
      if not url.endswith('api/v2/'):
        url += 'api/v2/'
      if not url.startswith('http'):
        url = f'https://{url}'
      if url != self.serverLabel.text():
        self.serverLabel.setText(url)

    #cases
    if command[0] is Command.CHANGE_DIR:
      answer = QFileDialog.getExistingDirectory(self, 'Select data folder')
      if not answer:
        return
      if [i for i in Path(answer).iterdir() if i.name=='pastaELN.db']:
        button = QMessageBox.question(self, 'Use existing PASTA-ELN data?', 'Do you want to use existing PASTA-ELN data?',
                                      QMessageBox.StandardButton.No | QMessageBox.StandardButton.Yes,
                                      QMessageBox.StandardButton.No)
        if button == QMessageBox.StandardButton.No:
          return
      elif list(Path(answer).iterdir()):
        button = QMessageBox.question(self, 'Use non-empty folder?', 'Do you want to use a non-empty folder despite the recommendation?',
                                      QMessageBox.StandardButton.No | QMessageBox.StandardButton.Yes,
                                      QMessageBox.StandardButton.No)
        if button == QMessageBox.StandardButton.No:
          return
      config['local']['path'] = answer
      self.directoryLabel.setText(f'Data folder: {answer}')

    elif command[0] is Command.CHANGE_ADDON:
      answer = QFileDialog.getExistingDirectory(self, 'Select add-on folder')
      if not answer:
        return
      button = QMessageBox.question(self, 'Copy add-ons?', 'Do you want to copy the add-ons from the old folder (recommended)?',
                                    QMessageBox.StandardButton.No | QMessageBox.StandardButton.Yes,
                                    QMessageBox.StandardButton.No)
      if button == QMessageBox.StandardButton.Yes:
        source =Path(__file__).parent.parent.parent/'add_ons'
        shutil.copytree(source, answer, dirs_exist_ok=True)
        self.requireHardRestart = True                                      #because python-path has to change
      config['addOnDir'] = answer
      config['addOns'] = {}
      self.addOnLabel.setText('Add-on folder: ' + config['addOnDir'])

    elif command[0] is Command.TEST_SERVER:
      headers = {'Content-type': 'application/json', 'Accept': 'text/plain'}
      try:
        res = requests.get(f'{url}info', headers=headers, verify=True, timeout=15)
        if res.status_code not in (200, 401):                              # 401: eLabFTW asks for the API key
          raise ValueError(f'Status {res.status_code}')
        res.json()
        self.row3Button.setTestResult(True)
      except Exception as e:
        self.row3Button.setTestResult(False)
        showMessage(self, 'Configuration error', f'No eLabFTW server found at {url}: {e}')

    elif command[0] is Command.TEST_API_HELP:
      link = f'Go to: {config["remote"]["url"].removesuffix("api/v2/")}ucp.php?tab=4\n\n' if config['remote'].get('url','') else ''
      showMessage(self, 'Help', f'### How to obtain an API key to access the server:\n\n{link}'
                  'On the eLabFTW server:\n\nClick on the User Symbol in the top right\n\nGo to "Settings"\n\n'
                  'Open the tab "API keys"\n\nCreate a new API key:\n\n  a) Specify a name, like "pasta_eln"\n\n  b) '
                  'Change the permissions to "Read/Write"\n\n  c) Click on "Generate new API key"\n\nCopy+Paste that '
                  'key into the text box on the right-hand side')

    elif command[0] is Command.TEST_APIKEY:
      headers = {'Content-type': 'application/json', 'Accept': 'text/plain', 'Authorization':config['remote']['key']}
      try:
        res = requests.get(f'{url}info', headers=headers, verify=True, timeout=15)
        if res.status_code!=200:
          raise ValueError(f'Wrong API key. Status {res.status_code}')
        if int(res.json().get('elabftw_version','0.0.0').split('.')[0])<5:
          raise ValueError('Old eLabFTW server installation')
        elabApi  = ElabFTWApi(url, config['remote']['key'])
        response = elabApi.readEntry('items?q=category%3AProjectGroup&state=1,2&scope=3&limit=9999')
        if response==[{}]:                                           # answer of readEntry in case of an error
          raise ValueError('The storage blocks could not be read')
      except Exception as e:
        self.row4Button2.setTestResult(False)
        showMessage(self, 'Configuration error', f'Could not verify the API key: {e}')
        return
      # success
      self.elabApi = elabApi
      self.row4Button2.setTestResult(True)
      if not response:
        showMessage(self, 'Configuration error', 'Please ask your database admin to add your project group or groups.')
      self.serverProjectGroupLabel.clear()
      for i in response:
        self.serverProjectGroupLabel.addItem(i['title'], {'title':i['title'], 'id':i['id'], 'canRead':i['canread'],
                                                          'canWrite':i['canwrite']})
      block = config['remote'].get('config', {})
      index = next((i for i in range(len(response)) if response[i]['id']==block.get('id')
                    and response[i]['title']==block.get('title')), -1)
      self.serverProjectGroupLabel.setCurrentIndex(index)        # keep the block, never preselect another one
      if index==-1:
        config['remote'].pop('config', None)

    elif command[0] in (Command.TEST_SERVERPG, Command.LOAD_HIERARCHY):
      block = self.serverProjectGroupLabel.currentData()
      if self.elabApi is None or not block:
        showMessage(self, 'Configuration error', 'Verify the API key and select a storage block first.')
        return
      if command[0] is Command.LOAD_HIERARCHY and key != self.comm.projectGroup:
        showMessage(self, 'Configuration error', f'Switch to project group "{key}", then load data hierarchy.')
        return
      try:
        entry = self.elabApi.readEntry('items', block['id'])[0]
        if not entry:
          raise ValueError('The storage block could not be read')
        if command[0] is Command.TEST_SERVERPG:
          if entry.get('state') == ELAB_STATE_ARCHIVED:
            raise ValueError('This storage block is archived and cannot be changed. Ask your eLabFTW admin.')
          body = entry.get('body') or ''
          body = body if PROJECT_GROUP_NOTICE in body else PROJECT_GROUP_NOTICE+body
          body+= f'<br>Tested access by {self.configuration["userID"]} on {datetime.now().isoformat()} <br>'
          if not self.elabApi.updateEntry('items', block['id'], {'body':body}):
            raise ValueError('You do not have write access to this storage block')
          self.row5Button2.setTestResult(True)
          self.verified[key] = copy.deepcopy(config['remote'])
          return
      except Exception as e:
        if command[0] is Command.TEST_SERVERPG:
          self.row5Button2.setTestResult(False)
        showMessage(self, 'Configuration error', f'Could not access the storage block: {e}')
        return
      hierarchy = parseDataHierarchy(entry.get('metadata'))
      if hierarchy is None:
        showMessage(self, 'Configuration error', 'The storage block has no valid data hierarchy. Some user has'
                    ' to upload data to eLabFTW once.')
        return
      button = QMessageBox.question(self, 'Replace data hierarchy?', 'Do you want to replace the local data hierarchy '
                                    f'by the one from the server ({len(hierarchy["docTypes"])} item types)?',
                                    QMessageBox.StandardButton.No | QMessageBox.StandardButton.Yes,
                                    QMessageBox.StandardButton.No)
      if button == QMessageBox.StandardButton.Yes:
        self.comm.uiSendSQL.emit([
          {'type':'one',  'cmd':'DELETE FROM docTypes'},
          {'type':'many', 'cmd':f"INSERT INTO docTypes ({', '.join(DOC_TYPES)}) VALUES ({', '.join(['?']*len(DOC_TYPES))})",
           'list':hierarchy['docTypes']},
          {'type':'one',  'cmd':'DELETE FROM docTypeSchema'},
          {'type':'many', 'cmd':f"INSERT INTO docTypeSchema ({', '.join(DOC_TYPE_SCHEMA)}) VALUES "
                                f"({', '.join(['?']*len(DOC_TYPE_SCHEMA))})", 'list':hierarchy['docTypeSchema']}])
        self.comm.start()

    elif command[0] is Command.CREATE_FOLDER:
      folder = self.commonFolder.text().strip()
      if not folder:
        return
      path = Path(config['local']['path'])/folder
      try:
        path.mkdir(parents=True, exist_ok=True)
      except Exception as e:
        showMessage(self, 'Configuration error', f'Could not create folder {str(path)}.\n\n{str(e)}')

    elif command[0] is Command.CREATE_QRCODE:
      text   = json.dumps(config['remote'])
      img    = qrcode.make(text, error_correction=qrcode.constants.ERROR_CORRECT_M).get_image()
      pixmap = QPixmap.fromImage(ImageQt(img).scaledToWidth(350))
      self.image.setPixmap(pixmap)

    elif command[0] is Command.NEW:
      name, ok = QInputDialog.getText(self, 'New project group', 'Name of the new project group')
      if not ok:
        return
      if name in self.configuration['projectGroups'] or re.fullmatch(r'\w{3,}', name) is None:
        showMessage(self, 'Configuration error', 'The name exists already, or is not valid: it needs at least three '
                    'characters, and only letters, digits and underscores.')
        return
      self.configuration['projectGroups'][name] = {'local':{'path':''}, 'remote':{},
          'addOnDir':str(Path(__file__).parent.parent.parent/'add_ons'),
          'addOns':{'project':{}, 'extractors':{}, 'table':{}}}
      self.selectGroup.addItem(name)
      self.selectGroup.setCurrentText(name)

    elif command[0] is Command.DEL:
      if self.selectGroup.count()==1:
        showMessage(self, 'Configuration error', 'The only project group cannot be removed.')
        return
      button = QMessageBox.question(self, 'Remove project group?', 'Do you really want to remove this project group from the configuration (data will remain)?',
                                    QMessageBox.StandardButton.No | QMessageBox.StandardButton.Yes,
                                    QMessageBox.StandardButton.No)
      if button == QMessageBox.StandardButton.Yes:
        self.selectGroup.removeItem(self.selectGroup.currentIndex())                     # shows another group
        del self.configuration['projectGroups'][key]
        self.verified.pop(key, None)
    else:
      logging.error('Got some button, without definition %s', command)
    return


  def changeProjectGroup(self, item:str) -> None:
    """
    change the project group to this; do not save to file

    Args:
      item (str): name of project group
    """
    config = self.configuration['projectGroups'][item]
    self.directoryLabel.setText('Data folder: ' + config['local'].get('path',''))
    self.addOnLabel.setText('Add-on folder: ' + config.get('addOnDir',''))
    self.commonFolder.setText(config.get('commonFolder', 'commonFiles'))
    self.image.setPixmap(QPixmap())
    for widget in (self.serverLabel, self.apiKeyLabel):
      widget.blockSignals(True)                                                      # not changed by the user
    self.serverLabel.setText(config['remote'].get('url', ''))
    self.apiKeyLabel.setText(HIDDEN_KEY if config['remote'].get('key', '') else '')
    for widget in (self.serverLabel, self.apiKeyLabel):
      widget.blockSignals(False)
    self.elabApi = None
    for button in (self.row3Button, self.row4Button2, self.row5Button2):
      button.setTestResult(None)
    self.serverProjectGroupLabel.clear()
    if block := config['remote'].get('config', {}):
      self.serverProjectGroupLabel.addItem(block['title'], block)
      self.serverProjectGroupLabel.setCurrentIndex(0)                  # not automatic with a placeholder text
    return


class Command(Enum):
  """ Commands used in this file """
  NEW          = 1
  DEL          = 2
  CHANGE_DIR   = 3
  CHANGE_ADDON = 4
  TEST_SERVER  = 5
  TEST_APIKEY  = 6
  TEST_API_HELP= 7
  CREATE_QRCODE= 8
  TEST_SERVERPG= 9
  CREATE_FOLDER= 10
  LOAD_HIERARCHY=11
