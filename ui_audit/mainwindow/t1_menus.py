from common import *
def main():
  comm,w=start()
  for a in allacts(w): print(a)
  openmenus(w); print([a for a in allacts(w) if a[0].startswith('&Project >')])
  print(cardinfo(w), tabs(w), 'projectID', comm.projectID)
  print(db("select id,type,name from main"))
  print(db("select * from branches"))
  bar=w.body.tabWidget.tabBar()
  # shortcuts
  from PySide6.QtCore import Qt as Q
  w.activateWindow(); w.setFocus()
  for k in 'MSWDTU':
    QTest.keyClick(w, getattr(Q,'Key_'+k), Q.ControlModifier); settle()
    print('Ctrl+'+k, tabs(w)[1], 'pid', repr(comm.projectID), w.body.tabWidget.currentWidget().docType, 'rows', len(w.body.tabWidget.currentWidget().data), cardinfo(w))
  QTest.keyClick(w, Q.Key_S, Q.ControlModifier); settle(); print('again S', tabs(w)[1])
  for t in ['Projects','Folders','Measurements','Samples','Workflows','Procedures','Workplans','Worklogs','Devices','Extensions','Tags','Unidentified']:
    trig(w,t); settle(); cw=w.body.tabWidget.currentWidget()
    print(t, '->', tabs(w)[1], cw.docType, len(cw.data), cw.subTypeCombo.currentText(), [x for x in tabs(w)[0] if x[0] in('Projects','Folders')])
  # home after lists
  click(bar, bar.tabRect(0).center()); settle()
  p=w.body.tabWidget.widget(0)
  print('HOME after lists: tab', tabs(w)[1], 'shown project', p.projID, p.docProj.get('name'), 'comm.projectID', repr(comm.projectID), cardinfo(w))
  openmenus(w); print([a for a in allacts(w) if a[0].startswith('&Project >')])
  shot(w,'mainwindow_home_after_list')
  finish(comm,w)
if __name__=='__main__': main()
