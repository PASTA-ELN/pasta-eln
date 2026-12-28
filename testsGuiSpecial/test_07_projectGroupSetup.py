#!/usr/bin/python3
"""Project groups and setup save only what the user agreed to (#690: 74, 76, 77, 78, 88, 109)"""
import copy
import sqlite3
from contextlib import closing
from pathlib import Path
import pytest
from PySide6.QtWidgets import QFileDialog, QMessageBox
from pasta_eln.configuration_file import CONFIGURATION_FILE_NAME, loadConfiguration, saveConfiguration
from pasta_eln.installation_tools import exampleData
from pasta_eln.ui.config import setup
from pasta_eln.ui.config.main import Command, Configuration
from pasta_eln.ui.config.project_group import Command as GroupCommand
from pasta_eln.ui.config.setup import Command as SetupCommand, ConfigurationSetup
from pasta_eln.ui.gui_communicate import Communicate
from pasta_eln.ui.main_window import Command as MainCommand, MainWindow
from tests.helpers import waitForBackend


@pytest.fixture
def questions(monkeypatch):
  """Titles of all questions; the answer is yes, except for the titles in 'no'"""
  asked, no = [], ['Restart required']
  def question(_parent, title, *_):
    asked.append(title)
    return QMessageBox.StandardButton.No if title in no else QMessageBox.StandardButton.Yes
  monkeypatch.setattr(QMessageBox, 'question', question)
  return asked, no


@pytest.fixture
def comm(qtbot, tmp_path):
  """Example data and a second project group 'old' with a database that has to be upgraded"""
  original = loadConfiguration()
  exampleData(True, None, 'research', '')
  configuration = copy.deepcopy(original)
  (tmp_path/'old').mkdir()
  with closing(sqlite3.connect(tmp_path/'old'/'pastaELN.db')) as connection:
    connection.execute('PRAGMA user_version=0')
    connection.execute('CREATE TABLE main (id TEXT)')
  configuration['projectGroups']['old'] = copy.deepcopy(original['projectGroups']['research'])
  configuration['projectGroups']['old']['local'] = {'path':str(tmp_path/'old')}
  saveConfiguration(configuration)
  communicate = Communicate('research')
  waitForBackend(qtbot, communicate)
  yield communicate
  communicate.shutdownBackendThread()
  saveConfiguration(original)


def selectFolder(monkeypatch, folder):
  """The user selects this folder"""
  monkeypatch.setattr(QFileDialog, 'getExistingDirectory', lambda *_: str(folder))


def test_upgrade(qtbot, comm, questions, monkeypatch, tmp_path):
  """76, 77: a declined upgrade saves nothing; an empty data folder needs no upgrade"""
  asked, no = questions
  no.append('Upgrade database?')
  before = loadConfiguration()
  window = MainWindow(comm)                                  # no addWidget: closing it stops the backend, too
  qtbot.waitUntil(lambda: bool(comm.projectID))
  window.execute([MainCommand.CHANGE_PG, 'old'])
  assert asked == ['Upgrade database?'] and comm.projectGroup == 'research'
  assert loadConfiguration()['defaultProjectGroup'] == comm.configuration['defaultProjectGroup'] == 'research'

  dialog = Configuration(comm)
  qtbot.addWidget(dialog)
  dialog.show()
  group = dialog.tabs['Project group']
  selectFolder(monkeypatch, tmp_path/'old')
  group.execute([GroupCommand.CHANGE_DIR])
  asked.clear()
  dialog.execute(Command.SAVE)
  assert asked == ['Upgrade database?'] and dialog.isVisible()
  assert loadConfiguration()['projectGroups'] == comm.configuration['projectGroups'] == before['projectGroups']
  (tmp_path/'empty').mkdir()
  selectFolder(monkeypatch, tmp_path/'empty')
  group.execute([GroupCommand.CHANGE_DIR])
  asked.clear()
  with qtbot.waitSignal(comm.docTypesChanged):
    dialog.execute(Command.SAVE)
  assert not comm.projectID
  assert not asked and not dialog.isVisible() and (tmp_path/'empty'/'pastaELN.db').is_file()
  assert (tmp_path/'empty').samefile(loadConfiguration()['projectGroups']['research']['local']['path'])


def test_addOnFolder(qtbot, comm, questions, monkeypatch, tmp_path):
  """74, 88: the user's add-ons are copied, nothing is overwritten, and the menus know them at once"""
  header = 'reqParameter = {}\ndescription = '
  for folder, files in {'mine':{'project_own.py':"'Own'", 'table_both.py':"'Mine'"},
                        'new': {'table_both.py':"'New'", 'project_bad.py':'missing'}}.items():
    (tmp_path/folder).mkdir()
    for name, description in files.items():
      (tmp_path/folder/name).write_text(f'{header}{description}\n')
  comm.configuration['projectGroups']['research']['addOnDir'] = str(tmp_path/'mine')
  dialog = Configuration(comm)
  qtbot.addWidget(dialog)
  selectFolder(monkeypatch, tmp_path/'new')
  dialog.tabs['Project group'].execute([GroupCommand.CHANGE_ADDON])
  dialog.execute(Command.SAVE)
  assert (tmp_path/'new'/'table_both.py').read_text() == f"{header}'New'\n"
  for configuration in (loadConfiguration(), comm.configuration):
    group = configuration['projectGroups']['research']
    assert group['addOnDir'] == str(tmp_path/'new')
    assert group['addOns'] == {'project':{'project_own':'Own'}, 'table':{'table_both':'New'}, 'extractors':{},
                               'definition':{}, 'form':{}}


def test_setup(qtbot, comm, questions, monkeypatch, tmp_path):
  """78, 109: setup keeps all files and uses the selected folder; it reports only shortcuts that exist"""
  _, no = questions
  no.append('Create example project?')
  monkeypatch.setenv('HOME', str(tmp_path/'home'))
  monkeypatch.setenv('USERPROFILE', str(tmp_path/'home'))
  monkeypatch.setattr(setup, 'hardRestart', lambda: None)
  (tmp_path/'home').mkdir()
  data = tmp_path/'data'
  data.mkdir()
  (data/'precious.txt').write_text('x')
  selectFolder(monkeypatch, data)
  def run():
    dialog = ConfigurationSetup(comm)
    qtbot.addWidget(dialog)
    dialog.execute([SetupCommand.ANALYSE])
    return dialog.mainText
  # new configuration; no Desktop folder yet
  # expected error: Could not create desktop shortcut
  assert 'Shortcut was created: application menu\n' in run()
  after = loadConfiguration()
  assert data.samefile(after['projectGroups']['research']['local']['path']) and (data/'precious.txt').is_file()
  # incomplete configuration
  del after['qrPrinter']
  saveConfiguration(after)
  selectFolder(monkeypatch, tmp_path/'old')
  (tmp_path/'home'/'Desktop').mkdir()
  text = run()
  assert 'Configuration was repaired' in text and 'Shortcut was created: desktop, application menu\n' in text
  assert (Path.home()/'Desktop'/'pastaELN.desktop').is_file() and (Path.home()/CONFIGURATION_FILE_NAME).is_file()
  assert loadConfiguration() == after | {'qrPrinter':{}}
