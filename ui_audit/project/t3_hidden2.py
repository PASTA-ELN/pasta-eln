from dragplatform import *
from pcommon import *
def dlg(d):
  from PySide6.QtWidgets import QLabel,QTextEdit
  print('DIALOG:',d.windowTitle(),[x.text() for x in d.findChildren(QLabel)][:3]); d.reject()
def main():
  comm,w=start(); w.resize(1600,3000); settle(); 
  A,B='This is an example task','This is another example task'
  hide(w,A); scenario(w,comm,'B onto hidden A',B,A,'on')
  on_modal(dlg,QDialog,8); header(w,'btnVisibility','Hide hidden items'); wait(ms=500)
  p=proj(w); print('tree rows', tree(w) and pp(order(w)), 'widgets in layout', p.mainL.count(),'visible header buttons',[b.text() for b in p.findChildren(QPushButton) if b.isVisible()]); shot(w,'project_error')
  on_modal(dlg,QDialog,12); comm,w=restart(comm,w); wait(ms=1000)
  p=proj(w); print('after restart: widgets',p.mainL.count(),[b.text() for b in p.findChildren(QPushButton) if b.isVisible()])
  finish(comm,w)
if __name__=='__main__': main()
