from dragplatform import *
from pcommon import *
def main():
  comm,w=start(); w.resize(1600,3400); settle(); 
  print('### hide/show hidden items'); hide(w,'Example sample'); print('Example sample' in names(w))
  L=lambda: [l.text() for l in proj(w).findChildren(QWidget) if hasattr(l,'text') and callable(l.text) and 'idden' in str(l.text())]
  header(w,'btnVisibility','Hide hidden items'); print('hidden: listed?','Example sample' in names(w),L()); comm,w=restart(comm,w); w.resize(1600,3400); settle(); print('restart','Example sample' in names(w),L())
  header(w,'btnVisibility','Show hidden items'); print('shown: listed?','Example sample' in names(w),L()); comm,w=restart(comm,w); w.resize(1600,3400); settle(); print('restart','Example sample' in names(w))
  print('### drag to empty area = project root')
  t=tree(w); vp=t.viewport(); win=w.windowHandle(); g=lambda p: vp.mapTo(w,p)
  a=t.visualRect(find(w,'This is an example subtask')).topLeft()+QPoint(30,12); b=QPoint(500,vp.height()-8); print('empty',not t.indexAt(b).isValid())
  QTest.mouseMove(win,g(a)); QTest.mousePress(win,Qt.LeftButton,Qt.NoModifier,g(a)); pts=[g(a+QPoint(20,20)),g(b-QPoint(5,0)),g(b),g(b)]
  for k,p in enumerate(pts): QTimer.singleShot(80*(k+1),lambda p=p: QTest.mouseMove(win,p))
  QTimer.singleShot(500,lambda: QTest.mouseRelease(win,Qt.LeftButton,Qt.NoModifier,g(b))); wait(ms=1500)
  x=order(w); print(pp(x),br('This is an example subtask')[0][:3]); reopen(w,comm); print('same after reopen',x==order(w),check())
  finish(comm,w)
if __name__=='__main__': main()
