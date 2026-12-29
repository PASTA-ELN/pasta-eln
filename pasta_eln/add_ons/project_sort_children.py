"""example add-on: sort direct children of node
"""
from anytree import find
from PySide6.QtWidgets import QMessageBox
from pasta_eln.addons import getHierarchy
from pasta_eln.backend_worker.worker import Task

# The following two variables are mandatory
description  = 'Sort child items'  # short description shown in the menu
reqParameter = {} #possibility for required parameters: like API-key, etc. {'API': 'text'}


def main(comm, hierStack, widget, parameter={}):
  """ main function: has to exist and is called by the menu
  Args:
    comm (Communicate): Shared communication object
    hierStack (str): path of document IDs 'projectID/.../folderID'; sort children of the last folder
    widget (QWidget): allows to create new gui dialogs
    parameter (dict): ability to pass parameters

  Returns:
      bool: success
  """
  res = QMessageBox.question(widget, 'Sort direction?', 'Sort direct children in ascending order? '
          'If you click no, sort in descending order.',
          buttons=QMessageBox.StandardButtons(QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No | QMessageBox.StandardButton.Cancel),
          defaultButton=QMessageBox.StandardButton.Yes)
  if res == QMessageBox.StandardButton.Cancel:
    return False
  ascendingFlag = res == QMessageBox.StandardButton.Yes
  hierStackI = hierStack.split('/')

  # place one item after the other, starting at the top; children = order after the previous steps
  hierarchy, _ = getHierarchy(comm, hierStackI[0])
  children = list(find(hierarchy, lambda node: node.id == hierStackI[-1]).children)
  for idx, node in enumerate(sorted(children, key=lambda n: n.name.lower(), reverse=not ascendingFlag)):
    if children[idx] is node:
      continue
    children.remove(node)
    children.insert(idx, node)
    comm.uiRequestTask.emit(Task.MOVE_LEAVES, {'docID':node.id, 'stackOld':hierStackI, 'stackNew':hierStackI,
                                               'childOld':node.childNum, 'childNew':idx,
                                               'fileName':node.fPath.split('/')[-1]})
  return True
