from common import *
def main():
  comm,w=start(); T=w.body.tabWidget; bar=T.tabBar()
  i=[T.tabText(i) for i in range(T.count())].index('Samples'); p0=bar.tabRect(i).center()
  QTest.mousePress(bar,Qt.LeftButton,Qt.NoModifier,p0)
  for k in range(1,31): QTest.mouseMove(bar, QPoint(p0.x()+(5-p0.x())*k//30, p0.y()), 10); app.processEvents()
  QTest.mouseRelease(bar,Qt.LeftButton,Qt.NoModifier,QPoint(5,p0.y())); wait(ms=800)
  click(bar, bar.tabRect(1).center()); settle()
  print('clicked again', T.tabText(T.currentIndex()), type(T.currentWidget()).__name__); shot(w,'mainwindow_drag_mismatch')
  finish(comm,w)
if __name__=='__main__': main()
