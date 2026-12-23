from common import *
from pasta_eln.backend_worker.worker import Task
from PySide6.QtWidgets import QLineEdit
def main():
  comm,w=start(); store=[]; p=w.body.tabWidget.widget(0); old=comm.projectID
  comm.uiRequestTask.emit(Task.ADD_DOC, {'hierStack':[], 'docType':'x0','doc':{'name':'Other'}}); settle(); comm.changeSidebar.emit('redraw'); settle()
  answer(); trig(w,'Remove current project…'); settle(); wait(ms=800)
  lab=[l.text() for l in p.findChildren(QLabel) if l.isVisible()]
  print('cards', cardinfo(w), '| home labels', lab, '| tree rows', p.tree.model().rowCount(), '| pid stale', comm.projectID==old, 'in DB', db('select count(*) from main where id=?',(old,)))
  shot(w,'mainwindow_after_delete2'); msg(store)
  print('add child visible', p.btnAddSubfolder.isVisible()); menu(p.btnMore.menu(),'Scan project'); wait(ms=1500); print('scan', store); store.clear()
  # new sample from the Samples tab
  bar=w.body.tabWidget.tabBar(); T=w.body.tabWidget
  i=[T.tabText(i) for i in range(T.count())].index('Samples'); click(bar,bar.tabRect(i).center()); settle(); t=T.currentWidget()
  from pasta_eln.ui.form.form import Form
  def h(f):
    e=[e for e in f.findChildren(QLineEdit) if e.isVisibleTo(f)][0]; e.clear(); QTest.keyClicks(e,'S1'); 
    print('project combo', f.projectComboBox.currentText() if hasattr(f,'projectComboBox') else '?'); click(f.saveBtn)
  on_modal(h,Form); click(t.newEntryButton); wait(ms=1500); print('new sample', db("select m.name, b.stack from main m left join branches b on b.id=m.id where m.name='S1'"), store)
  print('rows', len(t.data), list(t.data['name']) if len(t.data) else '')
  finish(comm,w)
if __name__=='__main__': main()
