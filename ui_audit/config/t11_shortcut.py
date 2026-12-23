from cfg import *
def main():
  comm,w=start()
  def mk(active,help_):
    def h(d,t):
      from PySide6.QtWidgets import QLineEdit
      if active: d.activateWindow(); 
      f=next(x for x in t.findChildren(QLineEdit)) if t.findChildren(QLineEdit) else t; f.setFocus(); wait(ms=100)
      print(' active', QApplication.activeWindow()==d, 'enabled', t.saveShortcut.isEnabled(), t.saveShortcut.key().toString()); QTest.keyClick(f, Qt.Key_Return, Qt.ControlModifier); settle(); print(' Ctrl+Return closes', not d.isVisible())
      if d.isVisible(): QTest.keyClick(d.windowHandle(), Qt.Key_Return, Qt.ControlModifier); settle(); print(' via window handle', not d.isVisible())
    return h
  for tab in ('Repository','Add-on parameters'):
    for a in (False,True): print(tab,a); openConf(w,mk(a,0),tab)
  finish(comm,w)
if __name__=='__main__': main()
