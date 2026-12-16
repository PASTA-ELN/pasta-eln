"""Configuration tab of the lab companion: LLM profiles, of which one is active"""
import copy
import importlib.util
import json
import time
from collections.abc import Callable
from enum import Enum
import qtawesome as qta
from PySide6.QtCore import Qt, Slot
from PySide6.QtWidgets import (QAbstractButton, QApplication, QComboBox, QDialog, QDialogButtonBox, QGridLayout,
                               QHBoxLayout, QInputDialog, QLabel, QLineEdit, QMessageBox, QSpinBox, QToolButton,
                               QVBoxLayout)
from ..configuration_file import saveConfiguration
from ..installation_tools import hardRestart
from ..ui.gui_communicate import Communicate
from ..ui.gui_style import Button, ButtonStyle, Label
from ..ui.wait_dialog import Worker
from .tools import DEFAULT_CONTEXT, SYSTEM_PROMPT

# Speed measurement: the same made-up item and question for every model, so that durations are comparable
EXAMPLE_ITEM = {
  'id': 'm-3f9a1c0e6b8d4e2f9a7c5b3d1e0f2a4c', 'type': ['measurement'], 'name': 'indent_steel_0815.hdf5',
  'tags': ['_3', 'calibration'], 'gui': [True, True], 'branch': [{'path': 'ExampleProject/NanoIndentation'}],
  'comment': 'Nanoindentation on polished ferritic steel, 16 indents in a 4x4 grid, 20 um spacing. '
             'Tip area function calibrated on fused silica the same day. Indent 7 shows pop-in at 45 nm.',
  'metaUser': {'operator': 'A. Example', 'temperature': {'value': 23.1, 'unit': 'degC'}, 'humidity': '41 %',
               'sample': 'ferritic steel, electropolished', 'tip': 'Berkovich, diamond, serial B-2231'},
  'metaVendor': {'instrument': 'G200', 'method': 'CSM standard hardness, modulus, tip cal',
                 'targetDepth': {'value': 2000, 'unit': 'nm'}, 'strainRate': {'value': 0.05, 'unit': '1/s'},
                 'harmonicDisplacement': {'value': 2, 'unit': 'nm'}, 'frequency': {'value': 45, 'unit': 'Hz'},
                 'poissonRatio': 0.3, 'indents': [{'number': i, 'hardness': round(2.31 + 0.04 * (i % 5), 2),
                                                   'modulus': 205 + 3 * (i % 4), 'unit': 'GPa'}
                                                  for i in range(1, 17)]},
}
EXAMPLE_QUESTION = 'Summarize this item in about 100 words.'


class Command(Enum):
  """Commands of the lab companion configuration"""
  NEW         = 1
  DELETE      = 2
  LOAD_MODELS = 3
  MEASURE     = 4


class ConfigurationLabCompanion(QDialog):
  """Configuration tab of the lab companion: LLM profiles, of which one is active"""
  def __init__(self, comm:Communicate, callbackFinished:Callable[[bool],None]):
    """
    Initialization

    Args:
      comm (Communicate): shared communication object
      callbackFinished (Callable[[bool], None]): callback invoked when the dialog closes
    """
    super().__init__()
    self.comm = comm
    self.callbackFinished = callbackFinished
    llm = self.comm.configuration.get('llm', {})
    self.profiles: dict[str, dict[str, str]] = copy.deepcopy(llm.get('profiles', {}))
    self.profileName = ''                                                        # profile shown in the fields
    self.durations: dict[str, float] = dict(llm.get('durations', {}))               # seconds of each model ID
    self.measuredCount = 0
    self.worker: Worker | None = None

    # Widgets
    self.profileCB = QComboBox()
    self.profileCB.addItem('Off', '')
    for name in self.profiles:
      self.profileCB.addItem(name, name)
    self.providerCB = QComboBox()
    self.providerCB.addItems(['anthropic', 'openai'])
    self.modelCB = QComboBox()                                       # not editable: only models of the server
    self.baseURLLE = QLineEdit(placeholderText='Only for OpenAI-compatible servers, e.g. http://localhost:11434/v1')
    self.keyLE = QLineEdit(placeholderText='Empty: use environment variable ANTHROPIC_API_KEY / OPENAI_API_KEY')
    self.keyLE.setEchoMode(QLineEdit.EchoMode.Password)
    self.keyToggle = QToolButton()
    self.keyToggle.setCheckable(True)
    self.keyToggle.setIcon(qta.icon('fa5s.eye-slash'))
    self.hint = QLabel()
    self.maxRoundsSB = QSpinBox(minimum=1, maximum=100, value=llm.get('maxRounds', 10))
    self.maxRoundsSB.setToolTip('Tool calls per question before the lab companion gives up')
    self.contextLE = QLineEdit(llm.get('context', DEFAULT_CONTEXT), placeholderText='Empty: no context')
    self.contextLE.setToolTip('URL of a Markdown file whose links point to documentation and skills. The lab '
                              'companion reads it at each new chat and the linked pages when they help.')

    # Layout
    mainL = QVBoxLayout(self)
    Label('Configure the lab companion', 'h1', mainL)
    gridL = QGridLayout()                              # grid: Load models spans the columns of New and Delete
    mainL.addLayout(gridL)
    gridL.setColumnStretch(1, 1)
    gridL.addWidget(QLabel('Active profile'), 0, 0)
    gridL.addWidget(self.profileCB, 0, 1)
    gridL.addWidget(Button('New', self, Command.NEW, icon='fa5s.plus', tooltip='Add a new profile',
                           style=ButtonStyle.PRIMARY), 0, 2)
    gridL.addWidget(Button('Delete', self, Command.DELETE, icon='fa5s.trash', tooltip='Delete the active profile',
                           style=ButtonStyle.PRIMARY), 0, 3)
    gridL.addWidget(QLabel('Provider'), 1, 0)
    gridL.addWidget(self.providerCB, 1, 1, 1, 3)
    gridL.addWidget(QLabel('Base URL'), 2, 0)
    gridL.addWidget(self.baseURLLE, 2, 1, 1, 3)
    gridL.addWidget(QLabel('API key'), 3, 0)
    keyL = QHBoxLayout()
    keyL.addWidget(self.keyLE)
    keyL.addWidget(self.keyToggle)
    gridL.addLayout(keyL, 3, 1, 1, 3)
    gridL.addWidget(QLabel('Model'), 4, 0)
    gridL.addWidget(self.modelCB, 4, 1)
    self.loadButton = Button('Load models', self, Command.LOAD_MODELS, icon='fa5s.sync', style=ButtonStyle.PRIMARY,
                             tooltip='Get the available models from the server, using the API key and base URL')
    gridL.addWidget(self.loadButton, 4, 2, 1, 2)
    gridL.addWidget(self.hint, 5, 1)
    self.measureButton = Button('Measure speed', self, Command.MEASURE, icon='fa5s.stopwatch',
                                style=ButtonStyle.PRIMARY, tooltip='Send the same example item and question to '
                                'each listed model and show the duration. Each model is measured once and server '
                                'load varies: the ranking is reliable, the seconds are approximate.')
    gridL.addWidget(self.measureButton, 5, 2, 1, 2)
    gridL.addWidget(QLabel('Maximum tool rounds'), 6, 0)
    gridL.addWidget(self.maxRoundsSB, 6, 1)
    gridL.addWidget(QLabel('Context'), 7, 0)
    gridL.addWidget(self.contextLE, 7, 1, 1, 3)
    mainL.addStretch(1)
    buttonBox = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
    mainL.addWidget(buttonBox)

    # Signals
    self.profileCB.currentIndexChanged.connect(self.onProfileChanged)
    self.providerCB.currentTextChanged.connect(self.onProviderChanged)
    self.providerCB.textActivated.connect(self.modelCB.clear)                   # user changed: models invalid
    def _toggleKey(checked: bool) -> None:
      """Show or mask the API key

      Args:
        checked (bool): Whether the API key should be visible
      """
      self.keyLE.setEchoMode(QLineEdit.EchoMode.Normal if checked else QLineEdit.EchoMode.Password)
      self.keyToggle.setIcon(qta.icon('fa5s.eye' if checked else 'fa5s.eye-slash'))
    self.keyToggle.toggled.connect(_toggleKey)
    buttonBox.clicked.connect(self.closeDialog)

    # Immediate code
    self.profileCB.setCurrentIndex(max(self.profileCB.findData(llm.get('active', '')), 0))
    self.onProfileChanged()


  def onProfileChanged(self) -> None:
    """Store the fields into the previously shown profile and show the selected one"""
    if self.profileName:
      self.profiles[self.profileName] = {'provider': self.providerCB.currentText(),
                                         'model':    self.modelCB.currentData() or '',
                                         'baseURL':  self.baseURLLE.text().strip(),
                                         'key':      self.keyLE.text().strip()}
    self.profileName = self.profileCB.currentData()
    profile = self.profiles.get(self.profileName, {})
    self.providerCB.setCurrentText(profile.get('provider', 'anthropic'))
    self.modelCB.clear()
    if profile.get('model'):
      self.modelCB.addItem(profile['model'] + (f' · {self.durations[profile["model"]]:.1f} s'
                           if profile['model'] in self.durations else ''), profile['model'])
    self.baseURLLE.setText(profile.get('baseURL', ''))
    self.keyLE.setText(profile.get('key', ''))
    for widget in (self.providerCB, self.modelCB, self.loadButton, self.measureButton, self.keyLE, self.keyToggle):
      widget.setEnabled(bool(self.profileName))
    self.onProviderChanged()


  def onProviderChanged(self) -> None:
    """Enable the base URL for OpenAI-compatible servers and tell if the provider package is missing"""
    provider = self.providerCB.currentText()
    self.baseURLLE.setEnabled(bool(self.profileName) and provider == 'openai')
    missing = bool(self.profileName) and importlib.util.find_spec(provider) is None
    self.hint.setText(f'Package "{provider}" is not installed: pip install {provider}' if missing else '')


  def execute(self, command: Command) -> None:
    """Handle a command from a child button

    Args:
      command (Command): command to execute
    """
    if command is Command.NEW:
      name, ok = QInputDialog.getText(self, 'New profile', 'Name of the new profile')
      name = name.strip()
      if ok and name:
        if name not in self.profiles:
          self.profiles[name] = {}
          self.profileCB.addItem(name, name)
        self.profileCB.setCurrentIndex(self.profileCB.findData(name))
    elif command is Command.LOAD_MODELS:
      provider, apiKey = self.providerCB.currentText(), self.keyLE.text().strip() or None
      QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
      try:
        if provider == 'anthropic':
          import anthropic
          models = [(model.display_name, model.id)
                    for model in anthropic.Anthropic(api_key=apiKey).models.list(lifecycle=['active'])]
        else:
          import openai
          client = openai.OpenAI(api_key=apiKey, base_url=self.baseURLLE.text().strip() or None)
          models = [(model.id, model.id) for model in client.models.list()]
      except Exception as error:                                # network, authentication, and missing package
        self.hint.setText(f'{type(error).__name__}: {error}')
        return
      finally:
        QApplication.restoreOverrideCursor()
      currentModel = self.modelCB.currentData()
      self.modelCB.clear()
      for name, modelID in models:
        self.modelCB.addItem(name + (f' · {self.durations[modelID]:.1f} s' if modelID in self.durations else ''),
                             modelID)
      self.modelCB.setCurrentIndex(max(self.modelCB.findData(currentModel), 0))
      self.hint.setText(f'{len(models)} models loaded')
    elif command is Command.MEASURE and self.modelCB.count():
      modelIDs = [self.modelCB.itemData(i) for i in range(self.modelCB.count())]
      provider, apiKey = self.providerCB.currentText(), self.keyLE.text().strip() or None
      baseURL = self.baseURLLE.text().strip() or None
      userText = f'Item:\n{json.dumps(EXAMPLE_ITEM)}\n\nQuestion:\n{EXAMPLE_QUESTION}'

      def measure(progress: Callable[[str, str], None]) -> None:
        """Send the example to each model and report the duration; runs in the worker thread

        Args:
          progress (Callable): emits (model ID, seconds or error) to the UI thread; empty model ID at the end
        """
        for modelID in modelIDs:
          try:
            start = time.perf_counter()
            if provider == 'anthropic':
              import anthropic
              anthropic.Anthropic(api_key=apiKey).messages.create(model=modelID, max_tokens=400,
                                                                  system=SYSTEM_PROMPT,
                                                                  messages=[{'role': 'user', 'content': userText}])
            else:
              import openai
              openai.OpenAI(api_key=apiKey, base_url=baseURL).chat.completions.create(model=modelID,
                max_tokens=400, messages=[{'role': 'system', 'content': SYSTEM_PROMPT},
                                         {'role': 'user', 'content': userText}])
            progress(modelID, f'{time.perf_counter() - start:.1f}')
          except Exception as error:                              # one failing model does not stop the others
            progress(modelID, f'error: {type(error).__name__}: {error}')
        progress('', '')

      self.measuredCount = 0
      self.measureButton.setEnabled(False)
      self.hint.setText(f'Measuring 1 of {len(modelIDs)}…')
      self.worker = Worker(measure)
      self.worker.setParent(QApplication.instance())              # keep the thread alive if the dialog closes
      self.worker.finished.connect(self.worker.deleteLater)
      self.worker.progress.connect(self.onMeasured)
      self.worker.start()
    elif command is Command.DELETE and self.profileName:
      del self.profiles[self.profileName]
      self.profileName = ''                                           # do not store fields of deleted profile
      self.profileCB.removeItem(self.profileCB.currentIndex())


  @Slot(str, str)
  def onMeasured(self, modelID: str, result: str) -> None:
    """Show the duration of one model in the model list

    Args:
      modelID (str): model that was measured; empty when all models are done
      result (str): duration in seconds, or the error message
    """
    if not modelID:
      self.measureButton.setEnabled(True)
      self.hint.setText('Measurement finished')
      return
    self.measuredCount += 1
    self.hint.setText(f'Measuring {self.measuredCount + 1} of {self.modelCB.count()}…')
    index = self.modelCB.findData(modelID)
    name = self.modelCB.itemText(index).split(' · ')[0]
    if result.startswith('error: '):
      self.durations.pop(modelID, None)
      self.modelCB.setItemText(index, f'{name} · failed')
      self.modelCB.setItemData(index, result, Qt.ItemDataRole.ToolTipRole)
    else:
      self.durations[modelID] = float(result)
      self.modelCB.setItemText(index, f'{name} · {result} s')


  def closeDialog(self, btn: QAbstractButton) -> None:
    """Save the profiles to the configuration file and close

    Args:
      btn (QAbstractButton): button that closed the dialog
    """
    if btn.text().endswith('Cancel'):
      self.reject()
      self.callbackFinished(False)
      return
    self.onProfileChanged()                                            # store the fields of the shown profile
    oldActive = self.comm.configuration.get('llm', {}).get('active', '')
    self.comm.configuration['llm'] = {'active': self.profileName, 'profiles': self.profiles,
                                  'durations': self.durations, 'maxRounds': self.maxRoundsSB.value(),
                                  'context': self.contextLE.text().strip()}
    saveConfiguration(self.comm.configuration)
    if bool(oldActive) != bool(self.profileName) and QMessageBox.question(self, 'Restart required',
       'The lab companion is shown or removed after a restart. Restart now?') == QMessageBox.StandardButton.Yes:
      hardRestart()
    self.accept()
    self.callbackFinished(True)
