""" Config for Zenodo and Dataverse """
import logging
import re
from enum import Enum
from typing import Any
import qtawesome as qta
from PySide6.QtCore import QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (QComboBox, QFrame, QGridLayout, QHBoxLayout, QLabel, QLineEdit, QToolButton,
                               QVBoxLayout, QWidget)
from ...backend_worker.dataverse import DataverseClient
from ...backend_worker.zenodo import ZenodoClient
from ..config.tab import ConfigurationTab
from ..gui_communicate import Communicate
from ..gui_style import SPACE, Button, Label
from ..message_dialog import showMessage


class ConfigurationRepositories(ConfigurationTab):
  """ Config for Zenodo and Dataverse """
  def __init__(self, comm:Communicate):
    """
    Initialization

    Args:
      comm (Communicate): shared communication object
    """
    super().__init__(comm)
    conf:dict[str,Any] = {'zenodo':{'url':'https://zenodo.org', 'key':''},'dataverse':{'url':'','key':'','dataverse':''},
                          'category':'', 'additional': {}}
    conf |= self.comm.configuration.get('repositories', {})

    self.verified = {name: (conf[name]['url'], conf[name]['key'])              # last verified address and key
                     for name in ('zenodo','dataverse')}
    self.setStyleSheet(f"QLineEdit {{ {self.comm.palette.get('secondaryText', 'color')} }}")

    # GUI elements
    mainL = QVBoxLayout(self)
    Label('Configure the repositories', 'h1', mainL)
    center = QHBoxLayout()
    center.setContentsMargins(0, SPACE.M, 0, SPACE.L)
    center.setSpacing(SPACE.L)
    mainL.addLayout(center)

    leftSideW = QWidget()
    leftSide = QGridLayout(leftSideW)
    leftSide.setSpacing(SPACE.M)
    center.addWidget(leftSideW)
    leftSide.addWidget(QLabel('Zenodo'), 0, 0)
    leftSide.addWidget(QLabel('Server address'), 1, 0)
    self.urlZenodo = QLineEdit(conf['zenodo']['url'])
    self.urlZenodo.setMinimumWidth(350)
    leftSide.addWidget(self.urlZenodo, 1, 1)
    leftSide.addWidget(QLabel('API key'), 2, 0)
    self.apiZenodo = QLineEdit(conf['zenodo']['key'])
    leftSide.addWidget(self.apiZenodo, 2, 1)
    self.apiZenodo.setEchoMode(QLineEdit.EchoMode.Password)
    self.zenodoToggle = QToolButton()
    self.zenodoToggle.setCheckable(True)
    self.zenodoToggle.setIcon(qta.icon('fa5s.eye-slash'))                                  # hidden by default

    def _toggleZenodo(checked: bool) -> None:
      """Show or mask the configured Zenodo API token

      Args:
        checked (bool): Whether the Zenodo token should be visible
      """
      self.apiZenodo.setEchoMode(QLineEdit.EchoMode.Normal if checked else QLineEdit.EchoMode.Password)
      self.zenodoToggle.setIcon(qta.icon('fa5s.eye' if checked else 'fa5s.eye-slash'))

    self.zenodoToggle.toggled.connect(_toggleZenodo)
    leftSide.addWidget(self.zenodoToggle, 2, 2)
    self.zenodoButton = Button('Verify', self, [Command.CHECK_ZENODO], tooltip='Verify Zenodo login details')
    leftSide.addWidget(self.zenodoButton, 3, 1)

    separator = QFrame()
    separator.setFrameShape(QFrame.Shape.VLine)
    separator.setFrameShadow(QFrame.Shadow.Sunken)
    center.addWidget(separator)

    rightSideW = QWidget()
    rightSide = QGridLayout(rightSideW)
    rightSide.setSpacing(SPACE.M)
    center.addWidget(rightSideW)
    rightSide.addWidget(QLabel('Dataverse'), 0, 0)
    rightSide.addWidget(QLabel('Server address'), 1, 0)
    self.urlDatavese = QLineEdit(conf['dataverse']['url'])
    self.urlDatavese.setMinimumWidth(350)
    rightSide.addWidget(self.urlDatavese, 1, 1)
    self.dataverseButton1 = Button('Verify', self, [Command.CHECK_DV1], tooltip='Verify Dataverse server details')
    self.dataverseButton1.setMinimumWidth(100)
    rightSide.addWidget(self.dataverseButton1, 1, 3)
    rightSide.addWidget(QLabel('API key'), 2, 0)
    self.apiDataverse = QLineEdit(conf['dataverse']['key'])
    self.apiDataverse.setEchoMode(QLineEdit.EchoMode.Password)
    self.dataverseToggle = QToolButton()
    self.dataverseToggle.setCheckable(True)
    self.dataverseToggle.setIcon(qta.icon('fa5s.eye-slash'))
    def _toggleDataverse(checked: bool) -> None:
      """Show or mask the configured Dataverse API token

      Args:
        checked (bool): Whether the Dataverse token should be visible
      """
      self.apiDataverse.setEchoMode(QLineEdit.EchoMode.Normal if checked else QLineEdit.EchoMode.Password)
      self.dataverseToggle.setIcon(qta.icon('fa5s.eye' if checked else 'fa5s.eye-slash'))
    self.dataverseToggle.toggled.connect(_toggleDataverse)
    rightSide.addWidget(self.dataverseToggle, 2, 2)
    rightSide.addWidget(self.apiDataverse, 2, 1)
    self.dataverseButton2 = Button('Verify', self, [Command.CHECK_DV2], tooltip='Verify Dataverse API key')
    rightSide.addWidget(self.dataverseButton2, 2, 3)
    rightSide.addWidget(QLabel('Sub-Dataverse'), 3, 0)
    self.dvDataverse = QComboBox()
    self.dvDataverse.setPlaceholderText('- please select -')
    if stored := conf['dataverse']['dataverse']:
      self.dvDataverse.addItem(stored, stored)
      self.dvDataverse.setCurrentIndex(0)                              # not automatic with a placeholder text
    self.dvDataverse.setStyleSheet(self.comm.palette.get('secondaryText', 'color'))
    rightSide.addWidget(self.dvDataverse, 3, 1)

    #final button box
    mainL.addStretch(1)
    buttonLineL = QHBoxLayout()
    buttonLineL.setContentsMargins(0, SPACE.S, 0, 0)
    buttonLineL.setSpacing(SPACE.M)
    mainL.addLayout(buttonLineL)
    Button('Help', self, [Command.HELP], buttonLineL, tooltip='Help for this dialog')
    buttonLineL.addStretch(1)

    # changed entries have to be verified again
    for widget, buttons in ((self.urlZenodo,    [self.zenodoButton]),
                            (self.apiZenodo,    [self.zenodoButton]),
                            (self.urlDatavese,  [self.dataverseButton1, self.dataverseButton2]),
                            (self.apiDataverse, [self.dataverseButton2])):
      for button in buttons:
        widget.textChanged.connect(lambda _, button=button: button.setTestResult(None))

  def execute(self, command:list[Any]) -> None:
    """
    Event if user clicks button in the center

    Args:
      command (list): list of commands
    """
    if command[0] is Command.CHECK_ZENODO:
      url = self.urlZenodo.text().strip()
      if re.match(r'(http:|https:)+\/\/[\w\.]+', url) is None:
        showMessage(self, 'Repository configuration error', 'Invalid server address')
        return
      api = self.apiZenodo.text().strip()
      if re.match(r'\w{60}', api) is None:
        showMessage(self, 'Repository configuration error', 'Invalid API key')
        return
      try:
        success, message = ZenodoClient(url, api).checkServer()
      except Exception as e:
        success, message = False, f'Could not verify {url}: {e}'
      self.zenodoButton.setTestResult(success)
      if success:
        self.verified['zenodo'] = (url, api)
      else:
        showMessage(self, 'Repository configuration error', message)

    elif command[0] is Command.CHECK_DV1:
      url = self.urlDatavese.text().strip()
      if re.match(r'(http:|https:)+\/\/[\w\.]+', url) is None:
        showMessage(self, 'Repository configuration error', 'Invalid server address')
        return
      try:
        success, message = DataverseClient(url, '', '').checkServer()
      except Exception as e:
        success, message = False, f'Could not verify {url}: {e}'
      self.dataverseButton1.setTestResult(success)
      if not success:
        showMessage(self, 'Repository configuration error', message)

    elif command[0] is Command.CHECK_DV2:
      url = self.urlDatavese.text().strip()
      if re.match(r'(http:|https:)+\/\/[\w\.]+', url) is None:
        showMessage(self, 'Repository configuration error', 'Invalid server address')
        return
      api = self.apiDataverse.text().strip()
      if re.match(r'\w{8}-\w{4}-\w{4}-\w{4}-\w{12}', api) is None:
        showMessage(self, 'Repository configuration error', 'Invalid API key')
        return
      try:
        clientD = DataverseClient(url, api, '')
        if not clientD.checkAPIKey():
          raise ValueError('Invalid API key')
        if isinstance(dataverses := clientD.getDataverseList(), str):                          # error message
          raise ValueError(dataverses)
      except Exception as e:
        self.dataverseButton2.setTestResult(False)
        showMessage(self, 'Repository configuration error', f'Could not verify {url}: {e}')
        return
      self.dataverseButton2.setTestResult(True)
      self.verified['dataverse'] = (url, api)
      current = self.dvDataverse.currentData()
      self.dvDataverse.clear()
      for data in dataverses:
        self.dvDataverse.addItem(f"{data.get('title')} - {data.get('id')}", data.get('id'))
      self.dvDataverse.setCurrentIndex(self.dvDataverse.findData(current))            # -1: user has to select

    elif command[0] is Command.HELP:
      QDesktopServices.openUrl(QUrl('https://pasta-eln.github.io/pasta-eln/exchange.html#dataverse1'))
    else:
      logging.error('Got some button, without definition %s', command)
    return


  def check(self) -> str:
    """
    Check that changed entries were verified

    Returns:
      str: message to the user, if the entries cannot be saved; else empty
    """
    for name, url, key in (('zenodo',    self.urlZenodo.text().strip(),   self.apiZenodo.text().strip()),
                           ('dataverse', self.urlDatavese.text().strip(), self.apiDataverse.text().strip())):
      if (url or key) and (url, key) != self.verified[name]:
        return f'The entries of {name.capitalize()} were changed. Verify them first. To remove the server, empty the ' \
               'server address and API key.'
    if self.apiDataverse.text().strip() and self.dvDataverse.count() and not self.dvDataverse.currentData():
      return 'Select a sub-dataverse.'
    return ''


  def save(self, configuration:dict[str,Any]) -> str:
    """
    Store the entries

    Args:
      configuration (dict): configuration to change

    Returns:
      str: reason for a restart; empty if none is required
    """
    repositories = configuration.setdefault('repositories', {})
    for name, url, key in (('zenodo',    self.urlZenodo.text().strip(),   self.apiZenodo.text().strip()),
                           ('dataverse', self.urlDatavese.text().strip(), self.apiDataverse.text().strip())):
      if not url and not key:
        repositories.pop(name, None)
      elif key or name in repositories:                           # do not store the default address of Zenodo
        repositories[name] = {'url':url, 'key':key}
    if 'dataverse' in repositories:
      repositories['dataverse']['dataverse'] = self.dvDataverse.currentData() or ''
    return ''


class Command(Enum):
  """ Commands used in this file """
  CHECK_ZENODO= 1
  CHECK_DV1   = 2
  CHECK_DV2   = 3
  HELP        = 4
