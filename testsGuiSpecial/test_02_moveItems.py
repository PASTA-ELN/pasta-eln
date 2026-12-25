#!/usr/bin/python3
"""Moving files and folders must not overwrite, nest or lose anything (#690: 2, 7, 8, 10, 11, 21, 46, 47, 95)"""
import pytest
from PySide6.QtCore import QModelIndex, Qt
from pasta_eln.backend_worker.backend import Backend
from pasta_eln.backend_worker.worker import Task
from pasta_eln.installation_tools import exampleData
from pasta_eln.ui.form.form import Form
from pasta_eln.ui.gui_communicate import Communicate
from pasta_eln.ui.project.project import Project
from tests.helpers import waitForBackend, waitForWorker


@pytest.fixture
def comm(qtbot):
  """Fresh example data in project group research, opened by the GUI"""
  exampleData(True, None, 'research', '')
  communicate = Communicate('research')
  waitForBackend(qtbot, communicate)
  yield communicate
  communicate.shutdownBackendThread()


def branches():
  """All locations as in the database, independent of the GUI; every path exists and hidden states are correct

  Returns:
    dict: path or name -> (id, list of parents, child-number, show)
  """
  backend = Backend('research')
  try:
    rows = backend.db.cursor.execute('SELECT path, name, id, stack, child, show FROM branches JOIN main USING(id)').fetchall()
    basePath = backend.basePath
    report = backend.db.checkDB('text', minimal=True)
  finally:
    backend.exit()
  assert '**ERROR' not in report and 'Hidden state' not in report, report
  paths = [row[0] for row in rows if row[0]!='*' and '://' not in row[0]]
  assert len(paths) == len(set(paths))
  assert not [path for path in paths if not (basePath/path).exists()]
  return {name if path=='*' else path: (docID, stack.split('/')[:-1], child, show)
          for path, name, docID, stack, child, show in rows}


def task(qtbot, comm, *args):
  """Run a task and wait until the worker finished it"""
  waitForWorker(qtbot, comm.backendThread.worker.beSendDoc, lambda: (comm.uiRequestTask.emit(*args),
                comm.uiRequestDoc.emit(comm.projectID)), lambda doc: doc.get('id') == comm.projectID)


def test_dragDrop(qtbot, comm):
  """Drop files and folders in the project tree"""
  before = branches()
  root = 'PastasExampleProject'
  projID = comm.projectID = before[root][0]
  base   = comm.basePath
  taskID, dataID = before[f'{root}/000_ThisIsAnExampleTask'][0], before[f'{root}/002_DataFiles'][0]
  for number in range(2):                                                     # two folders with the same name
    task(qtbot, comm, Task.ADD_DOC, {'hierStack':[projID, taskID], 'docType':'x1', 'doc':{'name':'Data'}})
    (base/f'{root}/000_ThisIsAnExampleTask/00{number}_Data/note.txt').write_text(f'note {number}')
  (base/f'{root}/000_ThisIsAnExampleTask/simple.csv').write_text('1,2\n3,4\n5,6\n')
  task(qtbot, comm, Task.SCAN, {'docID':projID, 'folderID':projID})
  original = (base/f'{root}/002_DataFiles/simple.csv').read_text()
  fileID = branches()[f'{root}/000_ThisIsAnExampleTask/simple.csv'][0]
  window = Project(comm)
  qtbot.addWidget(window)

  def drop(docID, parentID, row, showAll=True):
    """Same as Qt after a drop on the tree: insert at row, before the item is taken from its old place"""
    window.showAll = showAll
    window.model = None
    window.change(projID, '')
    qtbot.waitUntil(lambda: window.model is not None and window.model.rowCount()>0)
    def find(iID, item):
      for i in range(item.rowCount()):
        child = item.child(i)
        if child.data() and child.data()['hierStack'].split('/')[-1] == iID:
          return child
        if found := find(iID, child):
          return found
      return None
    top    = window.model.invisibleRootItem()
    mime   = window.model.mimeData([find(docID, top).index()])
    target = QModelIndex() if parentID == projID else find(parentID, top).index()
    window.isDropping = True
    window.model.dropMimeData(mime, Qt.DropAction.MoveAction, window.model.rowCount(target) if row is None else row, 0, target)
    assert not window.isDropping                                               # model reported the moved item
    task(qtbot, comm, Task.CHECK_DB, {'style':'text'})

  # 2: a file with this name is already in the folder
  drop(fileID, dataID, None)
  after = branches()
  assert after[f'{root}/002_DataFiles/simple_1.csv'][:2] == (fileID, [projID, dataID])
  assert (base/f'{root}/002_DataFiles/simple_1.csv').read_text() == '1,2\n3,4\n5,6\n'
  assert (base/f'{root}/002_DataFiles/simple.csv').read_text() == original

  # 7: second folder above the first with the same name
  first, second = [after[f'{root}/000_ThisIsAnExampleTask/00{i}_Data'][0] for i in range(2)]
  drop(second, taskID, 0)
  after = branches()
  places = {value[0]:(path, value[2]) for path, value in after.items() if value[0] in (first, second)}
  assert (places[second][1], places[first][1]) == (0, 1)
  assert (base/places[first][0]/'note.txt').read_text()  == 'note 0'
  assert (base/places[second][0]/'note.txt').read_text() == 'note 1'

  # 46, 21: hidden child stays hidden and can be shown again; children of a folder in a hidden folder
  subID   = before[f'{root}/001_ThisIsAnotherExampleTask/000_ThisIsAnExampleSubtask'][0]
  otherID = before[f'{root}/001_ThisIsAnotherExampleTask'][0]
  show = lambda docID: next(value[3] for value in branches().values() if value[0] == docID)
  task(qtbot, comm, Task.HIDE_SHOW, {'docID':subID})
  drop(otherID, projID, 0)
  assert show(subID) == 'TTF'
  task(qtbot, comm, Task.HIDE_SHOW, {'docID':subID})
  assert show(subID) == 'TTT'
  task(qtbot, comm, Task.HIDE_SHOW, {'docID':taskID})
  drop(otherID, taskID, 0)
  assert (show(otherID), show(subID)) == ('TFT', 'TFTT')
  drop(otherID, projID, 0)
  assert (show(otherID), show(subID)) == ('TT', 'TTT')

  # 47: hidden siblings are not in the tree: item gets behind the visible neighbour
  drop(otherID, projID, 2, showAll=False)
  order = {value[0]:value[2] for value in branches().values() if value[1] == [projID]}
  assert order[otherID] > order[dataID]
  assert sorted(order.values())[:3] == [0, 1, 2]

  # 46: databases with a wrong hidden state of children can be repaired
  after = branches()
  backend = Backend('research')
  backend.db.cursor.execute("UPDATE branches SET show='TFT' WHERE id=?", (subID,))
  assert 'Hidden state' in backend.db.checkDB('text', minimal=True)
  backend.db.checkDB('text', minimal=True, repair=lambda text: 'Hidden state' in text)
  backend.exit()
  assert branches() == after


def test_addFolder(qtbot, comm):
  """New folders get a new number, also if a sibling was removed or is hidden"""
  root   = 'PastasExampleProject/000_ThisIsAnExampleTask'
  before = branches()
  projID = comm.projectID = before['PastasExampleProject'][0]
  taskID = before[root][0]
  def add():
    task(qtbot, comm, Task.ADD_DOC, {'hierStack':[projID, taskID], 'docType':'x1', 'doc':{'name':'Data'}})
    return {path.removeprefix(f'{root}/'):value[2] for path, value in branches().items() if value[1] == [projID, taskID]}
  add()
  assert add() == {'000_Data':0, '001_Data':1}
  note = comm.basePath/root/'001_Data'/'note.txt'
  note.write_text('my note')
  task(qtbot, comm, Task.DELETE_DOC, {'docID':branches()[f'{root}/000_Data'][0], 'stack':''})
  assert add() == {'001_Data':1, '002_Data':2}
  task(qtbot, comm, Task.HIDE_SHOW, {'docID':branches()[f'{root}/002_Data'][0]})
  assert add() == {'001_Data':1, '002_Data':2, '003_Data':3}
  assert note.read_text() == 'my note'

  # folder with content is moved in the file manager: scan gives the next number in the new parent
  source = 'PastasExampleProject/001_ThisIsAnotherExampleTask/000_ThisIsAnExampleSubtask'
  subID  = before[source][0]
  (comm.basePath/source/'data.txt').write_text('my data')
  (comm.basePath/source).rename(comm.basePath/root/'000_ThisIsAnExampleSubtask')
  task(qtbot, comm, Task.SCAN, {'docID':projID, 'folderID':projID})
  after = branches()
  assert after[f'{root}/004_ThisIsAnExampleSubtask'][:3] == (subID, [projID, taskID], 4)
  assert after[f'{root}/004_ThisIsAnExampleSubtask/data.txt'][1] == [projID, taskID, subID]
  assert (comm.basePath/root/'004_ThisIsAnExampleSubtask'/'data.txt').read_text() == 'my data'
  assert note.read_text() == 'my note'


def test_changeProject(qtbot, comm):
  """Select another project in the form: folder and files are moved incl. all children"""
  before = branches()
  root = 'PastasExampleProject'
  comm.projectID = before[root][0]
  base = comm.basePath
  task(qtbot, comm, Task.ADD_DOC, {'hierStack':[], 'docType':'x0', 'doc':{'name':'Second'}})
  second   = branches()['Second'][0]
  folderID = before[f'{root}/001_ThisIsAnotherExampleTask'][0]
  subID    = before[f'{root}/001_ThisIsAnotherExampleTask/000_ThisIsAnExampleSubtask'][0]
  fileIDs  = [before[f'{root}/002_DataFiles/{name}'][0] for name in ('simple.csv', 'story.odt')]
  content  = [(base/f'{root}/002_DataFiles/{name}').read_bytes() for name in ('simple.csv', 'story.odt')]
  sampleID = before['Example sample'][0]
  (base/'Second'/'simple.csv').write_text('already here')
  task(qtbot, comm, Task.HIDE_SHOW, {'docID':subID})

  def save(doc, project, comment):
    form = Form(comm, doc)
    qtbot.addWidget(form)
    qtbot.waitUntil(lambda: 'type' in form.doc and not form.allDocIDs and form.projectComboBox.findData(second)>=0)
    if '_ids' in doc:
      assert form.projectComboBox.currentText() == '- no change -'
    if project is not None:
      form.projectComboBox.setCurrentIndex(form.projectComboBox.findData(project))
    form.textEdit_comment.setPlainText(comment)
    form.saveBtn.click()
    task(qtbot, comm, Task.CHECK_DB, {'style':'text'})

  # folder with its children
  save({'id':folderID}, second, 'moved folder')
  after = branches()
  assert after['Second/000_ThisIsAnotherExampleTask'][:3] == (folderID, [second], 0)
  assert after['Second/000_ThisIsAnotherExampleTask/000_ThisIsAnExampleSubtask'][1:] == ([second, folderID], 0, 'TTF')
  assert (base/'Second/000_ThisIsAnotherExampleTask/simple.png').is_file()
  assert not list((base/root).glob('*_ThisIsAnotherExampleTask'))
  # save without change of the project: stays where it is
  save({'id':folderID}, None, 'same place')
  assert branches() == after

  # Edit group: files; hidden items stay hidden
  task(qtbot, comm, Task.HIDE_SHOW, {'docID':fileIDs[1]})
  save({'type':['measurement'], '_ids':list(fileIDs)}, None, 'no change')
  assert f'{root}/001_DataFiles/story.odt' in branches()
  save({'type':['measurement'], '_ids':list(fileIDs)}, second, 'moved files')
  after = branches()
  assert after['Second/simple_1.csv'][:2] == (fileIDs[0], [second])
  assert after['Second/story.odt'][:2]    == (fileIDs[1], [second]) and after['Second/story.odt'][3] == 'TF'
  assert [(base/f'Second/{name}').read_bytes() for name in ('simple_1.csv', 'story.odt')] == content
  assert (base/'Second'/'simple.csv').read_text() == 'already here'

  # item without file: not assigned and back
  save({'id':sampleID}, 'NONE', 'not assigned')
  assert branches()['Example sample'][1] == []
  save({'id':sampleID}, second, 'assigned')
  assert branches()['Example sample'][1] == [second]
  backend = Backend('research')
  comments = [backend.db.getDoc(i)['comment'] for i in (folderID, *fileIDs, sampleID)]
  backend.exit()
  assert comments == ['same place', 'moved files', 'moved files', 'assigned']
