from common import *
def main():
  comm,w=start(); T=w.body.tabWidget; bar=T.tabBar()
  names=lambda: [(T.tabText(i), getattr(T.widget(i),'docType','PROJECT')) for i in range(T.count())]
  def idx(n): return [T.tabText(i) for i in range(T.count())].index(n)
  def drag(a, x):
    p0=bar.tabRect(idx(a)).center(); QTest.mousePress(bar,Qt.LeftButton,Qt.NoModifier,p0); settle()
    for i in range(1,31): QTest.mouseMove(bar, QPoint(p0.x()+(x-p0.x())*i//30, p0.y()), 10); app.processEvents()
    QTest.mouseRelease(bar,Qt.LeftButton,Qt.NoModifier,QPoint(x,p0.y())); wait(ms=800)
  for n in ['Samples','Devices','Tags']:
    drag(n, 5); print('after drag', n, 'before Home; current tab', T.tabText(T.currentIndex()), '| content', getattr(T.currentWidget(),'docType','PROJECT'), '| visible', [getattr(T.widget(i),'docType','PROJECT') for i in range(T.count()) if T.widget(i).isVisible()])
    print('  order', names()); shot(w,'mainwindow_drag_'+n)
    for m in ['Workflows','Home',n]:
      click(bar, bar.tabRect(idx(m)).center()); settle(); print('  click', m, T.tabText(T.currentIndex()), getattr(T.currentWidget(),'docType','PROJECT'))
  finish(comm,w)
if __name__=='__main__': main()
