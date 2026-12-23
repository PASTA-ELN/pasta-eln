from common import *
def main():
  comm,w=start(); T=w.body.tabWidget; bar=T.tabBar()
  def idx(n): return [T.tabText(i) for i in range(T.count())].index(n)
  def drag(a, b, dx=0):
    p0=bar.tabRect(idx(a)).center(); r=bar.tabRect(idx(b)); p1=QPoint(r.left()+dx if dx else r.center().x(), p0.y())
    QTest.mousePress(bar,Qt.LeftButton,Qt.NoModifier,p0)
    n=25
    for i in range(1,n+1): 
      QTest.mouseMove(bar, QPoint(p0.x()+(p1.x()-p0.x())*i//n, p0.y()), 5); app.processEvents()
    QTest.mouseRelease(bar,Qt.LeftButton,Qt.NoModifier,p1); settle(); wait(ms=400)
  # every tab by click
  for n in ['Devices','Measurements','Samples','Workflows','Tags','Unidentified','Home']:
    click(bar, bar.tabRect(idx(n)).center()); settle(); cw=T.currentWidget()
    print(n, tabs(w)[1], getattr(cw,'docType','project'), len(cw.data) if hasattr(cw,'data') else cw.docProj['name'], 'pid', comm.projectID[:4], cardinfo(w))
  drag('Unidentified','Devices'); print('Unident to left', tabs(w), T.currentWidget().docType, len(T.currentWidget().data))
  drag('Samples','Home',-1 or 2); print('Samples before Home', tabs(w), getattr(T.currentWidget(),"docType","project"), bar.tabData(0))
  drag('Home','Workflows'); print('Home dragged', tabs(w), type(T.currentWidget()).__name__)
  for n in ['Devices','Samples','Home','Unidentified']:
    click(bar, bar.tabRect(idx(n)).center()); settle(); print(n, tabs(w)[1], getattr(T.currentWidget(),'docType','project'))
  c=cards(w)[0]; click(c); settle(); print('card', tabs(w)[1])
  trig(w,'Folders'); settle(); print('Folders after drag', tabs(w))
  drag('Folders','Devices'); print('Folders dragged', tabs(w))
  click(bar, bar.tabRect(idx('Devices')).center()); settle(); print('left', tabs(w))
  trig(w,'Procedures'); settle(); click(bar, bar.tabRect(idx('Home')).center()); settle(); click(bar, bar.tabRect(idx('Workflows')).center()); settle()
  print('subtype remembered', T.currentWidget().docType, T.currentWidget().subTypeCombo.currentText(), len(T.currentWidget().data))
  click(bar, bar.tabRect(idx('Workflows')).center(), Qt.RightButton); settle(); print('right click', app.activePopupWidget())
  click(bar, bar.tabRect(idx('Home')).center()); settle(); bar.setFocus(); QTest.keyClick(bar, Qt.Key_Right); settle(); print('key right', tabs(w)[1])
  QTest.keyClick(w, Qt.Key_Tab, Qt.ControlModifier); settle(); print('ctrl tab', tabs(w)[1])
  # details close on tab change
  shot(w,'mainwindow_tabs')
  finish(comm,w)
if __name__=='__main__': main()
