""" Utility function used by the data hierarchy configuration module """
#  PASTA-ELN and all its sub-parts are covered by the MIT license
#
#  Copyright (c) 2023
#
#  Author: Jithu Murugan
#  Filename: utility_functions.py
#
#  You should have received a copy of the license with this file. Please refer the license file for more information

from PySide6.QtCore import QEvent, Qt
from PySide6.QtGui import QMouseEvent
from PySide6.QtWidgets import QStyleOptionViewItem


def isClickWithinBounds(event: QEvent,
                        option: QStyleOptionViewItem) -> bool:
  """
  Check if the left-click event happened within the rect area of the QStyleOptionViewItem
  Args:
    event (QEvent): Mouse event captured from the view
    option (QStyleOptionViewItem): Option send during the edit event
  Returns:
    bool: Whether the mouse event is inside the item-view bounds
  """
  if (event and option
      and event.type() == QEvent.Type.MouseButtonRelease
      and isinstance(event, QMouseEvent) and event.button() == Qt.MouseButton.LeftButton):
    e = QMouseEvent(event)
    clickX = e.x()
    clickY = e.y()
    r = option.rect
    return (r.left() < clickX < r.left() + r.width() and r.top() < clickY < r.top() + r.height())
  return False
