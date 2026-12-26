#!/usr/bin/python3
"""The editors of item types and definitions only save on Save, and nothing else than what is on screen
(#690: 22-25, 35-40, 68-72)"""
import pytest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QMessageBox
from pasta_eln.backend_worker.backend import Backend
from pasta_eln.installation_tools import exampleData
from pasta_eln.ui.data_hierarchy import doc_type_edit, doc_types_eln
from pasta_eln.ui.data_hierarchy import editor as editorModule
from pasta_eln.ui.data_hierarchy.editor import Command, SchemeEditor
from pasta_eln.ui.definitions import terminology_lookup_dialog
from pasta_eln.ui.definitions.editor import Command as DefinitionsCommand
from pasta_eln.ui.definitions.editor import Editor
from pasta_eln.ui.gui_communicate import Communicate
from tests.helpers import waitForBackend, waitForWorker


@pytest.fixture
def comm(qtbot):
  """Example data, opened by the GUI"""
  exampleData(True, None, 'research', '')
  communicate = Communicate('research')
  waitForBackend(qtbot, communicate)
  yield communicate
  communicate.shutdownBackendThread()


@pytest.fixture
def messages(monkeypatch):
  """Texts of all messages; questions are answered by yes"""
  texts = []
  for module in (editorModule, doc_type_edit, doc_types_eln):
    monkeypatch.setattr(module, 'showMessage', lambda _parent, _title, text, *_: texts.append(text))
  monkeypatch.setattr(QMessageBox, 'question', lambda *_, **__: QMessageBox.StandardButton.Yes)
  monkeypatch.setattr(QMessageBox, 'warning', lambda _parent, _title, text, *_: texts.append(text))
  return texts


def stored():
  """Item types, their properties and the definitions in the database, independent of the GUI"""
  backend = Backend('research')
  try:
    execute = backend.db.cursor.execute
    schema = {}
    for docType, *row in execute('SELECT docType, class, name, unit, mandatory, list FROM docTypeSchema '
                                 'ORDER BY docType, class, CAST(idx AS INT)').fetchall():
      schema.setdefault(docType, []).append(tuple(i or '' for i in row))
    return {'types':{row[0]:row[1:] for row in execute('SELECT docType, title, icon, shortcut FROM docTypes')},
            'schema':schema, 'definitions':{row[0]:row[1:] for row in execute('SELECT * FROM definitions')}}
  finally:
    backend.exit()


def openEditor(qtbot, comm, docType):
  """Open the item type editor and select an item type"""
  dialog = SchemeEditor(comm)
  qtbot.addWidget(dialog)
  dialog.show()
  qtbot.waitUntil(lambda: dialog.tabW.count()>1)
  select(dialog, docType)
  return dialog


def select(dialog, docType):
  """Select an item type"""
  dialog.selectDocType.setCurrentIndex(dialog.selectDocType.findData(docType))


def tabs(dialog):
  """Names of the groups"""
  return [dialog.tabW.tabText(i) for i in range(dialog.tabW.count())]


def cell(dialog, name, column, group='default'):
  """Table and index of the cell of a property"""
  table = dialog.tabW.widget(tabs(dialog).index(group))
  dialog.tabW.setCurrentWidget(table)
  row = next(i for i in range(table.rowCount()) if table.item(i,0) and table.item(i,0).text()==name)
  if table.item(row, column) is None:
    table.setItem(row, column, editorModule.QTableWidgetItem(''))
  return table, table.model().index(row, column)


def enter(dialog, name, column, value, group='default', escape=False):
  """Enter a value into the cell of a property, as the delegate of the column does"""
  table, index = cell(dialog, name, column, group)
  table.edit(index)
  widget = table.indexWidget(index) or next(i for i in table.viewport().findChildren(editorModule.QWidget)
                                            if i.isVisible() and hasattr(i, 'setCurrentText') or hasattr(i, 'setText'))
  (widget.setCurrentText if hasattr(widget, 'setCurrentText') else widget.setText)(value)
  delegate = table.itemDelegateForIndex(index)
  if not escape:
    delegate.commitData.emit(widget)
  delegate.closeEditor.emit(widget)


def click(qtbot, dialog, name, column, group='default'):
  """Click on the button in the cell of a property"""
  table, index = cell(dialog, name, column, group)
  qtbot.mouseClick(table.viewport(), Qt.LeftButton, pos=table.visualRect(index).center())


def save(qtbot, comm, dialog):
  """Save and wait until the item types were loaded again"""
  waitForWorker(qtbot, comm.backendThread.worker.beSendDocTypes, lambda: dialog.execute(Command.SAVE))
  qtbot.waitUntil(lambda: set(comm.dataHierarchyNodes) >= set(comm.docTypesTitles))
  assert not dialog.isVisible()


def fillDocType(monkeypatch, name, label, shortcut):
  """Fill the dialog of the item type properties and save it, else cancel"""
  def execute(dialog):
    if name:
      dialog.row1.setText(name)
    dialog.row2.setText(label)
    dialog.row4.setText(shortcut)
    dialog.closeDialog(True)
    return dialog.result()
  monkeypatch.setattr(editorModule.DocTypeEditor, 'exec', execute)


def test_cancel(qtbot, comm, messages, monkeypatch):
  """39, 70: nothing is saved before Save; Cancel, Escape and the window button discard everything"""
  before, titles = stored(), dict(comm.docTypesTitles)
  for leave in (lambda dialog: dialog.execute(Command.CANCEL), lambda dialog: dialog.close(),
                lambda dialog: qtbot.keyClick(dialog, Qt.Key_Escape)):
    dialog = openEditor(qtbot, comm, 'sample')
    enter(dialog, 'chemistry', 2, 'mol')
    monkeypatch.setattr(editorModule.QInputDialog, 'getText', lambda *_, **__: ('optics', True))
    dialog.createNewTab(dialog.tabW.count()-1)
    dialog.execute((Command.DEL_GROUP, dialog.tabW.widget(tabs(dialog).index('geometry'))))
    select(dialog, 'device')
    fillDocType(monkeypatch, 'alloy', 'Alloys', 'a')
    dialog.execute(Command.NEW)
    fillDocType(monkeypatch, '', 'Metals', 'a')
    dialog.execute(Command.EDIT)
    select(dialog, 'measurement')
    dialog.execute(Command.DEL)
    leave(dialog)
    assert not dialog.isVisible() and not messages
    assert stored() == before and comm.docTypesTitles == titles


def test_save(qtbot, comm, messages, monkeypatch):
  """22, 23, 36, 38, 68: everything on screen is saved, and nothing else"""
  before = stored()
  dialog = openEditor(qtbot, comm, 'x0')
  for docType in before['types']:                                                  # only looked at: no change
    select(dialog, docType)
  save(qtbot, comm, dialog)
  assert stored() == before

  dialog = openEditor(qtbot, comm, 'measurement')
  click(qtbot, dialog, 'name', 6)                                                 # move up the first property
  enter(dialog, 'sample', 5, 'a,b', escape=True)
  select(dialog, 'x0')
  enter(dialog, 'status', 4, 'Samples', escape=True)
  save(qtbot, comm, dialog)
  assert stored() == before

  dialog = openEditor(qtbot, comm, 'sample')
  enter(dialog, 'chemistry', 2, 'mol')
  monkeypatch.setattr(editorModule.QInputDialog, 'getText', lambda *_, **__: ('optics', True))
  dialog.createNewTab(dialog.tabW.count()-1)                                            # keeps the unit 'mol'
  fillDocType(monkeypatch, 'alloy', 'Alloys', 'a')
  dialog.execute(Command.NEW)
  fillDocType(monkeypatch, '', 'Metals', 'a')
  dialog.execute(Command.EDIT)
  assert dialog.selectDocType.currentText() == 'Metals'
  select(dialog, 'device')
  enter(dialog, 'vendor', 4, 'Metals')                                       # type of this session, not saved
  fillDocType(monkeypatch, '', 'Machines', 'd')
  dialog.execute(Command.EDIT)
  select(dialog, 'sample')
  dialog.execute(Command.DEL)                                                   # measurements link to samples
  fillDocType(monkeypatch, 'sample/thin', 'Thin', '')
  save(qtbot, comm, dialog)
  after = stored()
  assert 'sample' not in after['types'] and 'sample' not in after['schema'] and after['types']['alloy'][0] == 'Metals'
  assert after['types']['device'] == ('Machines',) + before['types']['device'][1:]
  assert ('', 'vendor', '', '', 'alloy') in after['schema']['device']
  assert comm.docTypesTitles['device']['title'] == 'Machines' and 'sample' not in comm.docTypesTitles
  dialog = openEditor(qtbot, comm, 'measurement')                                     # link to a missing type
  enter(dialog, 'comment', 2, 'u')
  save(qtbot, comm, dialog)
  assert ('', 'sample', '', '', 'sample') in stored()['schema']['measurement'] and not messages


def test_invalid(qtbot, comm, messages, monkeypatch):
  """35, 37, 38, 69, 72: invalid entries give a message, nothing is lost"""
  before = stored()
  dialog = openEditor(qtbot, comm, 'sample')
  enter(dialog, 'chemistry', 2, 'mol')
  table, index = cell(dialog, 'chemistry', 0)
  for column, wrong, right in ((0,'tags','chemistry'), (0,'user','chemistry'), (5,'single','')):
    table.item(index.row(), column).setText(wrong)
    dialog.execute(Command.SAVE)
    select(dialog, 'device')
    assert len(messages)==2 and dialog.isVisible() and dialog.selectDocType.currentData()=='sample'
    messages.clear()
    table.item(index.row(), column).setText(right)
  for name in ('default', 'geometry', 'a.b'):
    monkeypatch.setattr(editorModule.QInputDialog, 'getText', lambda *_, name=name, **__: (name, True))
    dialog.createNewTab(dialog.tabW.count()-1)
    assert len(messages)==1 and tabs(dialog)==['default','geometry','+']
    messages.clear()
  for name, label, shortcut in (('ab','Abs',''), ('sample','Abs',''), ('alloy','Devices',''), ('alloy','Alloys','m')):
    fillDocType(monkeypatch, name, label, shortcut)
    dialog.execute(Command.NEW)
    assert len(messages)==1 and dialog.selectDocType.currentData()=='sample'
    messages.clear()
  fillDocType(monkeypatch, 'sample/thin', 'Thin samples', '')
  dialog.execute(Command.NEW)
  monkeypatch.setattr(editorModule.QInputDialog, 'getText', lambda *_, **__: ('size', True))
  dialog.renameTab(1)                                                                        # inherited group
  assert len(messages)==1 and tabs(dialog)==['default','geometry','+']
  select(dialog, 'sample')
  dialog.renameTab(1)
  save(qtbot, comm, dialog)
  after = stored()['schema']
  assert after['sample'] == [('size' if i[0] else '', i[1], 'mol' if i[1]=='chemistry' else i[2], *i[3:])
                             for i in before['schema']['sample']]


def test_import(qtbot, comm, messages, monkeypatch, tmp_path):
  """24: export, remove and import an item type"""
  before = stored()
  file   = str(tmp_path/'types.eln')
  monkeypatch.setattr(editorModule.QFileDialog, 'getSaveFileName', lambda *_: (file, ''))
  monkeypatch.setattr(doc_types_eln.QFileDialog, 'getOpenFileName', lambda *_: (file, ''))
  monkeypatch.setattr(editorModule.DocTypeSelectDialog, 'exec', lambda dialog: dialog.accept() or True)
  monkeypatch.setattr(doc_types_eln.DocTypeImportDialog, 'exec', lambda dialog: dialog.accept() or True)
  dialog = openEditor(qtbot, comm, 'sample')
  waitForWorker(qtbot, comm.backendThread.worker.beSendTaskReport, lambda: dialog.execute(Command.EXPORT))
  dialog.execute(Command.DEL)
  assert dialog.selectDocType.findData('sample') == -1
  dialog.execute(Command.IMPORT)
  assert dialog.selectDocType.findData('sample') != -1 and len(messages) == 1
  save(qtbot, comm, dialog)
  after = stored()
  assert after['schema'] == before['schema'] and after['types'] == before['types']


def test_definitions(qtbot, comm, messages, monkeypatch):
  """25, 40, 71: definitions editor"""
  def openDefinitions():
    dialog = Editor(comm)
    qtbot.addWidget(dialog)
    dialog.show()
    qtbot.waitUntil(lambda: not dialog.df0.empty and not dialog.df1.empty)
    return dialog, {dialog.table.item(i,0).text():i for i in range(dialog.table.rowCount())}
  # Enter only searches; accept needs a tick
  async def lookup(*_):
    return []
  monkeypatch.setattr(terminology_lookup_dialog.TerminologyLookupService, 'doLookup', lookup)
  dialog, rows = openDefinitions()
  purl = dialog.table.item(rows['sample'], 2).text()
  dialog.openTerminologyLookup(None, dialog.table.model().index(rows['sample'], 4))
  lookupDialog = dialog.terminologyDialog
  qtbot.addWidget(lookupDialog)
  qtbot.keyClick(lookupDialog.terminologyLineEdit, Qt.Key_Return)
  assert lookupDialog.isVisible()
  lookupDialog.execute(terminology_lookup_dialog.Command.ACCEPT)
  assert lookupDialog.isVisible() and len(messages)==1 and purl
  lookupDialog.reject()
  # add-on gets the table on screen
  dialog.table.item(rows['.vendor'], 1).setText('Which vendor')
  monkeypatch.setattr('pasta_eln.ui.definitions.editor.callAddOn', lambda _name, _comm, data, _widget: data)
  dialog.execute(DefinitionsCommand.ADDON)
  assert dialog.table.item(rows['.vendor'], 1).text() == 'Which vendor'
  # labels
  for count, label in enumerate(('Devices', ''), start=2):
    dialog.table.item(rows['sample'], 1).setText(label)
    dialog.execute(DefinitionsCommand.SAVE)
    assert dialog.isVisible() and len(messages)==count
  dialog.table.item(rows['sample'], 1).setText('Probes')
  waitForWorker(qtbot, comm.backendThread.worker.beSendDocTypes, lambda: dialog.execute(DefinitionsCommand.SAVE))
  qtbot.waitUntil(lambda: comm.docTypesTitles['sample']['title'] == 'Probes')
  after = stored()
  assert after['types']['sample'][0] == 'Probes' and after['definitions']['.vendor'][0] == 'Which vendor'
