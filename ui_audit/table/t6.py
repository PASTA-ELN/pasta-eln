from tlib import *
from pasta_eln.ui.form.form import Form
def main():
  comm,w,pid,t=go()
  sortBy(t,'name'); got=[]
  def ed(d): got.append((d.doc.get('name'),d.windowTitle())); d.textEdit_comment.setPlainText('DBL'); btn(d,'Save').click()
  def dbl(view,pos):
    QTest.mouseClick(view.viewport(),Qt.LeftButton,Qt.NoModifier,pos); QTest.mouseDClick(view.viewport(),Qt.LeftButton,Qt.NoModifier,pos)
  on_modal(ed,Form,5); t.table.doubleClicked.connect(lambda i: print('signal',i.row()))
  dbl(t.table,t.table.visualRect(cell(t,'charlie')).center()); settle(); print('dbl',got,db("SELECT name FROM main WHERE comment='DBL'"),names(t))
  # double click on checkbox cell
  got.clear(); on_modal(ed,Form,5); dbl(t.table,t.table.visualRect(cell(t,'alpha',0)).center()); settle(); print('dbl box',got)
  # projects list x0: double click opens project
  menu_=[a for a in w.findChildren(QAction) if 'roject' in a.text()]; print([a.text() for a in menu_])
  comm.changeTable.emit('x0','',''); settle()
  from pasta_eln.ui.table.table import TableView
  tp=[x for x in w.findChildren(TableView) if x.docType=='x0'][0]; print('x0',names(tp),tp.isVisible()); comm.projectID=''
  ch=[]; comm.changeProject.connect(lambda a,b: ch.append(a)); dbl(tp.table,tp.table.visualRect(tp.table.model().index(0,1)).center()); settle(); print('opened',ch==[pid],tp.isVisible(),comm.projectID==pid)
  # new project from list
  comm.changeTable.emit('x0','',''); settle()
  def new(d): QTest.keyClicks(d.key_0,'ProjNew'); btn(d,'Save').click()
  on_modal(new,Form); click(tp.newEntryButton); settle(); print('new project',names(tp),db("SELECT name FROM main WHERE type='x0'"),'sidebar',w.sidebar.projectListL.count(), (DATA).exists() and sorted(p.name for p in DATA.iterdir()))
  tp=[x for x in w.findChildren(TableView) if x.docType=='x0'][0]
  select(tp,'ProjNew'); menu(tp.actionMenu,'Hide/show'); settle(); print(db("SELECT name,show FROM main JOIN branches USING(id) WHERE type='x0'"),'sidebar',w.sidebar.projectListL.count())
  select(tp,'ProjNew'); answer(); menu(tp.actionMenu,'Remove selected'); settle(); print(names(tp),db("SELECT name FROM main WHERE type='x0'"),'sidebar',w.sidebar.projectListL.count(),sorted(p.name for p in DATA.iterdir()))
  finish(comm,w)
if __name__=='__main__': main()
