from pcommon import *
def main():
  comm,w=start(); w.resize(1600,3000); settle(); auto(); watch(comm)
  A,B,C='This is an example task','This is another example task','Data files'
  D=w.body.detailsW; ds=lambda: (D.isVisible(), D.docID and db('SELECT name FROM main WHERE id=?',(D.docID,)))
  def at(n,nth=0): t=tree(w); r=t.visualRect(find(w,n,nth)); return t.viewport(),r.topLeft()+QPoint(80,12),r
  v,p,r=at(A); click(v,p); settle(); print('click A',ds()); click(v,p); settle(); print('again',ds()); wait(ms=700); click(v,p); settle(); print('3rd',ds())
  v,p,r=at('simple.csv'); click(v,p); settle(); print('click csv',ds())
  header(w,'btnMore','Show project in Details'); print('project in details',ds()); header(w,'btnMore','Show project in Details'); print('again',ds())
  click(tree(w).viewport(),QPoint(400,tree(w).viewport().height()-5)); settle(); print('empty area',ds())
  print('### double click opens form'); save_as('Renamed sample'); v,p,r=at('Example sample'); wait(ms=700)
  click(v,p); QTest.mouseDClick(v,Qt.LeftButton,Qt.NoModifier,p); settle(); wait(ms=500); print(db("SELECT name FROM main WHERE type='sample'")); shot(w,'project_rename')
  save_as('Renamed folder'); v,p,r=at(A); click(v,p); QTest.mouseDClick(v,Qt.LeftButton,Qt.NoModifier,p); settle(); wait(ms=500); print(br('Renamed folder')[0][:2],check())
  reopen(w,comm); print(names(w)[:1])
  print('### overflow button'); v,p,r=at(B); q=QPoint(r.right()-24,r.top()+24); QTest.mouseMove(v,q); settle(); shot(w,'project_hover'); popup(None); click(v,q); settle(); print('menu',LAST)
  popup('Compact/Full item view'); click(v,q); settle(); wait(ms=300); print(db('SELECT gui FROM main WHERE name=?',(B,)))
  print('### scroll to doc from table/changeProject'); comm.changeProject.emit(proj(w).projID,did('simple.csv')); wait(ms=600); print('current',tree(w).currentIndex().data())
  print('### keyboard'); 
  t=tree(w); t.setFocus(); t.setCurrentIndex(find(w,B)); QTest.keyClick(t,Qt.Key_Left); settle(); print('Left collapses',db('SELECT gui FROM main WHERE name=?',(B,))); QTest.keyClick(t,Qt.Key_Right); settle(); print('Right expands',db('SELECT gui FROM main WHERE name=?',(B,)))
  n=len(CALLS); 
  opened=[]; on_modal(lambda d:(opened.append(type(d).__name__),d.reject()),QDialog,2); QTest.keyClick(t,Qt.Key_F2); wait(ms=600); print('F2 inline editor?',bool(t.findChildren(QWidget,'qt_treeview_editor')),t.state())
  from PySide6.QtWidgets import QLineEdit
  print('editors',[type(x).__name__ for x in t.viewport().findChildren(QLineEdit)])
  finish(comm,w)
if __name__=='__main__': main()
