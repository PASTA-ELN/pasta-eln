from dragplatform import *
from pcommon import *
from PySide6.QtCore import QObject
def main():
  comm,w=start()
  o=ptv.TreeView.dropEvent
  def d(self,e):
    print('DROP',e.position(),self.dropIndicatorPosition(),self.indexAt(e.position().toPoint()).data(),e.isAccepted()); o(self,e); print(' after', e.isAccepted(), e.dropAction())
  ptv.TreeView.dropEvent=d
  s=ptv.TreeView.startDrag
  class F(QObject):
    def eventFilter(self,o,e):
      if e.type() in (QEvent.MouseMove,QEvent.MouseButtonPress,QEvent.MouseButtonRelease,QEvent.DragEnter,QEvent.DragMove,QEvent.Drop,QEvent.DragLeave): print(type(o).__name__,e.type(), getattr(e,'buttons',lambda:'')())
      return False
  f=F(); 
  t=tree(w); print('win',w.windowHandle(), t.dragEnabled(), t.state())
  app.installEventFilter(f)
  drag(w,'This is an example task','This is another example task','on')
  app.removeEventFilter(f)
  finish(comm,w)
if __name__=='__main__': main()
