from lib import *
from PySide6.QtWidgets import QScrollArea
def main():
  comm,w=start(); t=auto();
  def imgmenu(d,text):
    iw=d.imageL.parentWidget(); got=[]
    def pop():
      m=app.activePopupWidget()
      if m is None: got.append('NOPOPUP'); return
      got.append([x.text() for x in m.actions()]); [x.trigger() for x in m.actions() if text and x.text()==text]; m.close()
    QTimer.singleShot(200,pop); iw.customContextMenuRequested.emit(QPoint(20,20)); wait(ms=800); return got
  for text in (None,'Open folder in file browser','Save image','Hide'):
    a=rec(M); n=len(ERRORS); f0={p for p in DATA.rglob('*')}
    def f(d):
      typ(el(d,'name'),'typed but unsaved.csv')
      tx=text
      if text=='Change': tx=[x for x in imgmenu(d,None)[0] if x not in('','Save image','Hide','Open folder in file browser')][0]
      print('###',tx,imgmenu(d,tx)); wait(ms=1500); print('  name field now',el(d,'name').text())
      if text is None: shot(d,'form_image')
      click(d.cancelBtn)
    opened(comm,{'id':M},f,4500); print('  db',diff(a,rec(M)),[p.name for p in set(DATA.rglob('*'))-f0],'ERR',[e[-300:] for e in ERRORS[n:]])
  print([(n,str(x)[:900]) for n,x in CALLS]); finish(comm,w)
if __name__=='__main__': main()
