#!/usr/bin/python3
"""Items, folders and projects must survive: rerun extractors, duplicate item, create example project (#690: 1, 6, 12, 13)"""
import copy
from pathlib import Path
import pytest
from PySide6.QtWidgets import QMenu, QMessageBox
from pasta_eln.backend_worker.backend import Backend
from pasta_eln.backend_worker.worker import Task
from pasta_eln.configuration_file import getConfiguration, saveConfiguration
from pasta_eln.installation_tools import exampleData
from pasta_eln.ui.config.setup import Command as SetupCommand
from pasta_eln.ui.config.setup import ConfigurationSetup
from pasta_eln.ui.details.context import DetailContext, DetailOrigin
from pasta_eln.ui.details.details import Details
from pasta_eln.ui.form.form import Form
from pasta_eln.ui.gui_communicate import Communicate
from tests.helpers import waitForBackend, waitForWorker


@pytest.fixture
def comm(qtbot):
  """Fresh example data in project group research, opened by the GUI"""
  exampleData(True, None, 'research', '')
  communicate = Communicate('research')
  waitForBackend(qtbot, communicate)
  yield communicate
  communicate.shutdownBackendThread()


def readDB(sql, *parameters, group='research'):
  """Look into the database, independent of the GUI"""
  backend = Backend(group)
  try:
    return backend.db.cursor.execute(sql, parameters).fetchall()
  finally:
    backend.exit()


def findAction(menu, text):
  """Visible menu entry incl. sub-menus, None if there is none"""
  for item in menu.actions():
    if isinstance(item.menu(), QMenu):
      if found := findAction(item.menu(), text):
        return found
    elif item.isVisible() and item.text() == text:
      return item
  return None


def test_rerunExtractors(qtbot, comm):
  """Folders have no extraction menu, a failing extractor changes nothing, a changed type keeps ID and locations"""
  details = Details(comm)
  qtbot.addWidget(details)
  worker = comm.backendThread.worker
  def openMenu(docID):
    comm.changeDetails.emit(DetailContext(docID, origin=DetailOrigin.TABLE))
    qtbot.waitUntil(lambda: details.data.get('id') == docID)
    details.paintActionsMenu()
    return findAction(details.actionsMenu, 'Rerun extractors')
  sqlAll = 'SELECT main.id, idx, stack, path, name, type, image, comment, dateModified FROM main JOIN branches USING(id) ORDER BY 1,2'
  before = readDB(sqlAll)
  propertiesBefore = readDB('SELECT * FROM properties ORDER BY 1,2')

  # 1: folders and projects, also if requested by a list
  folderIDs = [row[0] for row in before if row[5] in ('x0', 'x1')]
  sampleID  = next(row[0] for row in before if row[5] == 'sample')
  assert all(openMenu(docID) is None for docID in [folderIDs[0], folderIDs[-1], sampleID])
  report = waitForWorker(qtbot, worker.beSendTaskReport, lambda: comm.uiRequestTask.emit(
                         Task.EXTRACTOR_RERUN, {'docIDs': folderIDs, 'recipe': ''}))[1]
  assert f'updated 0 of {len(folderIDs)}' in report
  assert readDB(sqlAll) == before

  # 12: file cannot be read
  docID, path = next((row[0], row[3]) for row in before if row[4] == 'simple.png')
  assert len([row for row in before if row[0] == docID]) == 2                                  # two locations
  file = comm.basePath/readDB('SELECT path FROM branches WHERE id=? AND idx=0', docID)[0][0]
  content = file.read_bytes()
  file.write_bytes(b'not a png')
  report = waitForWorker(qtbot, worker.beSendTaskReport, openMenu(docID).trigger)[1]
  assert 'updated 0 of 1' in report and 'simple.png' in report
  assert readDB(sqlAll) == before
  assert readDB('SELECT * FROM properties ORDER BY 1,2') == propertiesBefore

  # 12: file can be read, type changes; 62: Details shows the new type
  file.write_bytes(content)
  waitForWorker(qtbot, worker.beSendDoc, lambda: (comm.uiSendSQL.emit([
    {'type': 'one', 'cmd': "UPDATE main SET type='-', name='my name' WHERE id=?", 'list': (docID,)}]),
    comm.uiRequestDoc.emit(docID)), lambda doc: doc['type'] == ['-'])
  report = waitForWorker(qtbot, worker.beSendTaskReport, openMenu(docID).trigger)[1]
  assert 'updated 1 of 1' in report
  def essential(rows):
    return [(row[0:4], row[5], row[7]) for row in rows]                         # ID, locations, type, comment
  assert essential(readDB(sqlAll)) == essential(before)
  assert readDB('SELECT name FROM main WHERE id=?', docID) == [('my name',)]
  qtbot.waitUntil(lambda: details.data['type'] == ['measurement', 'image'])


def test_duplicateItem(qtbot, comm):
  """Items with a file cannot be duplicated; the copy of others is new, and the original stays as it was"""
  def openForm(docID):
    form = Form(comm, {'id': docID})
    qtbot.addWidget(form)
    qtbot.waitUntil(lambda: 'type' in form.doc)
    return form, form.duplicateAction.isVisible()
  ids = dict(readDB('SELECT name, id FROM main'))
  for name in ('simple.csv', 'Example_SOP.md', 'Data files', 'PASTAs Example Project'):
    form, canDuplicate = openForm(ids[name])
    assert not canDuplicate, name
    form.reject()

  sampleID = ids['Example sample']
  comm.uiSendSQL.emit([{'type': 'one', 'cmd': "UPDATE main SET externalId='4711' WHERE id=?", 'list': (sampleID,)}])
  form, canDuplicate = openForm(sampleID)
  assert canDuplicate
  sql = 'SELECT key, value, unit FROM properties WHERE id=? ORDER BY 1'
  original = (readDB('SELECT * FROM branches WHERE id=?', sampleID), readDB(sql, sampleID))
  qrCodes = readDB('SELECT * FROM qrCodes ORDER BY 2')
  assert [row[0] for row in qrCodes] == [sampleID, sampleID]
  form.duplicateAction.trigger()
  form.key_0.setText('copy of sample')
  newID = waitForWorker(qtbot, comm.backendThread.worker.beSendDoc, form.saveBtn.click,
                        lambda doc: doc.get('name') == 'copy of sample')[0]['id']
  assert newID != sampleID
  assert readDB("SELECT id, name, externalId FROM main WHERE type='sample' ORDER BY name") == \
    [(sampleID, 'Example sample', '4711'), (newID, 'copy of sample', '')]
  assert (readDB('SELECT * FROM branches WHERE id=?', sampleID), readDB(sql, sampleID)) == original
  assert [row[:2] for row in readDB(sql, newID)] == [row[:2] for row in original[1]]
  assert len(readDB('SELECT * FROM branches WHERE id=?', newID)) == 1
  assert readDB('SELECT * FROM qrCodes ORDER BY 2') == qrCodes       # original keeps its codes, copy has none


def test_exampleProject(qtbot, monkeypatch, tmp_path):
  """The example is added to the open project group; nothing but a previous example is removed"""
  exampleData(True, None, 'research', '')
  configuration, _ = getConfiguration()
  original = copy.deepcopy(configuration)
  configuration['projectGroups']['lab2'] = copy.deepcopy(configuration['projectGroups']['research'])
  configuration['projectGroups']['lab2']['local']['path'] = str(tmp_path)
  saveConfiguration(configuration)
  try:
    backend = Backend('lab2')
    projectID = backend.addData('x0', {'name': 'My project'})['id']
    backend.changeHierarchy(projectID)
    itemID = backend.addData('measurement', {'name': 'simple.csv', 'comment': 'mine'})['id']
    projectPath = backend.basePath/backend.db.getDoc(projectID)['branch'][0]['path']
    backend.exit()
    # expected error: File "MyProject/data.txt" is on disk but not in the database
    (projectPath/'data.txt').write_text('my data')
    researchPath = Path(configuration['projectGroups']['research']['local']['path'])
    researchFiles = sorted(researchPath.rglob('*'))
    researchItems = readDB('SELECT * FROM main ORDER BY id')

    communicate = Communicate('lab2')
    waitForBackend(qtbot, communicate)
    answers = {'Create example project?': QMessageBox.StandardButton.Yes}
    monkeypatch.setattr(QMessageBox, 'question',
                        lambda _parent, title, *_: answers.get(title, QMessageBox.StandardButton.No))
    sqlExample = "SELECT id, path FROM main JOIN branches USING(id) WHERE name='PASTAs Example Project'"
    exampleIDs = set()
    for _ in range(2):                                            # second time: replaces the previous example
      setup = ConfigurationSetup(communicate)
      qtbot.addWidget(setup)
      setup.execute([SetupCommand.ANALYSE])
      examples = readDB(sqlExample, group='lab2')
      assert len(examples) == 1 and (tmp_path/examples[0][1]/'002_DataFiles'/'simple.csv').is_file()
      exampleIDs.add(examples[0][0])
      if len(exampleIDs) == 1:
        (tmp_path/examples[0][1]/'note.txt').write_text('my note')
        (tmp_path/'CommonFiles'/'Example_SOP.md').write_text('# my changes')
    communicate.shutdownBackendThread()

    assert len(exampleIDs) == 2
    assert (tmp_path/f'trash_{examples[0][1]}'/'note.txt').read_text() == 'my note'
    assert (tmp_path/'CommonFiles'/'Example_SOP.md').read_text() == '# my changes'
    assert (projectPath/'data.txt').read_text() == 'my data'
    assert readDB('SELECT name, comment FROM main WHERE id=?', itemID, group='lab2') == [('simple.csv', 'mine')]
    assert not readDB('SELECT * FROM branches WHERE stack NOT LIKE ? AND stack NOT LIKE ?', f'{projectID}%',
                      f'{examples[0][0]}%', group='lab2')                    # nothing left of the old example
    assert sorted(researchPath.rglob('*')) == researchFiles                         # other group is untouched
    assert readDB('SELECT * FROM main ORDER BY id') == researchItems
  finally:
    saveConfiguration(original)
