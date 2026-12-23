from pcommon import *
def press(w,name,hold):
  "human click on the three dots: press, hold ms, release at the same screen position"
  t=tree(w); v=t.viewport(); r=t.visualRect(find(w,name)); q=QPoint(r.right()-24,r.top()+24); g=v.mapTo(w,q); W=w.windowHandle(); LAST.clear()
  a=(v.width(),w.body.detailsW.isVisible()); popup(None)
  QTest.mouseMove(W,g); wait(ms=100); QTest.mousePress(W,Qt.LeftButton,Qt.NoModifier,g); wait(ms=hold); QTest.mouseRelease(W,Qt.LeftButton,Qt.NoModifier,g); wait(ms=800)
  print(f'  {name[:24]:25} hold {hold}: before (tree width, Details visible) {a} after {(v.width(),w.body.detailsW.isVisible())} -> menu {"OPENED "+str(len(LAST)) if LAST else "did not open"}')
def main():
  comm,w=start(); wait(ms=500); popupEnd=0
  B,C='This is another example task','Data files'
  for hold in (80,0):
    comm.changeProject.emit(proj(w).projID,''); wait(ms=800)
    press(w,B,hold); press(w,B,hold); press(w,B,hold); press(w,C,hold)
    if not w.body.detailsW.isVisible(): press(w,'This is an example task',hold)
    press(w,B,hold)
  finish(comm,w)
if __name__=='__main__': main()
