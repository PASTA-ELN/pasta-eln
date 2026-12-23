from common import *
from PySide6.QtWidgets import QInputDialog
def main():
  comm,w=start(); p=w.body.tabWidget.widget(0)
  a=TMP/'note one.txt'; a.write_text('hello')
  comm.backendThread.worker.beSendTaskReport.connect(lambda t,r,i,pth: print('REPORT',t,r[:200],pth))
  comm.uiRequestTask.connect(lambda t,d: print('TASK',t,d))
  def tick():
    m=app.activeModalWidget(); print('modal', type(m).__name__, m.windowTitle() if m else '', getattr(m,'messageText','')[:300] if m else '', 'visible', m.isVisible() if m else '')
    QTimer.singleShot(2000,tick)
  tick()
  def h(d): d.accept()
  FILES.append(([str(a)],'')); on_modal(h, QInputDialog)
  QTimer.singleShot(12000, lambda: finish())
  trig(w,'Import files…'); wait(ms=14000)
if __name__=='__main__': main()
