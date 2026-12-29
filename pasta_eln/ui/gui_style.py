""" all styling of buttons and other general widgets, some defined colors """
import logging
import re
from collections.abc import Callable
from enum import Enum, auto
from typing import Any, Final, Literal, Protocol
import qtawesome as qta
from PySide6.QtCore import QByteArray, QSize, Qt
from PySide6.QtGui import QIcon, QImage, QMouseEvent, QPixmap, QShortcut
from PySide6.QtSvgWidgets import QSvgWidget
from PySide6.QtWidgets import QFrame, QLabel, QLayout, QPushButton, QSizePolicy, QVBoxLayout, QWidget


class _Spacing:
  """Shared layout distances, in logical pixels"""
  S: Final[int]  = 4
  M: Final[int]  = 12
  L: Final[int]  = 36
  XL: Final[int] = 72
SPACE = _Spacing()


class Widget(QWidget):
  """Base class for widgets that receive commands from child controls"""
  comm: Any

  def execute(self, command: Any) -> None:
    """Handle a command issued by a child control
      Args:
        command (Any): command emitted by the associated control
    """
    raise NotImplementedError(f'{type(self).__name__} does not handle commands')


class CommandHost(Protocol):
  """Minimal interface required by controls that dispatch commands"""
  comm: Any

  def execute(self, command: Any) -> None:
    """Handle a command issued by a child control
      Args:
        command (Any): command emitted by the associated control
    """


class ButtonStyle(Enum):
  """The visual role of a :class:`Button`"""
  DEFAULT     = auto()
  HIGHLIGHTED = auto()
  PRIMARY     = auto()


class Button(QPushButton):
  """A command button that optionally adds itself to a layout"""
  def __init__(self, label: str, widget: CommandHost, command: Any | None = None,
               layout: QLayout | None = None, *, icon: str | None = None,
               tooltip: str = '', style: ButtonStyle = ButtonStyle.DEFAULT,
               iconSize: Literal['m', 'l'] = 'm', flat: bool = False,
               checkable: bool = False) -> None:
    """Create a command button and optionally add it to a layout

    Args:
      label (str): Text shown on the button; an empty label creates an icon-only button
      widget (CommandHost): Command host that receives the button's command
      command (Any | None): Command passed to the host when the button is clicked
      layout (QLayout | None): Optional layout to which the button is added
      icon (str | None): Optional QtAwesome icon name
      tooltip (str): Optional explanatory text shown on hover
      style (ButtonStyle): Visual role controlling button emphasis and icon color
      iconSize (Literal['m', 'l']): Named size of the icon-only or displayed icon button
      flat (bool): Whether the button should omit its default frame
      checkable (bool): Whether the button maintains a checked state
    """
    super().__init__(label)
    self.label = label
    self.buttonIconSize = QSize(32,32) if iconSize=='l' else QSize(20,20)
    self.setAutoDefault(False)
    self.setDefault(style is ButtonStyle.HIGHLIGHTED)
    self.setFlat(flat)
    self.setCheckable(checkable)
    if not label:
      self.setFixedSize(self.buttonIconSize)
    if command is not None:
      self.clicked.connect(lambda: widget.execute(command))
    if tooltip:
      self.setToolTip(tooltip)
    if icon is not None:
      color = widget.comm.palette.getThemeColor('foreground', 'base')
      if style is ButtonStyle.HIGHLIGHTED:
        color = widget.comm.palette.getThemeColor('background', 'base')
      if style is ButtonStyle.PRIMARY:
        color = widget.comm.palette.getThemeColor('primary', 'base')
      self.setIcon(qta.icon(icon, color=color))
      self.setIconSize(self.buttonIconSize)
    if layout is not None:
      layout.addWidget(self)


  def setTestResult(self, success: bool | None) -> None:
    """Show whether a connection or credential test succeeded
      Args:
        success (bool): whether the operation succeeded; None if the entries changed since the test
    """
    if success is None:
      self.setStyleSheet('')
      self.setText(self.label)
      self.setIcon(QIcon())
      return
    self.setStyleSheet('background: #00FF00' if success else 'background: #FF0000')
    self.setText('')
    self.setIcon(qta.icon('fa5s.check-square' if success else 'fa5.times-circle', scale_factor=1))


class CollapsibleSection(QFrame):
  """A titled section whose content can be shown or hidden"""

  def __init__(self, title: str, contentWidget: QWidget, *, expanded: bool = True,
               boldTitle: bool = False, outlined: bool = False) -> None:
    """

    Args:
      title (str): title of the section
      contentWidget (QWidget): widget to be shown or hidden
      expanded (bool): whether the section should be expanded by default
      boldTitle (bool): whether the title should be bold
      outlined (bool): whether the section should be outlined
    """
    super().__init__()
    self.title = title
    self.contentWidget = contentWidget
    self.outlined = outlined

    self.toggle = QPushButton(title)
    self.toggle.setCheckable(True)
    self.toggle.setAutoDefault(False)
    self.toggle.setFlat(True)
    self.toggle.setIconSize(QSize(32, 32))
    titleStyle = ' font-weight: bold;' if boldTitle else ''
    self.toggle.setStyleSheet(f'text-align: left; border: 0; padding: 6px 0;{titleStyle}')
    self.toggle.clicked.connect(self.setExpanded)

    layout = QVBoxLayout(self)
    layout.setContentsMargins(4, 0, 4, 4)
    layout.setSpacing(0)
    layout.addWidget(self.toggle)
    layout.addWidget(self.contentWidget)
    self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Minimum)

    self.setExpanded(expanded)

  def setExpanded(self, expanded: bool) -> None:
    """Show or hide the content and update the disclosure icon
    Args:
      expanded (bool): True if the content should be shown, False otherwise
    """
    self.toggle.setChecked(expanded)
    self.contentWidget.setVisible(expanded)
    iconName = 'ri.arrow-drop-down-line' if expanded else 'ri.arrow-drop-right-line'
    self.toggle.setIcon(qta.icon(iconName))
    if self.outlined:
      self.setFrameShape(QFrame.Shape.NoFrame if expanded else QFrame.Shape.Box)
      self.setFrameShadow(QFrame.Shadow.Plain)
      self.setLineWidth(1)


def shortcut(key: str, parent: QWidget, function: Callable[[], None]) -> QShortcut:
  """Create a keyboard shortcut owned by ``parent``
    Args:
      key (str): shortcut key (e.g. Ctrl+K)
      parent (QWidget): widget / dialog that host the button and that has the execute function
      function (callable): function to be called when shortcut is triggered

  Returns:
    QShortcut: Configured keyboard shortcut
  """
  shortcutObject = QShortcut(key, parent)                                    # pylint: disable=qt-local-widget
  shortcutObject.activated.connect(function)
  return shortcutObject


def image(data: str, layout: QLayout | None, width: int = -1, height: int = -1,
          anyDimension: int = -1) -> QWidget | None:
  """Create an image widget from base64 raster or SVG data and add it to a layout
    Args:
      data (str): image data in byte64-encoding or svg-encoding
      layout (QLayout): to be added to this layout
      width (int): width of image, dominant if both are given
      height (int): height of image
      anyDimension (int): maximum size in any direction

  Returns:
    QWidget | None: Image widget, or ``None`` when no image data is available
  """
  if data.startswith('data:image/'):
    try:
      byteArr = QByteArray.fromBase64(bytearray(data[22:] if data[21] == ',' else data[23:], encoding='utf-8'))
      imageW = QImage.fromData(byteArr.data())
      if imageW.isNull():
        logging.warning('Could not load image data')
        return None
      pixmap = QPixmap.fromImage(imageW)
      if height > 0:
        pixmap = pixmap.scaledToHeight(height)
      if width > 0:
        pixmap = pixmap.scaledToWidth(width)
      if anyDimension > 0:
        width0 = max(1, pixmap.size().width())
        height0 = max(1, pixmap.size().height())
        if height0 > width0:
          pixmap = pixmap.scaledToHeight(min(anyDimension, height0 * 2))
        else:
          pixmap = pixmap.scaledToWidth(min(anyDimension, width0 * 2))
      label = QLabel()
      label.setPixmap(pixmap)
      label.setAlignment(Qt.AlignCenter)                                                        # type: ignore
      if layout is not None:
        layout.addWidget(label, alignment=Qt.AlignHCenter)                                      # type: ignore
      return label
    except Exception:
      logging.exception('Error processing base64 image')
      return None
  if data.startswith('<?xml'):
    imageSVG = QSvgWidget()
    policy = imageSVG.sizePolicy()
    policy.setHorizontalPolicy(QSizePolicy.Policy.Fixed)
    policy.setVerticalPolicy(QSizePolicy.Policy.Fixed)
    imageSVG.setSizePolicy(policy)
    imageSVG.load(bytearray(data, encoding='utf-8'))
    size = imageSVG.renderer().defaultSize()
    if not size.isEmpty():
      if height > 0:
        size = size.scaled(10**6, height, Qt.AspectRatioMode.KeepAspectRatio)
      if width > 0:
        size = size.scaled(width, 10**6,  Qt.AspectRatioMode.KeepAspectRatio)
      if anyDimension > 0:
        size = size.scaled(anyDimension, anyDimension, Qt.AspectRatioMode.KeepAspectRatio)
      imageSVG.setFixedSize(size)
    if layout is not None:
      layout.addWidget(imageSVG, alignment=Qt.AlignHCenter)                                     # type: ignore
    return imageSVG
  if len(data) > 2:
    logging.error('gui_style.Image: %s', data[:50], exc_info=True)
  return None


class Label(QLabel):
  """ Label widget: headline, ... """
  def __init__(self, text:str='', size:str='', layout:QLayout | None=None,
               function:Callable[[str, str],None] | None=None, docID:str='', tooltip:str='', style:str=''):
    """ Label widget with given font-size and functions:
    - text selection: if only character, easy selection
      - if formatted text: right-mouse-button to select all (There is no other way, apparently)

    Args:
      text (str): text on label
      size (str): size ['h1','h2','h3']
      layout (QLayout): layout to which to add the label
      function (function): function to call on mouse click
      docID (str): docID on other string to connect to this label
      tooltip (str): tooltip shown when mouse hovers the button
      style (str): css style
    """
    super().__init__()
    self.setText(text)
    if text.startswith('#') or text.startswith('<'):
      self.setTextFormat(Qt.TextFormat.RichText)
    self.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse | Qt.TextInteractionFlag.LinksAccessibleByMouse)
    style += 'border: none;'
    if size == 'h1':
      style += 'font-size: 18pt;'
    elif size == 'h2':
      style += 'font-size: 14pt;'
    elif size == 'h3':
      style += 'font-size: 12pt;'
    if style:
      self.setStyleSheet(style)
    if layout is not None:
      layout.addWidget(self)
    self.mouseFunction = function
    self.identifier = docID
    if tooltip != '':
      self.setToolTip(tooltip)
    return

  def mousePressEvent(self, _:QMouseEvent) -> None:
    """
    Event after mouse press: only use internal members, not the event itself
    """
    if self.mouseFunction is not None:
      self.mouseFunction(self.text(), self.identifier)
    return


class HSeparator(QFrame):
  """
  Horizontal Separator
  """
  def __init__(self) -> None:
    super().__init__()
    self.setFrameShape(QFrame.Shape.HLine)
    self.setFrameShadow(QFrame.Shadow.Sunken)
    self.setLineWidth(1)


def clearLayout(layout: QLayout, start: int = 0) -> None:
  """Remove widgets from a layout, retaining the first ``start`` items
    Args:
      layout (QLayout): layout to update
      start (int): number of layout items to retain
  """
  while layout.count() > start:
    item = layout.takeAt(start)
    if item is not None and (widget := item.widget()):
      widget.deleteLater()


def formatTag(tag: str) -> str:
  """Format internal rating tags for display in the tags table
  Args:
    tag (str): tag to be formatted
  Returns:
    str: formatted string
  """
  return '\u2605' * int(tag[1]) if re.fullmatch(r'_\d', tag) else tag
