from common import *
from PySide6.QtWidgets import QInputDialog
def main():
  comm,w=start(); p=w.body.tabWidget.widget(0)
  a=TMP/'note one.txt'; a.write_text('hello')
  def tick():
    m=app.activeModalWidget()
    if isinstance(m,MessageDialog):
      print('active', app.activeWindow(), 'mouseGrab', QWidget.mouseGrabber(), 'popup', app.activePopupWidget())
      click(m.okButton); settle(); print('after click visible', m.isVisible())
      if m.isVisible(): QTest.keyClick(m, Qt.Key_Return); settle(); print('after Return visible', m.isVisible()); print(app.widgetAt(m.okButton.mapToGlobal(m.okButton.rect().center())), m.geometry()); m.okButton.click()
      return
    QTimer.singleShot(500,tick)
  tick()
  FILES.append(([str(a)],'')); on_modal(lambda d:d.accept(), QInputDialog)
  trig(w,'Import files…'); wait(ms=9000)
  finish(comm,w)
if __name__=='__main__': main()
