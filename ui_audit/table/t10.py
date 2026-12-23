from tlib import *
from pasta_eln.ui.form.form import Form
from pasta_eln.backend_worker.worker import Task
def main():
  comm,w,pid,t=go(True,'sample')
  ids=dict(db("SELECT name,id FROM main WHERE type='sample'"))
  def tag(n,tags): comm.uiRequestTask.emit(Task.EDIT_DOC,{'doc':{'id':ids[n],'tags':tags},'newProjID':[]})
  tag('alpha',['red','blue']); tag('bravo',['red','_curated','_3']); settle(); print(db('SELECT * FROM tags'))
  t.refresh(); settle(); print('tags col',[(n,cell(t,n,2).data()) for n in names(t)])
  g=tab(w,'_tags_'); R=lambda: [(g.table.model().index(r,1).data(),g.table.model().index(r,2).data()) for r in range(g.table.model().rowCount())]; print(R()); shot(w,'table_tagsview')
  def selR(rows):
    for k,r in enumerate(rows): QTest.mouseClick(g.table.viewport(),Qt.LeftButton,Qt.ControlModifier if k else Qt.NoModifier,g.table.visualRect(g.table.model().index(r,1)).center()); wait(ms=80)
  S=lambda: db("SELECT name,show FROM main JOIN branches USING(id) WHERE name IN ('alpha','bravo')")
  # hide both rows of alpha
  selR([i for i,x in enumerate(R()) if x[1]=='alpha']); print('sel',len(g.selectedDocumentIds())); menu(g.actionMenu,'Hide/show'); settle(); print('hide twice',S())
  selR([i for i,x in enumerate(R()) if x[1]=='bravo'][:1]); menu(g.actionMenu,'Hide/show'); settle(); print('hide one',S(),R())
  # group edit from tags
  selR([i for i,x in enumerate(R()) if x[1] in('alpha','bravo') and x[0]=='red']); before=db("SELECT name,type,comment FROM main WHERE name IN ('alpha','bravo')")
  def ge(d): print('fields',d.allUserElements,d.doc.get('type')); d.textEdit_comment.setPlainText('TG'); btn(d,'Save').click()
  on_modal(ge,Form); menu(g.actionMenu,'Edit group'); settle(); print(before,db("SELECT name,type,comment FROM main WHERE name IN ('alpha','bravo')"),db('SELECT * FROM tags')); print('ERR',ERRORS[-1:] )
  # csv, delete (both rows of alpha)
  selR([i for i,x in enumerate(R()) if x[1]=='alpha']); answer(); menu(g.actionMenu,'Remove selected'); on_modal(lambda d:(print('DIALOG',d.windowTitle(),[l.text()[:200] for l in d.findChildren(__import__('PySide6.QtWidgets',fromlist=['x']).QLabel)]),d.reject()),QDialog); settle(); settle(); print('deleted',db("SELECT name FROM main WHERE type LIKE 'sample%'"),R(),'modal',QApplication.activeModalWidget(),[type(x).__name__+x.windowTitle() for x in QApplication.topLevelWidgets() if x.isVisible()]); print('ERR',ERRORS)
  finish(comm,w)
if __name__=='__main__': main()
