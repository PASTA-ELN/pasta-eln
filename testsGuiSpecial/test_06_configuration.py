#!/usr/bin/python3
"""The configuration saves the entries of all tabs or nothing, and servers only after they were verified
(#690: 17, 26, 27, 30, 31, 32, 44, 73, 75, 85, 90, 101)"""
import copy
import pytest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QMessageBox
from pasta_eln.configuration_file import loadConfiguration, saveConfiguration
from pasta_eln.constants import configurationGUI
from pasta_eln.installation_tools import exampleData
from pasta_eln.ui.config import add_on_parameter, authors, main, project_group
from pasta_eln.ui.config.add_on_parameter import Command as AddOnCommand
from pasta_eln.ui.config.authors import Command as AuthorCommand
from pasta_eln.ui.config.main import Command, Configuration
from pasta_eln.ui.config.project_group import Command as GroupCommand
from pasta_eln.ui.gui_communicate import Communicate
from pasta_eln.ui.repositories import config as repositories
from pasta_eln.ui.repositories.config import Command as RepositoryCommand
from tests.helpers import waitForBackend

ELAB   = {'url':'https://elab.org/api/v2/', 'key':'K', 'config':{'title':'Mine','id':2,'canRead':'','canWrite':''}}
KEY_Z  = 'z'*60
KEY_D  = '12345678-1234-1234-1234-123456789012'
SERVICE= '<service xmlns="http://www.w3.org/2007/app" xmlns:a="http://www.w3.org/2005/Atom">' \
         '<collection href="https://d/dvA"><a:title>Alpha</a:title></collection>' \
         '<collection href="https://d/dvB"><a:title>Beta</a:title></collection></service>'


class Reply:
  """Answer of a server"""
  def __init__(self, status, content=None, text=''):
    self.status_code, self.content, self.text, self.ok = status, content, text, status<400

  def json(self):
    """Content; an error if it is not JSON, e.g. a web page"""
    if self.content is None:
      raise ValueError('no JSON')
    return self.content


class Server:
  """All servers: eLabFTW, Zenodo and Dataverse; offline or with one valid key each"""
  def __init__(self):
    self.calls, self.patched, self.offline = [], [], False

  def request(self, _session, method, url, **kwargs):
    """Replaces requests.Session.request"""
    self.calls.append(url)
    if self.offline:
      raise ConnectionError('offline')
    headers = kwargs.get('headers') or {}
    if method.upper()=='PATCH':
      self.patched.append(url)
      return Reply(200, {})
    if url.startswith('https://elab.org/api/v2/'):
      if headers.get('Authorization') != 'K':
        return Reply(401, {})
      if url.endswith('info'):
        return Reply(200, {'elabftw_version':'5.3.0'})
      if 'items?q' in url:
        return Reply(200, [{'title':t,'id':i,'canread':'','canwrite':''} for t, i in (('Other',1),('Mine',2))])
      return Reply(200, {'body':'', 'state':1})
    if url=='https://zenodo.org/api/deposit/depositions':
      return Reply(200, []) if headers['Authorization']==f'Bearer {KEY_Z}' else Reply(403, {})
    if url.startswith('https://dv.org'):
      return Reply(200, {'data':{'version':'6'}}, SERVICE)
    return Reply(404)


@pytest.fixture
def server(monkeypatch):
  """Servers without network"""
  result = Server()
  monkeypatch.setattr('requests.sessions.Session.request',
                      lambda session, method, url, **kwargs: result.request(session, method, url, **kwargs))
  return result


@pytest.fixture
def comm(qtbot, tmp_path):
  """Example data and a second project group"""
  original = loadConfiguration()
  exampleData(True, None, 'research', '')
  configuration = copy.deepcopy(original)
  (tmp_path/'lab2').mkdir()
  configuration['projectGroups'] = {name: copy.deepcopy(original['projectGroups']['research'])
                                    for name in ('research','lab2')}
  configuration['projectGroups']['lab2'] |= {'local':{'path':str(tmp_path/'lab2')}, 'remote':copy.deepcopy(ELAB)}
  configuration['authors'] = [{'first':'A', 'last':'B', 'title':'', 'email':'', 'orcid':'',
                               'organizations':[{'organization':i, 'rorid':''} for i in ('One','Two')]}]
  configuration['repositories'] = {'zenodo':   {'url':'https://zenodo.org', 'key':KEY_Z},
                                   'dataverse':{'url':'https://dv.org', 'key':KEY_D, 'dataverse':'dvB'}}
  configuration['addOnParameter'] = {'addon':{'url':'U', 'user':'V'}}
  saveConfiguration(configuration)
  communicate = Communicate('research')
  waitForBackend(qtbot, communicate)
  yield communicate
  communicate.shutdownBackendThread()
  saveConfiguration(original)


@pytest.fixture
def messages(monkeypatch):
  """Texts of all messages; questions are answered by yes, but no restart"""
  texts = []
  for module in (main, project_group, authors, add_on_parameter, repositories):
    monkeypatch.setattr(module, 'showMessage', lambda _parent, _title, text, *_: texts.append(text))
  monkeypatch.setattr(QMessageBox, 'question', lambda _parent, title, *_: QMessageBox.StandardButton.No
                      if title=='Restart required' else QMessageBox.StandardButton.Yes)
  return texts


def openTabs(qtbot, comm, *names):
  """Open the configuration and some of its tabs"""
  dialog = Configuration(comm)
  qtbot.addWidget(dialog)
  dialog.show()
  for name in names:
    dialog.tabW.setCurrentWidget(dialog.placeholders[name])
  return dialog, *(dialog.tabs[name] for name in names)


def refused(dialog, messages, tabName):
  """Save is refused with one message: nothing saved, the dialog stays open and shows the tab"""
  before = loadConfiguration()
  messages.clear()
  dialog.execute(Command.SAVE)
  assert len(messages)==1 and dialog.isVisible() and loadConfiguration()==before
  assert dialog.tabW.tabText(dialog.tabW.currentIndex()) == tabName
  messages.clear()


def save(dialog):
  """Save and return the stored configuration"""
  dialog.execute(Command.SAVE)
  assert not dialog.isVisible()
  return loadConfiguration()


ALL = ('Project group', 'Interface', 'Author', 'Repository', 'Add-on parameters')


def test_all_or_nothing(qtbot, comm, server, messages):
  """27, 31, 32, 73: Save without a change changes nothing; Cancel discards all tabs; Save stores all tabs"""
  assert all(value[1] in value[2] for section in configurationGUI.values() for key, value in section.items()
             if key != 'scanExcludePatterns')
  before = loadConfiguration()
  assert save(openTabs(qtbot, comm, *ALL)[0]) == before

  def change():
    dialog, group, interface, author, repository, _ = openTabs(qtbot, comm, *ALL)
    group.commonFolder.clear()
    qtbot.keyClicks(group.commonFolder, 'Shared')
    interface.imageSizeDetails.setCurrentText('300')
    author.execute([AuthorCommand.DELETE])
    author.userFirst.setText('New')
    repository.urlDatavese.clear()
    repository.apiDataverse.clear()
    return dialog
  for leave in (lambda dialog: dialog.execute(Command.CANCEL), lambda dialog: dialog.close(),
                lambda dialog: qtbot.keyClick(dialog.tabs['Author'].userFirst, Qt.Key_Escape)):
    dialog = change()
    leave(dialog)
    assert not dialog.isVisible()
    comm.saveUIState()                                                                 # as when closing PASTA
    assert loadConfiguration() == before

  starts = []
  comm.commSendConfiguration.connect(lambda *_: starts.append(True))
  after = save(change())
  assert len(starts)==1 and not messages and not server.calls
  before['projectGroups']['research']['commonFolder'] = 'Shared'
  before['GUI']['imageSizeDetails'] = 300
  before['authors'][0] |= {'first':'New', 'organizations':[{'organization':'Two', 'rorid':''}]}
  del before['repositories']['dataverse']
  assert after == before == comm.configuration
  assert openTabs(qtbot, comm, 'Project group')[1].commonFolder.text() == 'Shared'


def test_project_groups(qtbot, comm, server, messages, monkeypatch, tmp_path):
  """17, 30: add and remove project groups"""
  before = loadConfiguration()
  dialog, group = openTabs(qtbot, comm, 'Project group')
  for name in ('lab2', '', 'ab', 'a b c'):
    monkeypatch.setattr(project_group.QInputDialog, 'getText', lambda *_, name=name: (name, True))
    group.execute([GroupCommand.NEW])
    assert len(messages)==1 and group.selectGroup.count()==2
    messages.clear()
  monkeypatch.setattr(project_group.QInputDialog, 'getText', lambda *_: ('lab3', True))
  group.execute([GroupCommand.NEW])
  group.selectGroup.setCurrentText('lab2')
  refused(dialog, messages, 'Project group')                                                  # no data folder
  assert group.selectGroup.currentText() == 'lab3'
  (tmp_path/'lab3').mkdir()
  monkeypatch.setattr(project_group.QFileDialog, 'getExistingDirectory', lambda *_: str(tmp_path/'lab3'))
  group.execute([GroupCommand.CHANGE_DIR])
  after = save(dialog)
  assert (tmp_path/'lab3').samefile(after['projectGroups']['lab3']['local']['path'])
  assert after['projectGroups']['lab3']['addOnDir'] == before['projectGroups']['research']['addOnDir']
  assert {k:v for k,v in after['projectGroups'].items() if k!='lab3'} == before['projectGroups']

  dialog, group = openTabs(qtbot, comm, 'Project group')
  for name in ('research', 'lab3'):
    group.selectGroup.setCurrentText(name)
    group.execute([GroupCommand.DEL])
  group.execute([GroupCommand.DEL])
  assert len(messages)==1 and group.selectGroup.currentText()=='lab2'
  after = save(dialog)
  assert after['projectGroups'] == {'lab2':before['projectGroups']['lab2']} and after['defaultProjectGroup']=='lab2'
  assert comm.projectGroup=='lab2' and not server.calls
  qtbot.waitUntil(lambda: (tmp_path/'lab2'/'pastaELN.db').is_file())


def test_elabftw(qtbot, comm, server, messages):
  """85, 101: eLabFTW entries have to be verified"""
  dialog, group = openTabs(qtbot, comm, 'Project group')
  group.serverLabel.setText('wrong.org')
  group.execute([GroupCommand.TEST_SERVER])                                                              # 404
  assert len(messages)==1 and 'FF0000' in group.row3Button.styleSheet()
  group.serverLabel.setText('elab.org')
  assert not group.row3Button.styleSheet()                                             # changed: not verified
  group.execute([GroupCommand.TEST_SERVER])
  assert '00FF00' in group.row3Button.styleSheet() and group.serverLabel.text()==ELAB['url']
  refused(dialog, messages, 'Project group')
  for key, offline in (('', False), ('wrong', False), ('K', True)):
    group.apiKeyLabel.setText(key)
    server.offline = offline
    messages.clear()
    group.execute([GroupCommand.TEST_APIKEY])
    assert len(messages)==1
  server.offline = False
  messages.clear()
  group.execute([GroupCommand.TEST_APIKEY])
  assert not messages and group.serverProjectGroupLabel.currentIndex()==-1                   # not preselected
  refused(dialog, messages, 'Project group')
  group.serverProjectGroupLabel.setCurrentIndex(1)
  group.serverProjectGroupLabel.activated.emit(1)
  refused(dialog, messages, 'Project group')
  server.offline = True
  group.execute([GroupCommand.TEST_SERVERPG])
  assert len(messages)==1 and not server.patched
  server.offline = False
  group.execute([GroupCommand.TEST_SERVERPG])
  assert server.patched == [f'{ELAB["url"]}items/2']
  group.serverProjectGroupLabel.setCurrentIndex(0)
  group.serverProjectGroupLabel.activated.emit(0)                            # other block: not verified again
  refused(dialog, messages, 'Project group')
  group.serverProjectGroupLabel.setCurrentIndex(1)
  group.serverProjectGroupLabel.activated.emit(1)
  assert save(dialog)['projectGroups']['research']['remote'] == ELAB
  # a changed entry of a group that is not shown; removing the server
  dialog, group = openTabs(qtbot, comm, 'Project group')
  group.apiKeyLabel.setText('other')
  group.selectGroup.setCurrentText('lab2')
  refused(dialog, messages, 'Project group')
  assert group.selectGroup.currentText() == 'research'
  group.selectGroup.setCurrentText('lab2')
  assert group.serverProjectGroupLabel.currentText() == 'Mine'
  group.selectGroup.setCurrentText('research')
  group.serverLabel.clear()
  group.apiKeyLabel.clear()
  after = save(dialog)['projectGroups']
  assert after['research']['remote'] == {} and after['lab2']['remote'] == ELAB


def test_repositories(qtbot, comm, server, messages):
  """27, 32, 75, 85, 101: repositories have to be verified; other tabs are not saved if this fails"""
  dialog, repository, author = openTabs(qtbot, comm, 'Repository', 'Author')
  author.userFirst.setText('New')
  repository.apiZenodo.setText('y'*60)
  refused(dialog, messages, 'Repository')
  repository.execute([RepositoryCommand.CHECK_ZENODO])
  assert len(messages)==1 and 'FF0000' in repository.zenodoButton.styleSheet()
  refused(dialog, messages, 'Repository')
  repository.apiZenodo.setText(KEY_Z)
  server.offline = True
  for command in (RepositoryCommand.CHECK_ZENODO, RepositoryCommand.CHECK_DV1, RepositoryCommand.CHECK_DV2):
    messages.clear()
    repository.execute([command])
    assert len(messages)==1
  server.offline = False
  repository.execute([RepositoryCommand.CHECK_ZENODO])
  assert '00FF00' in repository.zenodoButton.styleSheet()
  repository.execute([RepositoryCommand.CHECK_DV2])
  assert repository.dvDataverse.count()==2 and repository.dvDataverse.currentData()=='dvB'
  repository.dvDataverse.setCurrentIndex(0)
  after = save(dialog)
  assert after['repositories'] == {'zenodo':   {'url':'https://zenodo.org', 'key':KEY_Z},
                                   'dataverse':{'url':'https://dv.org', 'key':KEY_D, 'dataverse':'dvA'}}
  assert after['authors'][0]['first'] == 'New'


def test_author_addon(qtbot, comm, server, messages, monkeypatch, tmp_path):
  """26, 44, 101: first organization of an author; add-on parameters"""
  comm.configuration['authors'][0]['organizations'] = []
  addOns = tmp_path/'addons'
  addOns.mkdir()
  (addOns/'project_x.py').write_text("reqParameter = {'url':'the URL', 'user':'the user'}\n")
  comm.configuration['projectGroups']['research']['addOns']['project'] = {'project_x':'X'}
  comm.configuration['addOnParameter'] = {'project_x':{'url':'U', 'user':'V', 'old':'O'}, 'other':{'key':'W'}}
  comm.addOnPath = str(addOns)
  dialog, author, parameters = openTabs(qtbot, comm, 'Author', 'Add-on parameters')
  server.offline = True
  author.userOrcid.setText('0000-0001-2345-6789')
  author.userOrcid.editingFinished.emit()
  assert len(messages)==1
  author.userOrg.setText('First')
  parameters.execute([AddOnCommand.SCAN])
  assert not parameters.scanBtn.isEnabled()
  fields = {param: lineEdit for _, _, param, lineEdit in parameters.allLineEdits}
  fields['user'].setText('new')
  after = save(dialog)
  assert after['authors'][0]['organizations'] == [{'rorid':'', 'organization':'First'}]
  assert after['addOnParameter'] == {'project_x':{'url':'U', 'user':'new', 'old':'O'}, 'other':{'key':'W'}}
