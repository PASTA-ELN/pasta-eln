""" config tab on GUI / Appearance / Interface elements """
from typing import Any
from PySide6.QtWidgets import QComboBox, QFormLayout, QGroupBox, QLabel, QLineEdit, QVBoxLayout
from ...constants import configurationGUI
from ..gui_communicate import Communicate
from .tab import ConfigurationTab


class ConfigurationGUI(ConfigurationTab):
  """ config tab on GUI / Appearance / Interface elements """
  def __init__(self, comm:Communicate):
    """
    Initialization

    Args:
      comm (Communicate): Shared communication object
    """
    super().__init__(comm)
    self.sectionGroups:dict[str, QGroupBox] = {}
    #GUI elements
    if hasattr(self.comm, 'configuration'):
      onDisk = self.comm.configuration['GUI']
      mainL  = QVBoxLayout(self)
      for label, items  in configurationGUI.items():                                                 # section
        groupbox = QGroupBox(label.capitalize())
        self.sectionGroups[label] = groupbox
        mainL.addWidget(groupbox)
        sectionL = QFormLayout(groupbox)
        for k,v in items.items():
          self.widget: QLineEdit | QComboBox
          if k == 'scanExcludePatterns':
            self.widget = QLineEdit(', '.join(str(item) for item in self.comm.configuration['scanExcludePatterns']))
            sectionL.addRow(QLabel(v[0]), self.widget)
          else:
            self.widget = self.addRowList(sectionL, label=v[0], default=str(onDisk[k]), itemList=[str(i) for i in v[2]])
          setattr(self, k, self.widget)
        if label == 'appearance':
          self.detailsLevel.currentTextChanged.connect(self.updateAdvancedVisibility)# type: ignore[attr-defined]
      self.updateAdvancedVisibility(self.detailsLevel.currentText())# type: ignore[attr-defined]
    self.setStyleSheet(f"QLineEdit, QComboBox {{ {self.comm.palette.get('secondaryText', 'color')} }}")
    #TODO allow users to switch of info after extractor success


  def save(self, configuration:dict[str,Any]) -> str:
    """
    Store the entries

    Args:
      configuration (dict): configuration to change

    Returns:
      str: reason for a restart; empty if none is required
    """
    oldTheme = configuration['GUI'].get('theme')
    for items in configurationGUI.values():
      for k in items.keys():
        try:
          widget = getattr(self, k)
          if k == 'scanExcludePatterns':
            configuration[k] = [item.strip() for item in widget.text().split(',') if item.strip()]
          else:
            configuration['GUI'][k] = int(widget.currentText())
        except ValueError:                                                           # not a number: keep text
          configuration['GUI'][k] = getattr(self, k).currentText()
    if configuration['GUI'].get('theme') != oldTheme:                # theme colors are cached by many widgets
      return 'The color style is applied after a restart.'
    return ''


  def updateAdvancedVisibility(self, detailsLevel:str) -> None:
    """Update visibility of the Advanced configuration group

    Args:
      detailsLevel (str): Selected interface detail level
    """
    self.sectionGroups['advanced'].setVisible(detailsLevel == 'Advanced')


  def addRowList(self, layout:QFormLayout, label:str, default:str, itemList:list[str]) -> QComboBox:
    """
    Add a row with a combo-box to the form

    Args:
      layout (QLayout): layout to add row to
      label (str): label used in form
      default (str): default value
      itemList (list[str]): items to choose from

    Returns:
      QCombobox: filled combobox
    """
    widget = QComboBox()                                                     # pylint: disable=qt-local-widget
    labelWidget = QLabel(label)
    widget.addItems(itemList)
    widget.setCurrentText(default)
    layout.addRow(labelWidget, widget)
    return widget
