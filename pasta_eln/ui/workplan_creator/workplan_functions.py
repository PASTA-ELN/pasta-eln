"""Write the given parameters of a workplan in a file with the format of the common workplan description"""
import json
import re
from pathlib import Path
from typing import Any, TypedDict
import pandas as pd
from PySide6.QtCore import Qt
from pasta_eln.backend_worker.worker import Task
from pasta_eln.ui.gui_communicate import Communicate


class WorkplanProcedure(TypedDict):
  """A procedure entry stored in a serialized workplan"""

  procedure: str
  sample: str
  parameters: dict[str, str]


class Workplan(TypedDict):
  """The JSON-compatible workplan format saved by the Workplan Creator"""

  name: str
  procedures: list[WorkplanProcedure]


def generateAndSaveWorkplan(comm: Communicate, workplan: Workplan, filename: str) -> None:
  """
  Write the given parameters of a workplan in a file with the format of the common workplan description
  Args:
    comm (Communicate): Shared communication object
    workplan (Workplan): workplan dictionary that contains all important workplan information
    filename (str): name of the file that is saved

  """
  jsonWorkplan = json.dumps(workplan, indent=2, ensure_ascii=False)
  comm.uiRequestTask.emit(Task.ADD_DOC, {
    'hierStack': [comm.projectID],
    'docType': 'workflow/workplan',
    'doc': {'name': filename, 'content': jsonWorkplan}})


class Storage:
  """
  Stores the Procedures and their information for easier access with fewer Callbacks and proper getters
  """

  def __init__(self, comm: Communicate, projectID: str):
    """Initialize procedure storage and request the current project procedures

    Args:
      comm (Communicate): Shared communication object
      projectID (str): Project document ID whose procedures should be stored
    """
    self.comm = comm
    self.procedureTable = pd.DataFrame()

    self.updateStorage(projectID)

  def updateStorage(self, projectID: str) -> None:
    """
    Requests the procedureTable from Backend and saves it in self.procedureTable
    Emits storageUpdated Signal for Callback
    Args:
      projectID (str): ID of the Project for which the table should be requested

    """

    def onGetTable(table: pd.DataFrame, docType: str) -> None:
      """Store a received procedure table and notify listeners when it is ready

      Args:
        table (pd.DataFrame): Data frame returned by the backend table request
        docType (str): Document type represented by ``table``
      """
      if docType == 'workflow/procedure':
        self.procedureTable = table
        self.comm.storageUpdated.emit(projectID)
      else:                                                 # answer to another request: wait for the next one
        self.comm.backendThread.worker.beSendTable.connect(onGetTable, type=Qt.ConnectionType.SingleShotConnection)

    self.comm.backendThread.worker.beSendTable.connect(onGetTable, type=Qt.ConnectionType.SingleShotConnection)
    self.comm.uiRequestTable.emit('workflow/procedure', projectID, True)

  def getProcedureIDs(self) -> list[str]:
    """
    Returns: IDs of all the Procedures of the current Project


    Returns:
      list[str]: Available procedure identifiers
    """
    return self.procedureTable['id'].to_list()

  def getProcedureTitle(self, procedureID: str) -> str:
    """
    Args:
      procedureID (str): docID for the procedure

    Returns:
      str: Procedure title
    """
    row = self.procedureTable.loc[self.procedureTable['id'] == procedureID]
    return '' if row.empty else row['name'].iloc[0]

  def getProcedureTags(self, procedureID: str) -> list[str]:
    """
    Args:
      procedureID (str): docID for the procedure

    Returns:
      list[str]: Procedure tags
    """
    tags = self.procedureTable[self.procedureTable['id'] == procedureID]['tags'].iloc[0]
    return ['#' + tag for tag in tags.split(', ')]


  def requestProcedureText(self, procedureID: str) -> None:
    """
    Reads the file where the procedure is stored and replaces content in Storage with complete content
    emits self.comm.storageUpdated(procedureID) to notify when it is ready (with procedureID as identifier)

    Args:
      procedureID (str): docID for the procedure
    """
    def onGetDoc(doc: dict[str, Any]) -> None:
      """Load full procedure text from the document's referenced file

      Args:
        doc (dict[str, Any]): Procedure document returned by the backend
      """
      if procedureID != doc['id']:                          # answer to another request: wait for the next one
        self.comm.backendThread.worker.beSendDoc.connect(onGetDoc, type=Qt.ConnectionType.SingleShotConnection)
        return
      docPath = doc['branch'][0]['path']
      path = self.comm.basePath / docPath if docPath else Path()
      if path.is_file():
        with open(path, encoding='utf-8') as file:
          text = file.read()
        self.procedureTable.loc[self.procedureTable['id'] == procedureID, 'content'] = text
      self.comm.storageUpdated.emit(procedureID)

    self.comm.backendThread.worker.beSendDoc.connect(onGetDoc, type=Qt.ConnectionType.SingleShotConnection)
    self.comm.uiRequestDoc.emit(procedureID)


  def getProcedureText(self, procedureID: str) -> str:
    """
    get Text/Content of procedure, if the content is cut off because of character-limit, call requestProcedureText()
    first
    Args:
      procedureID (str): docID for the procedure

    Returns:
      str: Procedure text
    """
    row = self.procedureTable.loc[self.procedureTable['id'] == procedureID]
    return '' if row.empty else row['content'].iloc[0]


  def getProcedureDefaultParameters(self, procedureID: str) -> dict[str, str]:
    """
    Args:
      procedureID (str): docID for the procedure

    Returns:
      dict[str, str]: Procedure default parameter values
    """
    text = self.getProcedureText(procedureID)
    return dict(re.findall(r'\|([^|\n]+)\|([^|\n]*)\|', text))                     # |name|default| or |name||


  def getProcedureShortDescription(self, procedureID: str) -> str:
    """
    Args:
      procedureID (str): docID for the procedure


    Returns:
      str: Procedure short description
    """
    row = self.procedureTable.loc[self.procedureTable['id'] == procedureID]
    return '' if row.empty else row['comment'].iloc[0]
