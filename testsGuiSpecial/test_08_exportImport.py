#!/usr/bin/python3
"""Export, import and upload transfer all items, and only what the user agreed to (#690: 14, 15, 16, 115, 116)"""
import copy
import json
import shutil
import sqlite3
from contextlib import closing
from pathlib import Path
from zipfile import ZipFile
import pytest
from PySide6.QtWidgets import QDialog, QFileDialog
from pasta_eln.backend_worker.worker import Task
from pasta_eln.configuration_file import loadConfiguration, saveConfiguration
from pasta_eln.installation_tools import exampleData
from pasta_eln.ui.data_hierarchy import doc_types_eln
from pasta_eln.ui.gui_communicate import Communicate
from pasta_eln.ui.main_window import Command, MainWindow
from pasta_eln.ui.repositories.upload_gui import Command as UploadCommand, UploadGUI
from tests.helpers import waitForBackend


@pytest.fixture
def window(qtbot, monkeypatch, tmp_path):
  """Main window with the example project"""
  original = loadConfiguration()
  exampleData(True, None, 'research', '')
  configuration = copy.deepcopy(original)
  configuration['authors'] = [{'first':'Ada', 'last':'Love', 'title':'', 'email':'a@b.c', 'orcid':'0000-1',
                               'organizations':[{'organization':'FZJ', 'rorid':''}]}]
  configuration['repositories'] = {'zenodo':{'url':'https://z', 'key':'Z'},
                                   'dataverse':{'url':'https://d', 'key':'D', 'dataverse':'dvB'}}
  saveConfiguration(configuration)
  monkeypatch.setattr(MainWindow, 'showReport', lambda *_: None)
  monkeypatch.setattr(QFileDialog, 'getSaveFileName', lambda *_: (str(tmp_path/'export.eln'), ''))
  monkeypatch.setattr(QFileDialog, 'getOpenFileName', lambda *_: (str(tmp_path/'export.eln'), ''))
  comm = Communicate('research')
  result = MainWindow(comm)
  waitForBackend(qtbot, comm)
  qtbot.waitUntil(lambda: bool(comm.projectID))
  yield result
  qtbot.wait(1000)                                                                      # views finish loading
  comm.shutdownBackendThread()
  saveConfiguration(original)


def run(qtbot, comm, action):
  """Report of the backend after this action"""
  with qtbot.waitSignal(comm.backendThread.worker.beSendTaskReport, timeout=30_000) as signal:
    action()
  assert signal.args[0] is not Task.ERROR, signal.args[1]
  return signal.args[1]


def sql(comm, command, *values):
  """Read or change the database"""
  with closing(sqlite3.connect(comm.basePath/'pastaELN.db')) as connection, connection:
    return connection.execute(command, values).fetchall()


def items(comm, projID):
  """Name, item type and file name of all items of a project"""
  return sorted((name, docType, Path(path or '').name if not docType.startswith('x') else '') for name, docType, path
                in sql(comm, 'SELECT m.name, m.type, b.path FROM main m JOIN branches b ON m.id=b.id '
                             'WHERE b.stack LIKE ?', f'{projID}/%'))


def exported(fileName):
  """Names of all items in an ELN file"""
  with ZipFile(fileName) as elnFile:
    graph = json.loads(elnFile.read(next(i for i in elnFile.namelist() if i.endswith('metadata.json'))))['@graph']
  return {i.get('name') for i in graph if i['@type'] in ('File', 'Dataset')}


def newProject(qtbot, comm):
  """Create an empty project and open it"""
  comm.uiRequestTask.emit(Task.ADD_DOC, {'hierStack':[], 'docType':'x0', 'doc':{'name':'Target'}})
  qtbot.waitUntil(lambda: bool(sql(comm, "SELECT id FROM main WHERE name='Target'")))
  comm.projectID = sql(comm, "SELECT id FROM main WHERE name='Target'")[0][0]


def test_roundtrip(qtbot, window, tmp_path):
  """14, 115: all items keep their type and file; the report counts the items that are left out"""
  comm, source = window.comm, window.comm.projectID
  csvID = sql(comm, "SELECT id FROM main WHERE name='simple.csv'")[0][0]
  sql(comm, "UPDATE main SET name='My curve' WHERE id=?", csvID)
  hidden = sql(comm, "SELECT id FROM main WHERE name='story.odt'")[0][0]
  comm.uiRequestTask.emit(Task.HIDE_SHOW, {'docID':hidden})
  before = items(comm, source)
  left   = [i for i in before if i[1].startswith('-') or i[0]=='story.odt']
  report = run(qtbot, comm, lambda: window.execute(Command.EXPORT_ELN))
  unidentified = len([i for i in left if i[0]!='story.odt'])
  assert f'1 hidden item(s) and {unidentified} unidentified item(s) were not exported.' in report
  comm.uiRequestTask.emit(Task.DELETE_DOC, {'docID':source, 'stack':source})      # like another project group
  qtbot.waitUntil(lambda: not items(comm, source))
  newProject(qtbot, comm)
  run(qtbot, comm, lambda: window.execute(Command.IMPORT_ELN))
  after = items(comm, comm.projectID)
  assert after[1:] and [i for i in after if i[0]!='PASTAs Example Project'] == [i for i in before if i not in left]


def test_neverOverwrite(qtbot, window, tmp_path):
  """14: a file with the same name in the project is kept"""
  comm = window.comm
  csvID = sql(comm, "SELECT id FROM main WHERE name='simple.csv'")[0][0]
  run(qtbot, comm, lambda: comm.uiRequestTask.emit(Task.EXPORT_ELN,
                   {'fileName':str(tmp_path/'export.eln'), 'docIDs':[csvID], 'docTypes':[]}))
  newProject(qtbot, comm)
  folder = comm.basePath/sql(comm, 'SELECT path FROM branches WHERE id=?', comm.projectID)[0][0]
  (folder/'simple.csv').write_text('mine')
  run(qtbot, comm, lambda: window.execute(Command.IMPORT_ELN))
  original = next(comm.basePath.glob('PastasExampleProject/*/simple.csv'))
  assert (folder/'simple.csv').read_text() == 'mine'
  assert (folder/'simple_1.csv').read_bytes() == original.read_bytes()


def test_cancelImport(qtbot, window, monkeypatch):
  """116: Cancel stops the import of the items; skipping all item types does not"""
  comm = window.comm
  run(qtbot, comm, lambda: window.execute(Command.EXPORT_ELN))
  newProject(qtbot, comm)
  comm.dataHierarchyNodes['sample'] = comm.dataHierarchyNodes['sample'][1:]                     # types differ
  requests = []
  comm.uiRequestTask.connect(lambda task, _: requests.append(task))
  monkeypatch.setattr(doc_types_eln.DocTypeImportDialog, 'exec', lambda _: QDialog.DialogCode.Rejected)
  window.execute(Command.IMPORT_ELN)
  assert not requests and not items(comm, comm.projectID)
  monkeypatch.setattr(doc_types_eln.DocTypeImportDialog, 'exec', lambda _: QDialog.DialogCode.Accepted)
  run(qtbot, comm, lambda: window.execute(Command.IMPORT_ELN))
  assert items(comm, comm.projectID)


def test_upload(qtbot, window, monkeypatch, tmp_path):
  """15, 16: the published dataset contains the items and the metadata"""
  class Reply:
    """Answer of a repository"""
    ok, text = True, ''
    def __init__(self, status, content):
      self.status_code, self.content = status, content
    def json(self):
      """Content"""
      return self.content
  sent, published = [], {'protocol':'doi', 'authority':'1', 'identifier':'X', 'persistentUrl':'u', 'persistentId':'p'}
  def post(url, **kwargs):
    sent.append(kwargs.get('json'))
    if 'files' in kwargs:
      stream = kwargs['files']['file']
      with open(tmp_path/'sent.eln', 'wb') as fOut:
        shutil.copyfileobj(stream[1] if isinstance(stream, tuple) else stream, fOut)
    status = 202 if url.endswith('actions/publish') else \
             201 if url.endswith(('depositions', 'files', 'datasets')) else 200
    return Reply(status, {'id':7, 'doi':'d', 'doi_url':'u', 'data':published})
  monkeypatch.setattr('requests.post', post)
  comm = window.comm
  for zenodo in (True, False):
    sent.clear()
    dialog = UploadGUI(comm)
    qtbot.addWidget(dialog)
    qtbot.waitUntil(lambda dialog=dialog: bool(dialog.allCheckboxes))
    dialog.leTitle.setText('My title')
    dialog.leDescription.setText('My description')
    dialog.leKeywords.setText('k1, k2')
    dialog.leCategory.setText('Engineering')
    dialog.allCheckboxes['workflow'].setChecked(False)
    assert 'successfully' in run(qtbot, comm, lambda d=dialog, z=zenodo: d.execute((UploadCommand.UPLOAD, z)))
    names = exported(tmp_path/'sent.eln')
    assert {'Example sample', 'simple.csv', 'simple.png'} <= names and 'procedure.md' not in names
  fields = {i['typeName']:i['value'] for i in sent[0]['datasetVersion']['metadataBlocks']['citation']['fields']}
  assert {k:v if isinstance(v, str) else [i if isinstance(i, str) else {k1:v1['value'] for k1, v1 in i.items()}
                                          for i in v] for k, v in fields.items()} == {
    'title':'My title', 'subject':['Engineering'], 'dsDescription':[{'dsDescriptionValue':'My description'}],
    'author':[{'authorName':'Love, Ada', 'authorIdentifier':'0000-1', 'authorIdentifierScheme':'ORCID',
               'authorAffiliation':'FZJ'}],
    'datasetContact':[{'datasetContactName':'Love, Ada', 'datasetContactEmail':'a@b.c'}],
    'keyword':[{'keywordValue':'k1'}, {'keywordValue':'k2'}]}
