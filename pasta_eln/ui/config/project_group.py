""" Table Header dialog: change which columns are shown and in which order """
import copy
import json
import shutil
from collections.abc import Callable
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any
import qrcode
import qtawesome as qta
import requests
from PIL.ImageQt import ImageQt
from PySide6.QtGui import QPixmap, QRegularExpressionValidator, Qt
from PySide6.QtWidgets import (QComboBox, QDialog, QDialogButtonBox, QFileDialog, QGridLayout, QHBoxLayout, QLabel,
                               QLineEdit, QMessageBox, QSizePolicy, QSpacerItem, QTextEdit, QVBoxLayout, QWidget)
from ...backend_worker.elab_ftw_api import ElabFTWApi
from ...backend_worker.elab_ftw_sync import ELAB_STATE_ARCHIVED, PROJECT_GROUP_NOTICE, parseDataHierarchy
from ...backend_worker.sqlite import DOC_TYPE_SCHEMA, DOC_TYPES
from ...configuration_file import saveConfiguration
from ..gui_communicate import Communicate
from ..gui_style import SPACE, Button, ButtonStyle, Label
from ..message_dialog import showMessage


class ProjectGroup(QDialog):
  """ Table Header dialog: change which columns are shown and in which order """
  def __init__(self, comm:Communicate, callbackFinished:Callable[[bool],None]):
    """
    Initialization

    Args:
      backend (Backend): PASTA-ELN backend
      callbackFinished (function): callback function to call upon end
    """
    super().__init__()
    self.comm    = comm
    self.projectGroupTested = False
    self.callbackFinished = callbackFinished
    self.configuration = copy.deepcopy(self.comm.configuration)
    self.emptyConfig:dict[str,Any] = {'local':{'path':''}, 'remote':{},
                                      'addOnDir':''}
    self.elabApi: ElabFTWApi|None = None
    self.serverPG: set[tuple[str,Any,Any,Any]] = set()
    self.requireHardRestart = False

    # GUI elements
    mainL = QVBoxLayout(self)
    Label('Project group editor', 'h1', mainL)

    # Keep the QR preview independent from the form's grid row heights.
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
    self.groupTextField = QLineEdit()
    self.groupTextField.setValidator(QRegularExpressionValidator('\\w{3,}'))
    self.comboboxActive = True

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
    self.formL.addWidget(self.serverLabel,                 5, 1)
    self.row3Button = Button('Verify', self, [Command.TEST_SERVER], tooltip='Verify server')
    self.formL.addWidget(self.row3Button,                  5, 3)

    self.formL.addWidget(QLabel('\tAPI key:'),             6, 0)
    self.apiKeyLabel = QTextEdit()
    self.apiKeyLabel.setPlaceholderText('Enter API key')
    self.apiKeyLabel.setFixedHeight(48)
    # self.apiKeyLabel.setValidator(QRegularExpressionValidator(r"\d+-[0-9a-f]{85}"))
    self.formL.addWidget(self.apiKeyLabel,                 6, 1)
    self.row4Button1 = Button('', self, [Command.TEST_API_HELP], icon='ri.question-line', tooltip='Help on obtaining API key', flat=True)
    self.formL.addWidget(self.row4Button1,                 6, 2)
    self.row4Button2 = Button('Verify', self, [Command.TEST_APIKEY], tooltip='Verify API key')
    self.formL.addWidget(self.row4Button2,                 6, 3)

    self.formL.addWidget(QLabel('\tStorage block:'),       7, 0)
    self.serverProjectGroupLabel = QComboBox()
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
    self.formL.addWidget(self.commonFolder,                9, 1)
    self.row4Button = Button('Create', self, [Command.CREATE_FOLDER], tooltip='Create folder')
    self.formL.addWidget(self.row4Button,                  9, 3)

    # Right-side QR panel
    qrW = QWidget()
    qrL = QVBoxLayout(qrW)
    qrL.setContentsMargins(0, SPACE.M, SPACE.M, 0)
    qrL.setSpacing(SPACE.M)
    contentL.addWidget(qrW)
    self.qrButton = Button('Create QR code', self, [Command.CREATE_QRCODE], style=ButtonStyle.HIGHLIGHTED)
    qrL.addWidget(self.qrButton)
    self.image = QLabel()
    self.image.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignHCenter)
    qrL.addWidget(self.image)
    qrL.addStretch()

    #final button box
    mainL.addStretch(1)
    buttonBox = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
    buttonBox.clicked.connect(self.closeDialog)
    mainL.addWidget(buttonBox)

    #initialize
    if hasattr(self.comm, 'projectGroup'):
      self.selectGroup.setCurrentText(self.comm.projectGroup)
      self.selectGroup.currentTextChanged.emit(self.comm.projectGroup)
    self.setStyleSheet(f"QLineEdit, QComboBox {{ {self.comm.palette.get('secondaryText', 'color')} }}")


  def closeDialog(self, btn: Button) -> None:
    """
    cancel or save entered data

    Args:
      btn (QButton): save or cancel button
    """
    if btn.text().endswith('Cancel'):
      self.reject()
      self.callbackFinished(False)
    elif 'Save' in btn.text() and not self.selectGroup.isHidden():
      if not self.comboboxActive:
        showMessage(self, 'Configuration error', 'Fill out the data and add-on folders first.')
        return
      # all information (excl. storage block) is already in self.configuration saved
      key      = self.selectGroup.currentText()
      config   = self.configuration['projectGroups'][key]
      if config['remote'].get('url','') and config['remote'].get('key','') and not self.projectGroupTested:
        showMessage(self, 'Configuration error', 'Select and test the storage block successfully first.')
        return
      if not config['local']['path']:
        showMessage(self, 'Configuration error', 'The data folder is not set.')
        return
      if not config['addOnDir']:
        config['addOnDir'] = Path(__file__).parent.parent/'add_ons'                               #set default
      # success
      choices = [i for i in self.serverPG if i[0]==self.serverProjectGroupLabel.currentText()]
      if choices and len(choices[0])==4:
        config['remote']['config'] = {'title':choices[0][0],
                                      'id':choices[0][1],
                                      'canRead':choices[0][2],
                                      'canWrite':choices[0][3]}
      defaultProjectGroup = self.configuration['defaultProjectGroup']
      if defaultProjectGroup not in self.configuration['projectGroups']:
        self.configuration['defaultProjectGroup'] = list(self.configuration['projectGroups'].keys())[0]

      saveConfiguration(self.configuration)
      self.comm.configuration = copy.deepcopy(self.configuration)
      self.comm.start(self.configuration['defaultProjectGroup'])
      self.callbackFinished(True)
    return


  def execute(self, command:list[Any]) -> None:
    """
    Event if user clicks button in the center

    Args:
      command (list): list of commands
    """
    if not self.comboboxActive:                            #first button press after entering a new group name
      newKey = self.groupTextField.text()
      self.selectGroup.addItem(newKey)
      self.selectGroup.setCurrentText(newKey)
      self.configuration['projectGroups'][newKey] = copy.deepcopy(self.emptyConfig)
      self.formL.removeWidget(self.groupTextField)
      self.formL.addWidget(self.selectGroup, 0,0)
      self.groupTextField.hide()
      self.comboboxActive = True
    key = self.selectGroup.currentText()
    if not key:
      return
    config = self.configuration['projectGroups'][key]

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
      url     = self.serverLabel.text().strip()
      if not url:
        return
      if not url.endswith('/'):
        url += '/'
      if not url.endswith('api/v2/'):
        url += 'api/v2/'
      if not url.startswith('http'):
        url = f'https://{url}'
      config['remote']['url'] = url
      self.serverLabel.setText(url)
      try:
        requests.get(f'{url}info', headers=headers, verify=True, timeout=15)
        self.changeButtonOnTest(True, self.row3Button)
      except Exception:
        self.changeButtonOnTest(False, self.row3Button, 'Wrong server address')

    elif command[0] is Command.TEST_API_HELP:
      link = f'Go to: {config["remote"]["url"][:-7]}ucp.php?tab=4\n\n' if config['remote'].get('url','') else ''
      showMessage(self, 'Help', f'### How to obtain an API key to access the server:\n\n{link}'
                  'On the eLabFTW server:\n\nClick on the User Symbol in the top right\n\nGo to "Settings"\n\n'
                  'Open the tab "API keys"\n\nCreate a new API key:\n\n  a) Specify a name, like "pasta_eln"\n\n  b) '
                  'Change the permissions to "Read/Write"\n\n  c) Click on "Generate new API key"\n\nCopy+Paste that '
                  'key into the text box on the right-hand side')

    elif command[0] is Command.TEST_APIKEY:
      if self.apiKeyLabel.toPlainText()!='--- API key hidden ---':
        config['remote']['key'] = self.apiKeyLabel.toPlainText().strip()
      headers = {'Content-type': 'application/json', 'Accept': 'text/plain', 'Authorization':config['remote']['key']}
      url = config['remote']['url']
      try:
        res = requests.get(f'{url}info', headers=headers, verify=True, timeout=15)
        if res.status_code==200:
          elabVersion = int(json.loads(res.content.decode('utf-8')).get('elabftw_version','0.0.0').split('.')[0])
          if elabVersion<5:
            showMessage(self, 'Configuration error', 'Old eLabFTW server installation')
          # success
          self.changeButtonOnTest(True, self.row4Button2)
          self.elabApi   = ElabFTWApi(url, config['remote']['key'])
          response = self.elabApi.readEntry('items?q=category%3AProjectGroup&state=1,2&scope=3&limit=9999')
          if not response:
            showMessage(self, 'Configuration error', 'Please ask your database admin to add your project group or groups.')
          self.serverPG = {(i['title'],i['id'],i['canread'],i['canwrite']) for i in response}
          self.serverProjectGroupLabel.clear()
          self.serverProjectGroupLabel.addItems([i[0] for i in self.serverPG])
          self.projectGroupTested = False
        else:
          self.changeButtonOnTest(False, self.row4Button2, 'Wrong API key')
      except Exception:
        self.changeButtonOnTest(False, self.row4Button2, 'Wrong API key')

    elif command[0] is Command.TEST_SERVERPG and self.elabApi is not None:
      idxList = [i[1] for i in self.serverPG if i[0]==self.serverProjectGroupLabel.currentText()]
      if not idxList:
        return
      entry = self.elabApi.readEntry('items',idxList[0])[0]
      body = entry.get('body') or ''
      body = body if PROJECT_GROUP_NOTICE in body else PROJECT_GROUP_NOTICE+body
      body+= f'<br>Tested access by {self.configuration["userID"]} on {datetime.now().isoformat()} <br>'
      if entry.get('state') == ELAB_STATE_ARCHIVED:
        self.changeButtonOnTest(False, self.row5Button2, 'This storage block is archived and cannot be changed. '
                                'Ask your eLabFTW admin.')
      elif self.elabApi.updateEntry('items', idxList[0], {'body':body}):
        self.projectGroupTested = True
        self.changeButtonOnTest(True, self.row5Button2)
      else:
        self.changeButtonOnTest(False, self.row5Button2, 'You do not have write access to this storage block')

    elif command[0] is Command.LOAD_HIERARCHY:
      idxList = [i[1] for i in self.serverPG if i[0]==self.serverProjectGroupLabel.currentText()]
      if self.elabApi is None or not idxList:
        showMessage(self, 'Configuration error', 'Verify the API key and select a storage block first.')
        return
      if key != self.comm.projectGroup:
        showMessage(self, 'Configuration error', f'Switch to project group "{key}", then load data hierarchy.')
        return
      hierarchy = parseDataHierarchy(self.elabApi.readEntry('items',idxList[0])[0].get('metadata'))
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
      # when new project group: api-key is highlighted
      # new pg name has to be small letters, no spaces, no special characters
      #
      self.formL.removeWidget(self.selectGroup)
      self.formL.addWidget(self.groupTextField, 0, 0)
      self.directoryLabel.setText('Data folder: ')
      self.addOnLabel.setText('Add-on folder: ')
      self.serverLabel.setText('')
      self.apiKeyLabel.setText('')
      self.image.setPixmap(QPixmap())
      self.comboboxActive = False

    elif command[0] is Command.DEL:
      button = QMessageBox.question(self, 'Remove project group?', 'Do you really want to remove this project group from the configuration (data will remain)?',
                                    QMessageBox.StandardButton.No | QMessageBox.StandardButton.Yes,
                                    QMessageBox.StandardButton.No)
      if button == QMessageBox.StandardButton.Yes:
        del self.configuration['projectGroups'][key]
        self.selectGroup.removeItem(self.selectGroup.currentIndex())
        self.selectGroup.setCurrentIndex(0)
        self.execute([Command.TEST_APIKEY])
        self.execute([Command.TEST_SERVERPG])
    else:
      print('Got some button, without definition', command)
    return


  def changeProjectGroup(self, item:str) -> None:
    """
    change the project group to this; do not save to file

    Args:
      item (str): name of project group
    """
    config = self.configuration['projectGroups'].get(item, self.emptyConfig)
    self.directoryLabel.setText('Data folder: ' + config['local'].get('path',''))
    self.addOnLabel.setText('Add-on folder: ' + config.get('addOnDir',''))
    self.serverLabel.setText(config['remote'].get('url', ''))
    if config['remote'].get('key', ''):
      self.apiKeyLabel.setText('--- API key hidden ---')
    else:
      self.apiKeyLabel.setText('')
    remoteConfig = config['remote'].get('config', {})
    self.serverPG = {(remoteConfig['title'], remoteConfig['id'], remoteConfig['canRead'], remoteConfig['canWrite'])} \
                    if remoteConfig else set()
    self.serverProjectGroupLabel.clear()
    self.serverProjectGroupLabel.addItems([i[0] for i in self.serverPG])
    self.projectGroupTested = bool(remoteConfig)
    return


  def changeButtonOnTest(self, success:bool, button:Button, message:str='') -> None:
    """ Helper function to change buttons upon success/failure

    Args:
      success (bool): change to successful state
      button (TextBotton): button to change
      message (str): optional message on failure
    """
    if success:
      button.setStyleSheet('background: #00FF00')
      button.setText('')
      button.setIcon(qta.icon('fa5s.check-square', scale_factor=1))
    else:
      if message:
        showMessage(self, 'Configuration error', message)
      button.setStyleSheet('background: #FF0000')
      button.setText('')
      button.setIcon(qta.icon('fa5.times-circle', scale_factor=1))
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
