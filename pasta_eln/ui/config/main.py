""" Entire config dialog (dialog is blocking the main-window, as opposed to create a new widget-window)"""
import copy
import logging
from enum import Enum, auto
from PySide6.QtWidgets import QDialog, QHBoxLayout, QMessageBox, QTabWidget, QVBoxLayout, QWidget
from ...addons import updateAddOnList
from ...configuration_file import loadConfiguration, saveConfiguration
from ...installation_tools import hardRestart
from ...lab_companion.config import ConfigurationLabCompanion
from ..gui_communicate import Communicate
from ..gui_style import SPACE, Button, ButtonStyle, shortcut
from ..message_dialog import showMessage
from ..repositories.config import ConfigurationRepositories
from .add_on_parameter import ConfigurationAddOnParameter
from .authors import ConfigurationAuthors
from .gui import ConfigurationGUI
from .project_group import ProjectGroup
from .tab import ConfigurationTab

# Loading times of tabs: min - max of 3 runs
# Tab 'Project group' loaded in 0.022 - 0.023 seconds
# Tab 'Appearance'    loaded in 0.045 - 0.047 seconds
# Tab 'Author'        loaded in 0.014 seconds
# Tab 'Repository'    loaded in 0.013 seconds
# Tab 'Add-on parameters' loaded in 0.672 - 0.672 seconds


class Configuration(QDialog):
  """ Main class of entire config dialog """
  def __init__(self, comm:Communicate):
    """
    Initialization

    Args:
      comm (Communicate): shared communication object
    """
    super().__init__()
    self.comm = comm
    self.setWindowTitle('Configure PASTA-ELN')
    self.setMinimumWidth(1200)

    # GUI elements
    mainL = QVBoxLayout(self)
    self.tabW = QTabWidget(self)
    mainL.addWidget(self.tabW)
    self.tabs:dict[str,ConfigurationTab] = {}                               # to hold the actual tab instances
    self.placeholders = {}                                                       # to hold placeholder widgets
    self.tabClasses:dict[str,type[ConfigurationTab]] = {
      'Project group': ProjectGroup,
      'Interface': ConfigurationGUI,
      'Author': ConfigurationAuthors,
      'Repository': ConfigurationRepositories,
      'Lab companion': ConfigurationLabCompanion,
      'Add-on parameters': ConfigurationAddOnParameter
    }
    if 'develop' not in self.comm.configuration:                                 # lab companion: hidden topic
      del self.tabClasses['Lab companion']
    for name in self.tabClasses:
      placeholder = QWidget()                                   # Only create empty placeholder tabs initially
      self.placeholders[name] = placeholder
      self.tabW.addTab(placeholder, name)

    footerL = QHBoxLayout()
    footerL.setContentsMargins(0, SPACE.S, 0, 0)
    footerL.setSpacing(SPACE.M)
    mainL.addLayout(footerL)
    footerL.addStretch(1)
    self.cancelBtn = Button('Cancel', self, Command.CANCEL, footerL, tooltip='Discard all changes')
    self.saveBtn   = Button('Save', self, Command.SAVE, footerL, tooltip='Save the changes of all tabs',
                            style=ButtonStyle.HIGHLIGHTED)
    self.saveShortcut = shortcut('Ctrl+Return', self, lambda: self.execute(Command.SAVE))
    self.tabW.currentChanged.connect(self.loadTab)                                  # connect after tabs exist
    self.loadTab(self.tabW.currentIndex())


  def loadTab(self, index:int) -> None:
    """ Load the tab content when the tab is clicked
    - Replace the placeholder's content (layout and widget inside it)

    Args:
      index (int): index of the tab that was clicked
    """
    tabName = self.tabW.tabText(index)
    if tabName not in self.tabs and tabName in self.tabClasses:
      # Create the actual tab content
      tabClass = self.tabClasses[tabName]
      self.tabs[tabName] = tabClass(self.comm)
      placeholder = self.placeholders[tabName]
      placeholderL = placeholder.layout()
      if placeholderL is not None:
        placeholderL.deleteLater()                                            # Clear the placeholder's layout
      layout = QVBoxLayout(placeholder)
      layout.setContentsMargins(0, 0, 0, 0)
      layout.addWidget(self.tabs[tabName])                                 # Add the actual tab content widget


  def execute(self, command:'Command') -> None:
    """
    Save the entries of all opened tabs, or none of them

    Args:
      command (Command): command emitted by the associated control
    """
    if command is Command.CANCEL:
      self.reject()
      return
    for name, tab in self.tabs.items():
      if message := tab.check():
        self.tabW.setCurrentWidget(self.placeholders[name])
        showMessage(self, 'Configuration error', message)
        return
    configuration  = copy.deepcopy(self.comm.configuration)
    restartReasons = [reason for tab in self.tabs.values() if (reason := tab.save(configuration))]
    previous = self.comm.configuration
    self.comm.configuration = configuration
    group = self.comm.projectGroup
    if not self.comm.start(group if group in configuration['projectGroups'] else configuration['defaultProjectGroup']):
      self.comm.configuration = previous                              # database is not upgraded: save nothing
      return
    saveConfiguration(configuration)
    for name, config in configuration['projectGroups'].items():
      if config['addOnDir'] != previous['projectGroups'].get(name, {}).get('addOnDir'):
        logging.info('Add-ons of project group %s: %s', name, updateAddOnList(name))
        config['addOns'] = loadConfiguration()['projectGroups'][name]['addOns']
    self.accept()
    if restartReasons and QMessageBox.question(self, 'Restart required', '\n'.join(restartReasons)+'\nRestart now?') \
        == QMessageBox.StandardButton.Yes:
      hardRestart()


class Command(Enum):
  """ Commands used in this file """
  SAVE   = auto()
  CANCEL = auto()
