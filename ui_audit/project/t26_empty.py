from dragplatform import *
from pcommon import *
def main():
  o=ptv.TreeView.dropEvent
  def d(self,e): print('DROP called, index valid',self.indexAt(e.position().toPoint()).isValid(),self.dropIndicatorPosition()); o(self,e); print('  accepted',e.isAccepted(),e.dropAction())
  ptv.TreeView.dropEvent=d
  comm,w=start(); w.resize(1600,3400); settle(); S='This is an example subtask'
  for k in range(2):
    t=tree(w); vp=t.viewport(); win=w.windowHandle(); g=lambda p: vp.mapTo(w,p)
    a=t.visualRect(find(w,S)).topLeft()+QPoint(30,12); b=QPoint(500,vp.height()-8); print('height',vp.height(),'empty',not t.indexAt(b).isValid())
    QTest.mouseMove(win,g(a)); QTest.mousePress(win,Qt.LeftButton,Qt.NoModifier,g(a)); pts=[g(a+QPoint(15,15)),g(a+QPoint(30,20)),g(b-QPoint(5,0)),g(b),g(b)]
    for j,p in enumerate(pts): QTimer.singleShot(80*(j+1),lambda p=p: QTest.mouseMove(win,p))
    QTimer.singleShot(560,lambda: QTest.mouseRelease(win,Qt.LeftButton,Qt.NoModifier,g(b))); wait(ms=1500)
    print(pp(order(w)),br(S)[0][:3]); x=order(w); reopen(w,comm); print('same after reopen',x==order(w),check())
  finish(comm,w)
if __name__=='__main__': main()
