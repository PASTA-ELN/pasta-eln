""" Main class of config tab on authors """
import copy
import logging
import re
from enum import Enum
from typing import Any
from PySide6.QtWidgets import QComboBox, QFormLayout, QHBoxLayout, QLabel, QLineEdit, QVBoxLayout, QWidget
from ...configuration_file import getORCIDName, getRORIDLabel
from ..gui_communicate import Communicate
from ..gui_style import SPACE, Button
from ..message_dialog import showMessage
from .tab import ConfigurationTab


class ConfigurationAuthors(ConfigurationTab):
  """ Main class of config tab on authors

  FOR NOW: only one author (one self) can be added to align with GDPR
  """
  def __init__(self, comm:Communicate):
    """
    Initialization

    Args:
      comm (Communicate): Shared communication object
    """
    super().__init__(comm)
    mainL = QVBoxLayout(self)
    self.textFields:dict[str, QLineEdit] = {}

    #GUI elements
    if hasattr(self.comm, 'configuration'):
      self.author = copy.deepcopy(self.comm.configuration['authors'][0])
      if not self.author['organizations']:                                           # always one to type into
        self.author['organizations'] = [{'rorid':'', 'organization':''}]
      authorForm = QWidget()
      self.tabAuthorL = QFormLayout(authorForm)
      self.tabAuthorL.setContentsMargins(SPACE.M, SPACE.M, SPACE.M, SPACE.M)
      self.tabAuthorL.setSpacing(SPACE.S)
      mainL.addWidget(authorForm)
      self.userOrcid = self.addRowText('orcid','ORCID')
      self.userTitle = self.addRowText('title','Title')
      self.userFirst = self.addRowText('first','First name')
      self.userLast  = self.addRowText('last', 'Surname')
      self.userEmail = self.addRowText('email','Email address')
      #headline of organizations
      orgaW = QWidget()
      orgaL = QHBoxLayout(orgaW)
      orgaL.setContentsMargins(0, SPACE.L, 0, 0)
      orgaL.setSpacing(SPACE.S)
      self.orgaCB = QComboBox()
      self.orgaCB.addItems([i['organization'] for i in self.author['organizations']])
      orgaL.addStretch(1)
      orgaL.addWidget(self.orgaCB, stretch=2)
      Button('', self, [Command.ADD],    orgaL, icon='ri.add-line', tooltip='Add organization', flat=True)
      Button('', self, [Command.DELETE], orgaL, icon='ri.delete-bin-line', tooltip='Remove organization', flat=True)
      self.tabAuthorL.addRow(orgaW)

      self.userRorid = self.addRowText('rorid','RORID')
      self.userOrg   = self.addRowText('organization','Organization')

    mainL.addStretch(1)

    #initialize
    self.orgaCbPreviousIndex = 0
    self.lockSelfAuthor = False
    self.orgaCB.currentIndexChanged.connect(lambda: self.execute([Command.CHANGE]))#connect to slot only after all painting is done
    self.setStyleSheet(f"QLineEdit, QComboBox {{ {self.comm.palette.get('secondaryText', 'color')} }}")


  def addRowText(self, item:str, label:str) -> QLineEdit:
    """
    Add a row with a combo-box to the form

    Args:
      item (str): property name in configuration file
      label (str): label used in form

    Returns:
      QTextEdit: text-edit widget with content
    """
    self.textFields[item]  = QLineEdit()
    if item in {'organization','rorid'}:
      self.textFields[item].setText(self.author['organizations'][0][item])
    else:
      self.textFields[item].setText(self.author[item])
    self.textFields[item].setAccessibleName(item)
    if item in {'organization', 'rorid','orcid'}:
      self.textFields[item] .editingFinished.connect(self.changedID)
    self.tabAuthorL.addRow(QLabel(label), self.textFields[item] )
    return self.textFields[item]


  def changedID(self) -> None:
    """
    Autofill based on orcid and rorid
    """
    sender = self.sender().accessibleName()                                       # type: ignore[attr-defined]
    if sender == 'rorid':
      if re.match(r'^\w{9}$', self.userRorid.text().strip() ) is not None:
        try:
          label = getRORIDLabel(self.userRorid.text().strip())
        except Exception as e:
          showMessage(self, 'Configuration error', f'Could not get the name of this organization from ror.org: {e}')
          return
        if label:
          self.userOrg.setText(label)
          self.orgaCB.setItemText(self.orgaCB.currentIndex(), label)
    elif sender == 'orcid':
      if re.match(r'^\w{4}-\w{4}-\w{4}-\w{4}$', self.userOrcid.text().strip() ) is not None:
        try:
          first, last = getORCIDName(self.userOrcid.text().strip())
        except Exception as e:
          showMessage(self, 'Configuration error', f'Could not get the name of this person from orcid.org: {e}')
          return
        self.userFirst.setText(first)
        self.userLast.setText(last)
    elif sender == 'organization':
      self.orgaCB.setItemText(self.orgaCB.currentIndex(), self.userOrg.text())
    else:
      logging.error('Did not understand sender: %s',sender, exc_info=True)
    return


  def save(self, configuration:dict[str,Any]) -> str:
    """
    Store the entries

    Args:
      configuration (dict): configuration to change

    Returns:
      str: reason for a restart; empty if none is required
    """
    self.author['first'] = self.userFirst.text().strip()
    self.author['last']  = self.userLast.text().strip()
    self.author['title'] = self.userTitle.text().strip()
    self.author['email'] = self.userEmail.text().strip()
    self.author['orcid'] = self.userOrcid.text().strip()
    organization = self.author['organizations'][self.orgaCB.currentIndex()]
    organization['organization'] = self.userOrg.text().strip()
    organization['rorid']        = self.userRorid.text().strip()
    configuration['authors'][0] = self.author
    return ''


  def execute(self, command:list[Any]) -> None:
    """
    Change the list of organizations

    Args:
      command (list[Any]): command emitted by the associated control
    """
    if command[0] is Command.ADD:
      self.orgaCB.addItem('- new -')
      if len(self.author['organizations'])<self.orgaCB.count():
        self.author['organizations'].append({'rorid':'', 'organization':''})
      self.orgaCB.setCurrentText('- new -')
      self.userRorid.setText('')
      self.userOrg.setText('')
    elif command[0] is Command.DELETE:
      k = self.orgaCB.currentIndex()
      if k>-1:
        self.author['organizations'].pop(k)
        self.lockSelfAuthor = True
        self.orgaCB.removeItem(k)
      self.lockSelfAuthor = False
      if self.orgaCB.count()==0:                                                     # always one to type into
        self.execute([Command.ADD])
    elif command[0] is Command.CHANGE and self.author['organizations']:
      j = self.orgaCbPreviousIndex
      if j<len(self.author['organizations']) and not self.lockSelfAuthor:
        self.author['organizations'][j]['organization'] = self.userOrg.text().strip()
        self.author['organizations'][j]['rorid']        = self.userRorid.text().strip()
      k = self.orgaCB.currentIndex()
      self.userRorid.setText(self.author['organizations'][k]['rorid'])
      self.userOrg.setText(self.author['organizations'][k]['organization'])
    self.orgaCbPreviousIndex = self.orgaCB.currentIndex()
    return


class Command(Enum):
  """ Commands used in this file """
  ADD    = 1
  DELETE = 2
  CHANGE = 3
