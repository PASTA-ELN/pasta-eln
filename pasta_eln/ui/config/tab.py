""" Base class of all tabs in the configuration dialog """
from typing import Any
from PySide6.QtWidgets import QWidget
from ..gui_communicate import Communicate


class ConfigurationTab(QWidget):
  """ Base class of all tabs: the dialog has the Save and Cancel buttons, a tab only changes its own widgets """
  def __init__(self, comm:Communicate):
    """
    Initialization

    Args:
      comm (Communicate): shared communication object
    """
    super().__init__()
    self.comm = comm


  def check(self) -> str:
    """
    Check the entries before any tab is saved

    Returns:
      str: message to the user, if the entries cannot be saved; else empty
    """
    return ''


  def save(self, configuration:dict[str,Any]) -> str:
    """
    Store the entries

    Args:
      configuration (dict): configuration to change; the dialog writes it to disk

    Returns:
      str: reason for a restart; empty if none is required
    """
    raise NotImplementedError
