#!/usr/bin/python3
"""The saved workplan has the procedures and parameters that were shown (#690: 56, 57, 58, 59)"""
import json
import pytest
from PySide6.QtWidgets import QInputDialog, QLineEdit
from pasta_eln.backend_worker.worker import Task
from pasta_eln.installation_tools import exampleData
from pasta_eln.ui.gui_communicate import Communicate
from pasta_eln.ui.workplan_creator.procedure_list_item import ProcedureListItem
from pasta_eln.ui.workplan_creator.workplan_creator_dialog import WorkplanCreatorDialog
from tests.helpers import waitForBackend, waitForWorker


@pytest.fixture
def dialog(qtbot):
  """Workplan dialog with the shipped procedure and two additional ones"""
  exampleData(True, None, 'research', '')
  comm = Communicate('research')
  waitForBackend(qtbot, comm)
  table = waitForWorker(qtbot, comm.backendThread.worker.beSendTable,
                        lambda: comm.uiRequestTable.emit('x0', '', True), lambda _, docType: docType=='x0')[0]
  comm.projectID = table['id'].iloc[0]
  for name, content in (('Alpha', '# A\n- |temp|20|\n- |time|5|\n'), ('Beta', '# B\n- |temp|99|\n')):
    comm.uiRequestTask.emit(Task.ADD_DOC, {'hierStack':[comm.projectID], 'docType':'workflow/procedure',
                                           'doc':{'name':name, 'content':content, 'tags':['v2']}})
  result = WorkplanCreatorDialog(comm)
  qtbot.addWidget(result)
  comm.uiRequestTable.emit('sample', comm.projectID, True)                         # another answer in between
  result.show()
  qtbot.waitUntil(lambda: {'Alpha', 'Beta', 'procedure.md'} <= procedures(result).keys())
  yield result
  comm.shutdownBackendThread()


def procedures(dialog):
  """Title and widget of the procedures"""
  return {i.title:i for i in dialog.findChildren(ProcedureListItem)}


def fields(dialog):
  """Name and widget of the parameters"""
  form = dialog.centerMainWidget.parameterForm
  return {form.labelForField(i).text():i for i in dialog.centerMainWidget.formFrame.findChildren(QLineEdit)
          if form.labelForField(i)}


def test_save(qtbot, dialog, monkeypatch):
  """56, 57, 58: defaults are saved; fast clicks do not mix procedures"""
  center = dialog.centerMainWidget
  def add(name, **values):
    procedures(dialog)[name].clicked.emit()
    assert not center.addToWorkplanButton.isEnabled()
    qtbot.waitUntil(center.addToWorkplanButton.isEnabled)
    for key, value in values.items():
      fields(dialog)[key].setText(value)
    center.addToWorkplanButton.click()
    qtbot.waitUntil(center.addToWorkplanButton.isEnabled)
  add('Alpha', temp='25')
  assert fields(dialog)['time'].placeholderText() == '5'
  fields(dialog)['temp'].setText('26')                                      # changes the item in the workplan
  procedures(dialog)['Alpha'].clicked.emit()
  add('Beta')
  assert center.headerLabel.text()=='Beta' and center.description.toPlainText().startswith('B\n')
  add('procedure.md', width='3')
  saved = []
  dialog.comm.uiRequestTask.connect(lambda _, data: saved.append(json.loads(data['doc']['content'])))
  monkeypatch.setattr(QInputDialog, 'getText', lambda *_, **__: ('plan', True))
  dialog.rightMainWidget.saveButton.click()
  assert [(i['procedure'], i['parameters']) for i in saved[0]['procedures']] == [
    (procedures(dialog)['Alpha'].procedureID,        {'temp':'26', 'time':'5'}),
    (procedures(dialog)['Beta'].procedureID,         {'temp':'99'}),
    (procedures(dialog)['procedure.md'].procedureID, {'width':'3', 'thickness':'', 'filename':''})]


def test_search(dialog):
  """59: all words have to match, in any order"""
  for text, expected in {'#v2,#none':set(), '#none,#v2':set(), '#v2,alp':{'Alpha'}, 'alp, #v2':{'Alpha'},
                         '#v2':{'Alpha', 'Beta'}, '#v2,':{'Alpha', 'Beta'}, '':procedures(dialog).keys()}.items():
    dialog.leftMainWidget.filterItems(text)
    assert {name for name, item in procedures(dialog).items() if item.isVisible()} == expected, text
