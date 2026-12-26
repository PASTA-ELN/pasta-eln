"""Widget in the middle of the WorkplanCreator-Dialog. Displays selected procedure and choices for Sample/Procedure"""
import pandas as pd
import qtawesome as qta
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QComboBox, QFormLayout, QFrame, QGridLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton,
                               QScrollArea, QSizePolicy, QTextEdit, QWidget)
from pasta_eln.ui.gui_communicate import Communicate
from pasta_eln.ui.gui_style import HSeparator, Label
from pasta_eln.ui.workplan_creator.workplan_list_item import WorkplanListItem


class CenterMainWidget(QWidget):
  """
  Widget in the middle of the WorkplanCreator-Dialog. Displays selected procedure and choices for Sample/Procedure
  """

  def __init__(self, comm: Communicate) -> None:
    """Initialize the central workplan editor with shared communication state

    Args:
      comm (Communicate): Shared communication object
    """
    super().__init__()
    self.comm = comm
    if self.comm.storage is None:
      raise RuntimeError('Workplan storage must be initialized before the center widget')
    self.storage = self.comm.storage
    self.activeProcedureID: str | None = None
    self.activeListItem: WorkplanListItem | None = None
    self.sample: str | None = None
    self.parameters: dict[str, str] = {}

    # GUI Elements init; setup in changeActiveProcedure()
    self.headerLabel = Label('', 'h1')
    self.tagLayout = QHBoxLayout()
    self.shortDesc = QLabel('')
    self.description = QTextEdit(markdown='', readOnly=True)
    self.formScrollArea = QScrollArea()
    self.formFrame = QFrame()
    self.parameterForm = QFormLayout()
    self.addToWorkplanButton = QPushButton('Add to workplan')
    self.sampleBox = QComboBox()

    # Signal
    self.comm.activeProcedureChanged.connect(self.changeActiveProcedure)
    self.comm.activeProcedureChangedOnlyProcID.connect(self.changeActiveProcedure)

    # Style
    # Keep the whole widget from becoming fully squishable
    self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)

    # layout
    self.mainLayout = QGridLayout()
    self.mainLayout.setAlignment(Qt.AlignmentFlag.AlignHCenter)
    color = self.comm.palette.getThemeColor('foreground', 'disabled')
    self.mainLayout.addWidget(Label('Select a procedure on the left side to begin.', 'h1', style=f"color: {color};"), 0, 0)
    self.setLayout(self.mainLayout)

  def changeActiveProcedure(self, toProcedure: str, sample: str | None = None, parameters: dict[str, str] | None = None,# pylint: disable=missing-param-doc
                            workplanListItem: WorkplanListItem | None = None) -> None:
    """
    Change the current displayed Procedure of the Widget

    Args:
      toProcedure (str): docID of the procedure the Widget should display now
      sample (str): Optional. Name of the sample that is currently selected
      parameters (dict[str, str): Optional. Dict of parameter-value pairs, that are already filled out
      workplanListItem (WorkplanListItem): Optional. Item of the list (RightMainWidget) that the changes are
      connected to
    """
    # Create empty Layout if layout is not created yet (FIRST SETUP)
    if not self.activeProcedureID:
      emptyLayoutItem = self.mainLayout.takeAt(0)
      emptyWidget = emptyLayoutItem.widget() if emptyLayoutItem is not None else None
      if emptyWidget is not None:
        emptyWidget.deleteLater()
      self.mainLayout.setColumnStretch(0, 1)
      self.mainLayout.setColumnStretch(1, 1)
      # Procedure Name / Header Label
      self.mainLayout.addWidget(self.headerLabel, 0, 0, 1, -1)
      # Tags
      self.mainLayout.addLayout(self.tagLayout, 1, 0, 1, -1)
      # Short Description
      self.shortDesc.setWordWrap(True)
      self.shortDesc.setMaximumHeight(100)
      self.shortDesc.setStyleSheet(
        f"color: {self.comm.palette.getThemeColor('foreground', 'disabled')}; font-size: 10pt;")
      self.mainLayout.addWidget(self.shortDesc, 2, 0)
      # Short Separator (Between short and long description)
      self.mainLayout.addWidget(HSeparator(), 3, 0)
      # Long Description
      self.description.setStyleSheet(f"""
      background-color: {self.comm.palette.getThemeColor("background", "base")};
      border: none;
      padding: 0px;
      """)
      self.description.setFocusPolicy(Qt.FocusPolicy.NoFocus)
      self.description.document().setDocumentMargin(0)
      self.mainLayout.addWidget(self.description, 4, 0)
      # Sample and Parameter field
      self.comm.backendThread.worker.beSendTable.connect(self._addSampleBoxItems)
      self.comm.uiRequestTable.emit('sample', self.comm.projectID, False)
      self.formScrollArea.setWidgetResizable(True)
      self.formScrollArea.setContentsMargins(0, 0, 0, 0)
      self.formScrollArea.setStyleSheet('QScrollArea{border: none;}')
      self.formScrollArea.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
      self.formFrame.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
      self.formFrame.setFrameShape(QFrame.Shape.Panel)
      self.formFrame.setLayout(self.parameterForm)
      self.formScrollArea.setWidget(self.formFrame)
      self.parameterForm.addRow(Label('Select sample:', 'h2'))
      self.parameterForm.addRow(self.sampleBox)
      self.parameterForm.addRow(Label('Select parameters:', 'h2'))
      self.mainLayout.addWidget(self.formScrollArea, 2, 1, 3, 1)
      self.comm.storageUpdated.connect(self._onProcedureTextUpdated)
      # Add-Button
      self.addToWorkplanButton.setIcon(qta.icon('ei.plus', scale_factor=1))
      self.addToWorkplanButton.setDefault(True)
      self.mainLayout.addWidget(self.addToWorkplanButton, 6, 1)
      self.addToWorkplanButton.clicked.connect(lambda: self.comm.addProcedure.emit(
        self.activeProcedureID, self.sampleBox.currentText(), self.getFilledParameters()))
    # END OF FIRST SETUP

    if self.activeListItem:
      # Disconnect Sample Changes from previous WorkplanItem
      try:
        self.sampleBox.currentTextChanged.disconnect(self.activeListItem.updateSample)
      except (RuntimeError, SystemError):           # self.activeListItem could already be deleted by the user
        pass
      if not workplanListItem:
        # If the new active Procedure is not a Procedure from the Workplan on the right
        try:
          self.activeListItem.lowlight()
        except (RuntimeError, SystemError):         # self.activeListItem could already be deleted by the user
          pass

    # Fill Layout with active Procedure
    self.activeProcedureID = toProcedure
    self.activeListItem = workplanListItem
    self.sample = sample
    self.parameters = {} if parameters is None else parameters
    # Long Description, content gets cut-off --> need to wait for Thread and reading of file
    self.addToWorkplanButton.setEnabled(False)                       # form still shows the previous procedure
    self.storage.requestProcedureText(self.activeProcedureID)
    # Procedure Name
    self.headerLabel.setText(self.storage.getProcedureTitle(self.activeProcedureID))
    # Tags
    # remove old tags
    while self.tagLayout.count():
      item = self.tagLayout.takeAt(0)
      if item is None:
        continue
      if w := item.widget():
        w.setParent(None)
        # add new tags
    for tag in self.storage.getProcedureTags(self.activeProcedureID):
      if len(tag) > 20:
        tag = tag[:20] + '...'
      tagButton = QPushButton(tag)                                           # pylint: disable=qt-local-widget
      tagButton.setFocusPolicy(Qt.FocusPolicy.NoFocus)
      self.tagLayout.addWidget(tagButton)
    self.tagLayout.addStretch(1)
    # Short Description
    self.shortDesc.setText(self.storage.getProcedureShortDescription(self.activeProcedureID))

  def getFilledParameters(self) -> dict[str, str]:
    """
    Iterates through all Rows of the QFormLayout and extracts the parameter-value pairs of filled-in QLineEdits

    Returns: dictionary of only the filled-in parameter-value pairs from the QFormLayout

    Returns:
      dict[str, str]: Filled procedure parameter values
    """
    filledParameters = {}
    for i in range(3, self.parameterForm.rowCount()):                   # 3 because the sample part is skipped
      labelItem = self.parameterForm.itemAt(i, QFormLayout.ItemRole.LabelRole)
      fieldItem = self.parameterForm.itemAt(i, QFormLayout.ItemRole.FieldRole)
      labelWidget = labelItem.widget() if labelItem is not None else None
      fieldWidget = fieldItem.widget() if fieldItem is not None else None
      if isinstance(labelWidget, QLabel) and isinstance(fieldWidget, QLineEdit):
        labelItemText = labelWidget.text()
        fieldItemText = fieldWidget.text()
        filledParameters[labelItemText] = fieldItemText
    return filledParameters


  def _onProcedureTextUpdated(self, docID: str) -> None:
    """
    Callback for when the Storage-Object has read the files for the content; This function works as an extension to
    changeActiveProcedure() and contains the changes to description and parameters
    Both the description and the parameters are dependent on this Storage update caused by storage.requestProcedureText
    Args:
      docID (str): identifier, if the signal is meant for this function. Has to match self.currentActiveProcedureID
    """
    if docID != self.activeProcedureID:
      return
    self.description.setMarkdown(self.storage.getProcedureText(self.activeProcedureID))
    # Sample and Parameter Form
    for _ in range(self.parameterForm.rowCount() - 3):
      # Remove old parameter rows after the sample row
      self.parameterForm.removeRow(3)
    if self.activeListItem:
      # Connect Sample Changes to WorkplanItem (For Saving edits on selected Procedure in Workplan)
      self.sampleBox.currentTextChanged.connect(self.activeListItem.updateSample)
    if self.sample:
      self.sampleBox.setCurrentText(self.sample)
    defaultParameters = self.storage.getProcedureDefaultParameters(self.activeProcedureID)
    if not defaultParameters:
      self.parameterForm.addWidget(Label('This procedure has no parameters', 'h3'))
    for parameter in defaultParameters:
      lineEdit = QLineEdit(placeholderText=defaultParameters[parameter])     # pylint: disable=qt-local-widget
      lineEdit.setToolTip('Default: ' + (defaultParameters[parameter] or 'none'))
      if self.activeListItem:
        # Connect Parameter Changes to WorkplanItem (For Saving edits on selected Procedure in Workplan)
        lineEdit.textChanged.connect(lambda text, param=parameter: self.activeListItem.updateParameter(text, param))
      label = Label(parameter, 'h3', style='margin-left: 1em;', tooltip=parameter)
      label.setMaximumWidth(200)
      self.parameterForm.addRow(label, lineEdit)
      if parameter in self.parameters:
        lineEdit.setText(self.parameters[parameter])
    self.addToWorkplanButton.setEnabled(True)


  def _addSampleBoxItems(self, table: pd.DataFrame, docType: str) -> None:
    """
    Callback after request for the sample table, to fill the ComboBox with Samples from the Storage
    This Function as a lambda causes weird C++ Storage access problems
    Args:
      table (pd.DataFrame): The sample table from the backend
      docType (str): identifier, to check if the signal is meant for this function
    """
    if docType == 'sample':
      self.sampleBox.addItems(table['name'])
