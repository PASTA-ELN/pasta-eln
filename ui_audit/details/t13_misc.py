from common import *
from t11_rel import names,lines,sec
def main():
  comm,w,D=setup(); auto(); R=D.relationshipView
  comm.uiRequestTask.emit(Task.ADD_DOC,{'hierStack':[],'docType':'sample','doc':{'name':'loose sample'}}); wait(ms=700)
  table(w,'sample',comm,'loose sample'); x=sec(D,'Relationships'); click(x.toggle,QPoint(20,10)); settle(); print('REL loose sample, default controls (levels=%d):'%R.depthSpinBox.value(),names(R),'errors',len(ERRORS)); shot(D,'details_rel_loose')
  R.depthSpinBox.setValue(1); settle(); print('  levels=1',names(R)); R.depthSpinBox.setValue(2); settle()
  table(w,'sample',comm,'Example sample'); print('linked sample',len(names(R))); e=len(ERRORS); click(R.showHierarchy,QPoint(8,R.showHierarchy.height()//2)); settle(); print('sample without links, Hierarchy off ->',names(R),'new errors',len(ERRORS)-e)
  click(R.showHierarchy,QPoint(8,R.showHierarchy.height()//2)); settle(); 
  # stale graph after saving a link while Details is open
  n=lines(R); comm.uiRequestTask.emit(Task.EDIT_DOC,{'doc':{'id':nid('Example sample'),'name':'Renamed sample'},'newProjID':[]}); wait(ms=900); print('after rename title',D.titleLabel.text(),'graph',[x for x in names(R) if 'sample' in x])
  # details level Default vs Advanced attachments, title/indicator, hidden item info
  # hide twice from the still displayed row
  table(w,'measurement',comm,'simple.csv'); q=lambda: db('select show from branches where id=?',(nid('simple.csv'),)); print('hide',q()); pick(D.actionsMenu,'Hide item'); wait(ms=600)
  t=body(w).currentWidget(); m=t.table.model(); r=next(r for r in range(m.rowCount()) if m.documentIds[r]==nid('simple.csv')); print('  after 1st',q()); 
  c=next(c for c in range(m.columnCount()) if not t.table.isColumnHidden(c)); click_cell(t.table,m.index(r,c)); settle(); print('  pane reopened',D.isVisible()); pick(D.actionsMenu,'Hide item'); settle(); print('  after 2nd',q())
  # folder deleted on disk, OS refuses
  import shutil; from PySide6.QtGui import QDesktopServices
  table(w,'x1',comm,'This is an example task'); shutil.rmtree(DATA/'PastasExampleProject/000_ThisIsAnExampleTask'); pick(D.openMenu,'Open folder in file browser'); print('missing folder',[(a,b[-140:]) for a,b in dlg()])
  # test extraction report images / remote link: http blocked
  table(w,'measurement',comm,'simple.png'); 
  import sqlite3
  for l in ('Test extraction','Save image'):
    REP.clear(); pick(D.actionsMenu,l); dlg(3000); print(l,[(x[0],x[1][:60],'image bytes',x[2]) for x in REP])
  c=sqlite3.connect(DATA/'pastaELN.db',timeout=5); c.execute("update branches set path='https://example.org/simple.png' where id=? ",(nid('simple.png'),)); c.commit(); c.close()
  table(w,'measurement',comm,'simple.png'); print('remote',entries(D.openMenu),entries(D.actionsMenu))
  for l in ('Rerun extractors','Test extraction'):
    n0=db('select id,type from main where name=?',('simple.png',)); pick(D.actionsMenu,l); print(l,[(a,b[:200]) for a,b in dlg(3000)],n0==db('select id,type from main where name=?',('simple.png',)))
  finish(comm,w)
if __name__=='__main__': main()
