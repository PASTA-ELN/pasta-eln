#!/usr/bin/python3
"""Save in the edit form must change what the user changed, and nothing else (#690: 18, 19, 20, 28, 29, 52-55, 112, 113)
Entries that are not saved yet must not get lost (#690: 33, 34, 41-43, 60)"""
import json
import pytest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QMessageBox
from pasta_eln.backend_worker.backend import Backend
from pasta_eln.installation_tools import exampleData
from pasta_eln.ui._context_menu import CommandMenu
from pasta_eln.ui.form import form as formModule
from pasta_eln.ui.form.form import Command, Form
from pasta_eln.ui.gui_communicate import Communicate
from tests.helpers import waitForBackend, waitForWorker

SAMPLE, DEVICE, PROJECT = 'Example sample', 'Big instrument', 'PASTAs Example Project'


@pytest.fixture
def comm(qtbot):
  """Example data with own units, changed item types and tags; opened by the GUI"""
  exampleData(True, None, 'research', '')
  backend = Backend('research')
  ids = dict(backend.db.cursor.execute('SELECT name, id FROM main').fetchall())
  for sql, *parameters in [
      ("UPDATE properties SET unit='cm' WHERE id=? AND key='geometry.height'", ids[SAMPLE]),
      ("INSERT INTO properties VALUES (?,'.thick','5','um')", ids[SAMPLE]),
      ("UPDATE properties SET value='on hold' WHERE id=? AND key='.status'", ids[PROJECT]),
      ("UPDATE docTypeSchema SET list='x0' WHERE docType='device' AND name='vendor'",),      # link to project
      ("UPDATE properties SET value=? WHERE id=? AND key='.vendor'", ids[PROJECT], ids[DEVICE]),
      ("UPDATE docTypeSchema SET mandatory='T' WHERE docType='sample' AND name IN ('chemistry','tags')",),
      ("UPDATE docTypeSchema SET mandatory='T' WHERE docType='x0' AND name='status'",),
      ('INSERT INTO tags VALUES (?,?)', ids[SAMPLE], 'first'), ('INSERT INTO tags VALUES (?,?)', ids[SAMPLE], '_2')]:
    backend.db.cursor.execute(sql, parameters)
  backend.db.connection.commit()
  backend.exit()
  communicate = Communicate('research')
  waitForBackend(qtbot, communicate)
  communicate.projectID = ids[PROJECT]
  yield communicate
  communicate.shutdownBackendThread()


@pytest.fixture
def messages(monkeypatch):
  """Texts of all messages of the form"""
  texts = []
  monkeypatch.setattr(formModule, 'showMessage', lambda _parent, _title, text, *_: texts.append(text))
  return texts


def stored(name):
  """Everything the user can edit of an item, independent of the GUI"""
  backend = Backend('research')
  try:
    execute = backend.db.cursor.execute
    docID, *main = execute('SELECT id, name, type, comment, content FROM main WHERE name=?', (name,)).fetchone()
    return {'id':docID, 'main':main,
            'tags':sorted(row[0] for row in execute('SELECT tag FROM tags WHERE id=?', (docID,))),
            'qrCodes':sorted(row[0] for row in execute('SELECT qrCode FROM qrCodes WHERE id=?', (docID,))),
            'branches':execute('SELECT * FROM branches WHERE id=?', (docID,)).fetchall(),
            'properties':{row[0]:row[1:] for row in execute('SELECT key, value, unit FROM properties WHERE id=?', (docID,))}}
  finally:
    backend.exit()


def openForm(qtbot, comm, *names, new=''):
  """Open form of one item, of a group, or of a new item; wait until it is complete"""
  ids = [stored(name)['id'] for name in names]
  form = Form(comm, {'type':[new], '_projectID':comm.projectID} if new else {'id':ids[0]} if len(ids)==1 else
                    {'type':[stored(names[0])['main'][1]], '_ids':ids})
  qtbot.addWidget(form)
  qtbot.waitUntil(lambda: 'type' in form.doc and not form.allDocIDs and form.projectComboBox.findData(comm.projectID)>=0
                  and all(combo.itemText(0) for combos in form.comboBoxDocTypeList.values() for combo in combos))
  form.show()
  return form


def field(form, key):
  """Input widget of a property"""
  return getattr(form, f'key_{[k for k,_ in form.allUserElements].index(key)}')


def save(qtbot, comm, form, count=1, button=None):
  """Click save and wait until the worker saved all items"""
  saved = []
  waitForWorker(qtbot, comm.backendThread.worker.beSendDoc, button.trigger if hasattr(button, 'trigger') else (button or form.saveBtn).click,
                lambda doc: saved.append(doc['id']) or len(set(saved))>=count)


def test_unchanged(qtbot, comm, messages):
  """19, 20, 28, 29, 52, 113: open and save changes nothing, neither in the database nor in the file"""
  file = comm.basePath/'PastasExampleProject'/'procedure.md'
  text = '\n# Title\n\nit\'s text  \n\n'
  file.write_text(text)
  for name in (SAMPLE, DEVICE, 'procedure.md', 'simple.csv', 'Data files'):
    before = stored(name)
    save(qtbot, comm, openForm(qtbot, comm, name))
    assert stored(name) == before, name
  assert file.read_text() == text
  procedures = {name:stored(name) for name in ('procedure.md', 'Example_SOP.md')}
  form = openForm(qtbot, comm, *procedures)                                                               # 55
  assert 'content' not in [key for key,_ in form.allUserElements] and 'comment' in [key for key,_ in form.allUserElements]
  save(qtbot, comm, form, 2)
  assert {name:stored(name) for name in procedures} == procedures and file.read_text() == text

  # changed text: exactly as in the editor
  form = openForm(qtbot, comm, 'procedure.md')
  form.textEdit_content.insertPlainText('new')
  save(qtbot, comm, form)
  assert file.read_text() == 'new'+text
  assert not messages


def test_values(qtbot, comm, messages):
  """20, 28, 29, 53, 112: change values"""
  before = stored(SAMPLE)
  form = openForm(qtbot, comm, SAMPLE)
  field(form, 'geometry.height').setText('9')
  form.otherChoices.lineEdit().setText('typed')
  save(qtbot, comm, form)
  after = stored(SAMPLE)
  assert after['properties'] == before['properties'] | {'geometry.height':('9','cm')}
  assert after['tags'] == ['_2', 'first', 'typed'] and after['qrCodes'] == before['qrCodes']

  # duplicate has the same units
  form = openForm(qtbot, comm, SAMPLE)
  save(qtbot, comm, form, button=form.duplicateAction)
  field(form, 'name').setText('copy')
  save(qtbot, comm, form)
  assert stored('copy')['properties'] == after['properties'] and stored(SAMPLE) == after

  # mandatory: nothing is saved, form stays open with all entries
  form = openForm(qtbot, comm, SAMPLE)
  field(form, '.chemistry').clear()
  form.textEdit_comment.setPlainText('still here')
  for tag in ('first', 'typed'):
    form.delTag('', tag)
  form.saveBtn.click()
  assert len(messages)==1 and 'chemistry' in messages[0] and 'tags' in messages[0]
  assert form.isVisible() and form.textEdit_comment.toPlainText() == 'still here' and form.checkThreadTimer.isActive()
  assert stored(SAMPLE) == after
  form.reject()

  # drop-downs: old value is not in the list
  form = openForm(qtbot, comm, PROJECT)
  assert field(form, '.status').currentText() == '- please select (was: on hold) -'
  form.saveBtn.click()
  assert len(messages)==2 and 'status' in messages[1]
  field(form, '.status').setCurrentText('paused')
  save(qtbot, comm, form)
  assert stored(PROJECT)['properties']['.status'] == ('paused', '')
  form = openForm(qtbot, comm, new='x0')
  assert field(form, '.status').currentText() == '- please select -'
  form.reject()
  form = openForm(qtbot, comm, DEVICE)
  assert field(form, '.vendor').currentText() == PROJECT
  field(form, '.vendor').setCurrentText('- no link -')
  save(qtbot, comm, form)
  assert '.vendor' not in stored(DEVICE)['properties']


def test_group(qtbot, comm):
  """18, 19: rating and tags are independent, empty fields change nothing"""
  form = openForm(qtbot, comm, new='sample')
  field(form, 'name').setText('second')
  field(form, '.chemistry').setText('A')
  form.otherChoices.lineEdit().setText('other')
  save(qtbot, comm, form)
  names  = (SAMPLE, 'second')
  before = [stored(name) for name in names]
  save(qtbot, comm, openForm(qtbot, comm, *names), 2)
  assert [stored(name) for name in names] == before
  form = openForm(qtbot, comm, *names)
  form.gradeChoices.setCurrentIndex(4)
  save(qtbot, comm, form, 2)
  assert [stored(name)['tags'] for name in names] == [['_4', 'first'], ['_4', 'other']]
  form = openForm(qtbot, comm, *names)
  form.otherChoices.lineEdit().setText('common')
  save(qtbot, comm, form, 2)
  assert [stored(name)['tags'] for name in names] == [['_4', 'common'], ['_4', 'common']]
  assert [stored(name)['qrCodes'] for name in names] == [i['qrCodes'] for i in before]


def test_keyValues(qtbot, comm, messages):
  """54: Save & Next uses the pairs on screen; existing keys are not ignored"""
  form = openForm(qtbot, comm, new='device')
  field(form, 'name').setText('one')
  form.execute(Command.FORM_ADD_KV)
  form.keyLabels[0].setText('vendor')
  form.values[0].setText('red')
  form.saveBtn.click()
  assert len(messages)==1 and 'vendor' in messages[0] and form.isVisible()
  form.keyLabels[0].setText('color')
  save(qtbot, comm, form, button=form.saveNextBtn)
  field(form, 'name').setText('two')
  form.values[0].setText('blue')
  save(qtbot, comm, form, button=form.saveNextBtn)
  field(form, 'name').setText('three')
  form.keyLabels[0].clear()
  save(qtbot, comm, form)
  assert [stored(name)['properties'].get('.color') for name in ('one','two','three')] == [('red',''), ('blue',''), None]


def enter(form):
  """Enter one of every kind"""
  field(form, 'geometry.width').setText('33')
  form.textEdit_comment.setPlainText('unsaved')
  form.gradeChoices.setCurrentIndex(3)
  form.doc['tags'].append('entered')
  form.updateTagsBar()
  form.execute(Command.FORM_ADD_KV)
  form.keyLabels[0].setText('color')
  form.values[0].setText('red')
  form.execute(Command.SHOW_ADVANCED)
  form.docTypeComboBox.setCurrentIndex(form.docTypeComboBox.findData('device'))


def test_reload(qtbot, comm, messages, monkeypatch):
  """33, 34: image menu and renaming of a key keep all entries"""
  form = openForm(qtbot, comm, SAMPLE)
  enter(form)
  field(form, '.thick').setText('6')
  entered = form.currentEntries()
  form.execute([CommandMenu.HIDE])
  assert not form.isEnabled()                                                      # no save before the reload
  qtbot.waitUntil(form.isEnabled)
  assert form.currentEntries() == entered and form.visibilityText.text() == 'Hidden'
  for newKey, renamed in (('chemistry',False), ('a b',False), ('thickness',True)):
    monkeypatch.setattr(formModule.QInputDialog, 'getText', lambda *_, newKey=newKey: (newKey, True))
    next(label for label in form.findChildren(formModule.Label) if label.identifier=='.thick').mousePressEvent(None)
    assert form.isEnabled() is not renamed
  assert len(messages) == 2
  qtbot.waitUntil(form.isEnabled)
  entered['.thickness'] = entered.pop('.thick')
  assert form.currentEntries() == entered and form.isVisible()
  save(qtbot, comm, form)
  after = stored(SAMPLE)
  assert after['properties']['.thickness'] == ('6','um') and '.thick' not in after['properties']
  assert after['properties']['.color'] == ('red','') and after['properties']['geometry.width'][0] == '33'
  assert after['main'][1:3] == ['device','unsaved'] and after['tags'] == ['_3','entered','first']

  # new extractor: its results are kept, and the entries, too
  form = openForm(qtbot, comm, 'simple.csv')
  image = form.doc['image']
  form.textEdit_comment.setPlainText('unsaved')
  form.execute([CommandMenu.CHANGE_EXTRACTOR, 'measurement/csv/lines'])
  qtbot.waitUntil(form.isEnabled, timeout=30000)
  assert form.textEdit_comment.toPlainText() == 'unsaved' and form.doc['image'] != image
  image = form.doc['image']
  save(qtbot, comm, form)
  form = openForm(qtbot, comm, 'simple.csv')
  assert form.doc['image'].strip() == image.strip() and form.textEdit_comment.toPlainText() == 'unsaved'
  form.reject()


def test_autosave(qtbot, comm, monkeypatch):
  """42, 43: everything is stored temporarily and restored; discarded means discarded"""
  answer = QMessageBox.StandardButton
  comm.configuration['GUI']['autosave'] = 'Yes'
  asked  = []
  click  = lambda button: monkeypatch.setattr(formModule.QMessageBox, 'critical',
                                              lambda *_: asked.append(button) or button)
  monkeypatch.setattr(formModule.QMessageBox, 'information', lambda *_: answer.Yes)
  before = stored(SAMPLE)
  form   = openForm(qtbot, comm, SAMPLE)
  enter(form)
  entered = form.currentEntries()
  click(answer.Cancel)
  for leave in (form.cancelBtn.click, form.close, lambda: qtbot.keyClick(form, Qt.Key_Escape)):
    leave()
    assert form.isVisible()
  assert len(asked) == 3
  click(answer.Yes)
  qtbot.keyClick(form, Qt.Key_Escape)
  assert not form.isVisible() and stored(SAMPLE) == before
  form = openForm(qtbot, comm, SAMPLE)                                      # restored before the data arrived
  assert form.currentEntries() == entered
  form.autosave()
  click(answer.No)
  form.cancelBtn.click()
  assert json.loads(form.autosavePath.read_text()) == {} and stored(SAMPLE) == before

  # group; new items
  form = openForm(qtbot, comm, SAMPLE, SAMPLE)
  field(form, 'geometry.width').setText('44')
  click(answer.Yes)
  form.reject()
  form = openForm(qtbot, comm, new='sample')
  assert field(form, 'geometry.width').text() == ''                              # entries of group stay there
  field(form, 'name').setText('one')
  field(form, '.chemistry').setText('A')
  form.otherChoices.lineEdit().setText('other')
  save(qtbot, comm, form, button=form.saveNextBtn)
  assert form.checkThreadTimer.isActive()
  click(answer.No)
  form.reject()
  form = openForm(qtbot, comm, SAMPLE, SAMPLE)
  assert field(form, 'geometry.width').text() == '44'
  form.reject()


def test_text(qtbot, comm):
  """41, 60: moving lines and markdown buttons keep the text"""
  form   = openForm(qtbot, comm, SAMPLE)
  editor = form.textEdit_comment
  for text, select, button, result in [
      ('one two three', (4,7), 'bold', 'one **two** three'), ('one two three', (4,7), 'italic', 'one *two* three'),
      ('one\ntwo', (0,7), 'list-ul', '\n- one\n- two'), ('one\ntwo', (0,3), 'heading2', '## one\ntwo'),
      ('', (0,0), 'bold', '**TEXT**'),
      ('1\n2\n3', (0,0), Qt.Key_Up, '1\n2\n3'), ('1\n2\n3', (0,0), Qt.Key_Down, '2\n1\n3'),
      ('1\n2\n3', (2,2), Qt.Key_Down, '1\n3\n2'), ('1\n2\n3', (4,4), Qt.Key_Up, '1\n3\n2'),
      ('1\n2\n3', (5,5), Qt.Key_Down, '1\n2\n3'), ('1\n2\n3', (0,4), Qt.Key_Down, '3\n1\n2'),
      ('1\n2\n3', (2,5), Qt.Key_Up, '2\n3\n1')]:
    editor.setPlainText(text)
    cursor = editor.textCursor()
    cursor.setPosition(select[0])
    cursor.setPosition(select[1], cursor.MoveMode.KeepAnchor)
    editor.setTextCursor(cursor)
    if isinstance(button, str):
      form.execute([Command.BUTTON_BAR, button, 'comment'])
    else:
      qtbot.keyClick(editor, button, Qt.AltModifier)
    assert editor.toPlainText() == result, (text, select, button)
    editor.undo()
    assert editor.toPlainText() == text
  form.reject()
