from common import *
from anytree import PreOrderIter
from PySide6.QtWidgets import QInputDialog
def main():
  comm,w=start(); store=[]; p=w.body.tabWidget.widget(0)
  comm.backendThread.worker.beSendTaskReport.connect(lambda t,r,i,pth: print('REPORT',t,r[:300],flush=True))
  a=TMP/'note one.txt'; a.write_text('hello'); b=TMP/'b.csv'; b.write_text('1,2\n3,4\n')
  n0=db('select count(*) from main')
  trig(w,'Import files…'); settle(); print('no selection', db('select count(*) from main')==n0)
  FILES.append(([str(a),str(b)],'')); on_modal(lambda d:d.reject(), QInputDialog); trig(w,'Import files…'); settle(); print('cancel folder', db('select count(*) from main')==n0)
  lab=[]
  def h(d): lab.extend(d.comboBoxItems()); d.setTextValue(next(i for i in d.comboBoxItems() if i.endswith('Data files'))); d.accept()
  FILES.append(([str(a),str(b)],'')); on_modal(h, QInputDialog); msg(store); trig(w,'Import files…'); wait(lambda: store); wait(ms=800)
  print(lab, store); print(db('select count(*) from main'), db("select b.path,m.type from branches b join main m on m.id=b.id where path like '%note one%' or path like '%/b.csv'"))
  print('tree', [n.name for n in PreOrderIter(p.hierarchy) if 'note' in n.name or n.name=='b.csv'], 'waitDialog', comm.waitDialog.isVisible())
  bad=TMP/'bad.eln'; bad.write_text('nozip'); store.clear(); FILES.append((str(bad),'')); msg(store); trig(w,'Import ELN into project'); wait(lambda: store); settle(); print('bad ELN', store)
  # delete
  pid=comm.projectID
  answer(QMessageBox.StandardButton.No); trig(w,'Remove current project…'); settle(); print('delete No', len(db("select id from main where id=?",(pid,))))
  answer(); trig(w,'Remove current project…'); settle(); wait(ms=600)
  print('delete Yes', db("select id,type,name from main"), db('select * from branches'), [x.name for x in DATA.iterdir()])
  print('cards', cardinfo(w), 'home', tabs(w)[1], 'still shown', p.docProj.get('name') if p.mainL.count() else None, 'widgets', p.mainL.count(), 'comm.projectID', comm.projectID)
  openmenus(w); print('project actions', [x for x in allacts(w) if x[0].startswith('&Project >')]); shot(w,'mainwindow_after_delete')
  print('ERR before', ERRORS)
  # what now: use Export
  store.clear(); FILES.append((str(TMP/'x.eln'),'')); msg(store); trig(w,'Export project as ELN'); wait(ms=1500); print('export after delete', store)
  finish(comm,w)
if __name__=='__main__': main()
