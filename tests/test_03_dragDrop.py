#!/usr/bin/python3
"""TEST the project view: drag drop randomly items around """
import logging, random, tempfile
from pathlib import Path
from anytree import PreOrderIter
from PySide6.QtCore import QModelIndex, QObject, Signal       # pylint: disable=no-name-in-module
from pasta_eln.ui.project.project import Project
from pasta_eln.ui.gui_communicate import Communicate
from pasta_eln.backend_worker.worker import Task
from .helpers import waitForBackend, waitForWorker


def test_simple(qtbot, caplog, request):
  """
  main function
  """
  logging.info('Start 03 test')

  # start app and load project
  comm = Communicate('research')
  request.addfinalizer(comm.shutdownBackendThread)
  window = Project(comm)
  qtbot.addWidget(window)
  waitForBackend(qtbot, comm)
  table, _ = waitForWorker(qtbot, comm.backendThread.worker.beSendTable,          # backend only in worker thread
                           lambda: comm.uiRequestTable.emit('x0', '', False), lambda _, docType: docType=='x0')
  projID = table['id'].iloc[-1]
  window.change(projID,'')

  choices = random.choices(range(100), k=16)
  # choices =
  choiceString = f'test_03 choices = [{",".join([str(i) for i in choices])}]'
  if (Path(tempfile.gettempdir())/'choices_test_02.txt').exists():      # test_03 continues on test_02's state
    choiceString += '; ' + (Path(tempfile.gettempdir())/'choices_test_02.txt').read_text()
  print(choiceString)
  verify(qtbot, comm, projID, -1, choiceString)
  # start iteration
  for epoch in range(4):
    print(f'{"*"*40}\nStart drag-drop {epoch}\n{"*"*40}')
    def recursiveRowIteration(index:QModelIndex) -> list[QModelIndex]:
      item  = window.tree.model().itemFromIndex(index)
      allParentIdx = [index] if item is not None and item.data() is not None and item.data()['docType']==['x1'] else []
      for subRow in range(window.tree.model().rowCount(index)):
        subIndex = window.tree.model().index(subRow,0, index)
        allParentIdx += recursiveRowIteration(subIndex)
      return allParentIdx
    qtbot.wait(1000)
    allParentIdx = recursiveRowIteration( window.tree.model().index(-1,0))
    validChoices     = [i for i in allParentIdx if window.tree.model().rowCount(i)>0 ]
    sourceParentIdx  = validChoices[choices.pop(0)%len(validChoices)]
    sourceParentItem = window.tree.model().itemFromIndex(sourceParentIdx)
    validChoices     = range(window.tree.model().rowCount(sourceParentIdx))
    sourceChildRow   = validChoices[choices.pop(0)%len(validChoices)]
    sourceItem       = sourceParentItem.takeChild(sourceChildRow)
    if sourceItem.data() is None:
      continue
    validChoices     = [window.tree.model().itemFromIndex(i) for i in allParentIdx
                        if window.tree.model().itemFromIndex(i).data() is not None and
                          window.tree.model().itemFromIndex(i).data()['hierStack'].split('/')[-1] != sourceItem.data()['hierStack'].split('/')[-1] ]
    docID = sourceItem.data()['hierStack'].split('/')[-1]
    validChoices = [item for item in validChoices if
                   not any([item.child(row).data()['hierStack'].split('/')[-1] == docID for row in range(item.rowCount()) if item.child(row) is not None and item.child(row).data() is not None])]
    targetParent     = validChoices[choices.pop(0)%len(validChoices)]
    validChoices     = range(targetParent.rowCount()+1)
    targetChildRow   = validChoices[choices.pop(0)%len(validChoices)]
    print('  ',sourceItem.data(),'->\n  ', targetParent.data(),'   child', targetChildRow)
    window.isDropping = True
    targetParent.setChild(targetChildRow, sourceItem)
    window.isDropping = False
    verify(qtbot, comm, projID, epoch, choiceString)

  # close everything
  print(f'{"*"*40}\nEND TEST 03\n{"*"*40}')

  errors = [record for record in caplog.records if record.levelno >= logging.ERROR]
  assert not errors, f"Logging errors found: {[record.getMessage() for record in errors]}; {choiceString}"
  return


def verify(qtbot, comm, projID, epoch, choiceString=''): # Output hierarchy and verify DB
  hierarchy, _ = waitForWorker(qtbot, comm.backendThread.worker.beSendHierarchy,
                               lambda: comm.uiRequestHierarchy.emit(projID, True))
  print(f'{"*"*40}\nHierarchy after drag-drop {epoch}\n{"*"*40}')
  print(''.join('  '*node.depth + node.name + ' | ' + '/'.join(node.docType) + (f' | {node.id}') +'\n'
                for node in PreOrderIter(hierarchy)))

  output = waitForWorker(qtbot, comm.backendThread.worker.beSendTaskReport,
                         lambda: comm.uiRequestTask.emit(Task.CHECK_DB, {'style':'text'}),
                         lambda task, *_: task is Task.CHECK_DB)[1]
  print(f'{"*"*40}\nCheckDB after drag-drop {epoch}\n{"*"*40}')
  print(output)
  output = '\n'.join(output.split('\n')[8:])
  assert '**ERROR' not in output, f'Error in checkDB; {choiceString}'
  return
