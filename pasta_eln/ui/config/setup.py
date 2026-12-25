""" Widget: setup tab inside the configuration dialog window """
import logging
from collections.abc import Callable
from enum import Enum
from pathlib import Path
from typing import Any
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFileDialog, QHBoxLayout, QLabel, QMessageBox, QProgressBar, QVBoxLayout, QWidget
from ...constants import exampleDataString, setupText
from ...installation_tools import configuration, createShortcut, exampleData, hardRestart
from ..gui_communicate import Communicate
from ..gui_style import SPACE, Button, ButtonStyle


class ConfigurationSetup(QWidget):
  """
  Main class
  """
  def __init__(self, comm:Communicate, callbackFinished:Callable[[],None]):
    """
    Initialization

    Args:
      comm (Communicate): Shared communication object
      callbackFinished (function): callback function to call upon end
    """
    super().__init__()
    self.comm = comm

    #GUI elements
    self.mainL = QVBoxLayout()
    self.setMinimumWidth(400)
    self.setMinimumHeight(500)
    self.setLayout(self.mainL)
    self.callbackFinished = callbackFinished

    self.mainText = setupText                                                                      # make copy
    self.text = QLabel()
    self.text.setText(self.mainText)
    self.text.setTextFormat(Qt.TextFormat.MarkdownText)
    self.text.setOpenExternalLinks(True)
    self.mainL.addWidget(self.text)
    self.mainL.addStretch(1)
    self.progressBar = QProgressBar(self)
    self.progressBar.setMaximum(24)
    self.progressBar.hide()
    self.mainL.addWidget(self.progressBar)

    footerL = QHBoxLayout()
    footerL.setContentsMargins(SPACE.L, SPACE.M, SPACE.L, 0)
    self.mainL.addLayout(footerL)
    self.button1 = Button('Install && repair', self, [Command.ANALYSE], footerL,
                          style=ButtonStyle.HIGHLIGHTED)
    self.button2 = Button('Finish setup', self, [Command.FINISHED], footerL,
                          style=ButtonStyle.HIGHLIGHTED)
    self.button2.hide()


  def callbackProgress(self, number:int) -> None:
    """
    Increase progressbar by moving to number

    Args:
      number (int): integer to move to
    """
    self.progressBar.setValue(number)
    return


  def execute(self, command:list[Any]) -> None:
    """Main method that does all the analysis: open dialogs
    Args:
      command (list[Any]): command emitted by the associated control
    """
    if command[0] is Command.ANALYSE:
      #Configuration
      res = configuration('test', '')
      if res =='':
        self.mainText = self.mainText.replace('- Configuration of preferences','- Configuration of preferences is acceptable' )
        self.text.setText(self.mainText)
      else:
        dirName = QFileDialog.getExistingDirectory(self, 'Select data folder', str(Path.home()))
        if not dirName:
          self.mainText = self.mainText.replace('- Configuration of preferences', '- Configuration: no data folder selected')
          self.text.setText(self.mainText)
        elif list(Path(dirName).iterdir()):
          button = QMessageBox.question(self, 'Remove all content?', 'Folder is not empty. Do you want to remove all content?',
                                        QMessageBox.StandardButton.No | QMessageBox.StandardButton.Yes,
                                        QMessageBox.StandardButton.No)
          if button == QMessageBox.StandardButton.Yes:
            configuration('repair', dirName)
          else:
            self.mainText = self.mainText.replace('- Configuration of preferences', '- Configuration: installation was not started')
            self.text.setText(self.mainText)
        else:
          configuration('repair', dirName)
      #Shortcut
      button = QMessageBox.question(self, 'Create shortcut?', 'Do you want to create the shortcut for PASTA-ELN on desktop?',
                                    QMessageBox.StandardButton.No | QMessageBox.StandardButton.Yes,
                                    QMessageBox.StandardButton.No)
      if button == QMessageBox.StandardButton.Yes:
        createShortcut()
        self.mainText = self.mainText.replace('- Shortcut creation', '- Shortcut was created')
      else:
        self.mainText = self.mainText.replace('- Shortcut creation', '- Shortcut was not created')
      self.text.setText(self.mainText)
      #Example data
      button = QMessageBox.question(self, 'Create example project?', exampleDataString,
                                    QMessageBox.StandardButton.No | QMessageBox.StandardButton.Yes,
                                    QMessageBox.StandardButton.No)
      if button == QMessageBox.StandardButton.Yes:
        self.progressBar.show()
        exampleData(False, self.callbackProgress, self.comm.projectGroup)
        self.mainText = self.mainText.replace('- Example project', '- Example project was added')
      else:
        self.mainText = self.mainText.replace('- Example project', '- Example project was not added')
      self.text.setText(self.mainText)
      #at end
      self.button1.hide()
      self.button2.show()
      logging.info('Setup analyse end')
    elif command[0] is Command.FINISHED:        # What do do when setup is finished: success or unsuccessfully
      hardRestart()
      # self.callbackFinished()
    return


class Command(Enum):
  """ Commands used in this file """
  ANALYSE   = 1
  FINISHED  = 2
