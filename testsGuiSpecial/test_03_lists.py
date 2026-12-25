#!/usr/bin/python3
"""Actions of a list must hit the items the user sees and selected, also if it is sorted (#690: 3, 4, 5, 50, 65, 104, 114)"""
import pandas as pd
import pytest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFileDialog, QMessageBox
from pasta_eln.backend_worker.backend import Backend
from pasta_eln.backend_worker.worker import Task
from pasta_eln.installation_tools import exampleData
from pasta_eln.ui.gui_communicate import Communicate
from pasta_eln.ui.table import table as tableModule
from pasta_eln.ui.table.table import Command, TableView
from tests.helpers import waitForBackend, waitForWorker


@pytest.fixture
def comm(qtbot, monkeypatch):
  """Fresh example data in project group research, opened by the GUI; the user confirms to remove items"""
  exampleData(True, None, 'research', '')
  communicate = Communicate('research')
  waitForBackend(qtbot, communicate)
  monkeypatch.setattr(QMessageBox, 'warning', lambda *_: QMessageBox.StandardButton.Yes)
  yield communicate
  communicate.shutdownBackendThread()


def readDB(sql, *parameters):
  """Look into the database, independent of the GUI"""
  backend = Backend('research')
  try:
    return backend.db.cursor.execute(sql, parameters).fetchall()
  finally:
    backend.exit()


def openList(qtbot, comm, docType, docID=''):
  """Open list and wait until it shows its items"""
  view = TableView(comm, docType)
  qtbot.addWidget(view)
  view.resize(1000, 600)
  view.show()
  comm.changeTable.emit(docType, '', docID)
  qtbot.waitUntil(lambda: view.model.rowCount() > 0)
  return view


def names(view, rows=None):
  """Names on screen, all or those in the rows"""
  column = view.model.df.columns.to_list().index('name')+1
  return [view.model.index(row, column).data() for row in (range(view.model.rowCount()) if rows is None else rows)]


def marked(view):
  """Names of ticked items; they have to be the same as the highlighted ones"""
  ticked = [row for row in range(view.model.rowCount())
            if view.model.index(row, 0).data(Qt.ItemDataRole.CheckStateRole) == Qt.CheckState.Checked]
  assert ticked == sorted(index.row() for index in view.table.selectionModel().selectedRows())
  return set(names(view, ticked))


def click(qtbot, view, name, modifier=Qt.KeyboardModifier.NoModifier):
  """Click on the name of an item"""
  rect = view.table.visualRect(view.model.index(names(view).index(name), 1))
  qtbot.mouseClick(view.table.viewport(), Qt.MouseButton.LeftButton, modifier, rect.center())


def sort(view, column, order=Qt.SortOrder.AscendingOrder):
  """Sort as a click on the header does"""
  view.table.sortByColumn(view.model.df.columns.to_list().index(column)+1, order)


def run(qtbot, comm, view, command):
  """Run command of the menu and wait until worker and list are up-to-date"""
  old = view.model
  waitForWorker(qtbot, comm.backendThread.worker.beSendTable, lambda: view.execute(command),
                lambda _, docType: docType == view.docType)
  qtbot.waitUntil(lambda: view.model is not old)


def test_sortedList(qtbot, comm, monkeypatch, tmp_path):
  """Remove, hide, add-on and CSV export of a sorted list"""
  samples = {'delta':'10', 'alpha':'9', 'charlie':'200', 'bravo':'30'}
  for name, value in samples.items():
    waitForWorker(qtbot, comm.backendThread.worker.beSendTable, lambda: (comm.uiRequestTask.emit(Task.ADD_DOC,
                  {'hierStack':[], 'docType':'sample', 'doc':{'name':name, '.chemistry':value}}),
                  comm.uiRequestTable.emit('sample', '', True)))
  allNames = lambda: {row[0] for row in readDB("SELECT name FROM main WHERE type='sample'")}
  everything = allNames()
  view = openList(qtbot, comm, 'sample')

  # 104: numbers by value; 3: ticks and highlight stay on their items
  click(qtbot, view, 'alpha')
  click(qtbot, view, 'delta', Qt.KeyboardModifier.ControlModifier)
  sort(view, 'chemistry')
  assert names(view) == ['alpha', 'delta', 'bravo', 'charlie', 'Example sample']
  assert marked(view) == {'alpha', 'delta'}
  sort(view, 'chemistry', Qt.SortOrder.DescendingOrder)
  assert names(view) == ['Example sample', 'charlie', 'bravo', 'delta', 'alpha']
  assert marked(view) == {'alpha', 'delta'}
  view.execute(Command.TOGGLE_SELECTION)
  assert marked(view) == {'Example sample', 'charlie', 'bravo'}

  # 50: add-on gets the values of the selected items
  received = []
  monkeypatch.setattr(tableModule, 'callAddOn', lambda _name, _comm, data, _widget: received.append(data))
  click(qtbot, view, 'charlie')
  view.execute([Command.ADD_ON, 'any'])
  ids = dict(readDB("SELECT id, name FROM main WHERE type='sample'"))
  view.table.clearSelection()
  view.execute([Command.ADD_ON, 'any'])                                                # nothing selected: all
  assert [len(data) for data in received] == [1, 5]
  assert all(ids[row['docID']] == row['name'] for data in received for _, row in data.iterrows())
  assert received[0]['chemistry'].to_list() == ['200']

  # 114: CSV has order and filter of the screen
  monkeypatch.setattr(QFileDialog, 'getSaveFileName', lambda *_: (str(tmp_path/'list.csv'), ''))
  view.execute(Command.ADD_FILTER)
  view.filterRows[0].column.setCurrentText('chemistry')
  view.filterRows[0].text.setText('> 9')
  view.execute(Command.EXPORT_CSV)
  assert pd.read_csv(tmp_path/'list.csv')['name'].to_list() == names(view) == ['charlie', 'bravo', 'delta']

  # 3: remove after the click on another row
  click(qtbot, view, 'charlie')
  sort(view, 'name')
  click(qtbot, view, 'delta')
  assert marked(view) == {'delta'}
  run(qtbot, comm, view, Command.DELETE)
  assert allNames() == everything-{'delta'}

  # 5: "View in list" of a sorted list
  comm.changeTable.emit('sample', '', next(docID for docID, name in ids.items() if name == 'bravo'))
  qtbot.waitUntil(lambda: 'bravo' in names(view) and marked(view) == {'bravo'})
  run(qtbot, comm, view, Command.DELETE)
  assert allNames() == everything-{'delta', 'bravo'}


def test_gallery(qtbot, comm):
  """4: cards of a sorted list show and remove their own item"""
  view = openList(qtbot, comm, 'measurement')
  allNames = {row[0] for row in readDB("SELECT name FROM main WHERE type LIKE 'measurement%'")}
  for order in (Qt.SortOrder.AscendingOrder, Qt.SortOrder.DescendingOrder):
    sort(view, 'name', order)
    view.execute(Command.TOGGLE_GALLERY)
    cards = [view.gallery.item(row) for row in range(view.gallery.count())]
    ids = dict(readDB('SELECT id, name FROM main'))
    assert [ids[card.data(Qt.ItemDataRole.UserRole)] for card in cards] == [card.text() for card in cards] == names(view)
    if order == Qt.SortOrder.AscendingOrder:
      view.execute(Command.TOGGLE_GALLERY)
  removed = view.gallery.item(0).text()
  view.gallery.item(0).setSelected(True)
  run(qtbot, comm, view, Command.DELETE)
  assert {row[0] for row in readDB("SELECT name FROM main WHERE type LIKE 'measurement%'")} == allNames-{removed}


def test_tags(qtbot, comm):
  """65: item with two tags is in two rows of the tags list, but handled once"""
  docID = readDB("SELECT id FROM main WHERE name='Example sample'")[0][0]
  comm.uiSendSQL.emit([{'type':'many', 'cmd':'INSERT INTO tags VALUES (?,?)', 'list':[(docID,'one'), (docID,'two')]}])
  view = openList(qtbot, comm, '_tags_')
  qtbot.waitUntil(lambda: names(view).count('Example sample') == 2)
  assert not view.newEntryButton.isVisible()                                                              # 64
  for row, name in enumerate(names(view)):
    if name == 'Example sample':
      view.model.setData(view.model.index(row, 0), Qt.CheckState.Checked.value, Qt.ItemDataRole.CheckStateRole)
  assert marked(view) == {'Example sample'}
  run(qtbot, comm, view, Command.TOGGLE_HIDDEN)
  assert all('F' in row[0] for row in readDB('SELECT show FROM branches WHERE id=?', docID))
