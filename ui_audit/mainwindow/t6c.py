from common import *
from PySide6.QtWidgets import QInputDialog
def main():
  comm,w=start(); store=[]
  comm.backendThread.worker.beSendTaskReport.connect(lambda t,r,i,pth: print('REPORT',t,r[:200],flush=True))
  a=TMP/'note one.txt'; a.write_text('hello')
  if 'c' in sys.argv: FILES.append(([str(a)],'')); on_modal(lambda d:d.reject(), QInputDialog); trig(w,'Import files…'); settle()
  def tick():
    m=app.activeModalWidget(); print('modal', type(m).__name__, getattr(m,'messageText',''), len(store), flush=True); QTimer.singleShot(1500,tick)
  tick()
  def h(d): print('h', flush=True); d.setTextValue(next(i for i in d.comboBoxItems() if i.endswith('Data files'))); d.accept()
  QTimer.singleShot(11000, finish)
  FILES.append(([str(a)],'')); on_modal(h, QInputDialog); msg(store); trig(w,'Import files…'); wait(ms=9000)
if __name__=='__main__': main()
