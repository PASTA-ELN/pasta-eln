"""offscreen platform has a no-op QDrag; "minimal" (also no display) has Qt's real in-process drag, but no icon fonts"""
import sys
if '-platform' not in sys.argv: sys.argv += ['-platform','minimal:freetype']
import harness, qtawesome
from PySide6.QtGui import QIcon
qtawesome.icon = lambda *a, **k: QIcon()
