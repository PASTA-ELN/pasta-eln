from tlib import *
from PySide6.QtGui import QStandardItemModel,QStandardItem
from PySide6.QtWidgets import QTableView
from pasta_eln.ui.form.form import Form
from pasta_eln.ui.workplan_creator.workplan_creator_dialog import WorkplanCreatorDialog
def main():
  comm,w,pid,t=go()
  from pasta_eln.ui.icon_button_delegate import IconButtonDelegate
  m=QStandardItemModel(3,2); hits=[]
  for r in range(3): m.setItem(r,1,QStandardItem('secret'))
  v=QTableView(); v.setModel(m); D=IconButtonDelegate('fa5s.trash',lambda i:i.row()!=1,lambda mm,i:hits.append(i.row())); v.setItemDelegateForColumn(1,D); v.resize(300,200); v.show(); settle(); shot(v,'table_delegate')
  for r in range(3): click_cell(v,m.index(r,1))
  print('left',hits); hits.clear(); click(v.viewport(),v.visualRect(m.index(0,1)).center(),Qt.RightButton); print('right click',hits); hits.clear()
  QTest.mousePress(v.viewport(),Qt.LeftButton,Qt.NoModifier,v.visualRect(m.index(0,1)).center()); QTest.mouseRelease(v.viewport(),Qt.LeftButton,Qt.NoModifier,v.visualRect(m.index(2,1)).center()); print('press 0 release 2',hits); v.close()
  # gallery: filter, double click, workplan
  t=tab(w,'measurement'); menu(t.viewMenu,'Gallery'); settle(); menu(t.viewMenu,'Add filter'); QTest.keyClicks(t.filterRows[0].text,'csv'); settle(); g=t.gallery; print('gallery filter',[g.item(i).text() for i in range(g.count())],[not g.item(i).icon().isNull() for i in range(g.count())]); click(t.filterRows[0].removeButton); settle(); print(g.count())
  def ed(d): d.textEdit_comment.setPlainText('GAL'); btn(d,'Save').click()
  p=g.visualItemRect(g.item(1)).center(); on_modal(ed,Form,8); QTest.mouseClick(g.viewport(),Qt.LeftButton,Qt.NoModifier,p); QTest.mouseDClick(g.viewport(),Qt.LeftButton,Qt.NoModifier,p); settle(); print('gallery dbl on',g.item(1).text(),db("SELECT name FROM main WHERE comment='GAL'"),g.isVisible())
  click(g.viewport(),g.visualItemRect(g.item(0)).center()); menu(t.actionMenu,'Hide/show'); settle(); print(db("SELECT name,show FROM main JOIN branches USING(id) WHERE type LIKE 'measurement%'")); menu(t.viewMenu,'hidden items'); settle(); print('gallery w/o hidden',[g.item(i).text() for i in range(g.count())])
  t=tab(w,'workflow'); t.subTypeCombo.setCurrentText('Workplans'); settle(); print(t.docType)
  on_modal(lambda d:(print('dialog',type(d).__name__,d.windowTitle()),d.reject()),QDialog); click(t.newEntryButton); settle(); print(names(t))
  # group edit: project change
  t=tab(w,'sample'); addSamples(comm,'',[]) 
  from pasta_eln.backend_worker.worker import Task
  comm.uiRequestTask.emit(Task.ADD_DOC,{'hierStack':[],'docType':'x0','doc':{'type':['x0'],'name':'Second','tags':[],'comment':''}}); settle(); menu(t.viewMenu,'hidden items'); settle()
  def ge(d):
    from PySide6.QtWidgets import QMenu
    next(a for m in d.findChildren(QMenu) for a in m.actions() if 'advanced' in a.text()).trigger(); print('projects',[d.projectComboBox.itemText(i) for i in range(d.projectComboBox.count())]); d.projectComboBox.setCurrentText('Second'); d.textEdit_comment.setPlainText('moved'); print('chosen',d.projectComboBox.currentText()); btn(d,'Save').click()
  sortBy(t,'name',2); select(t,'bravo','delta'); on_modal(ge,Form); menu(t.actionMenu,'Edit group'); settle(); P=dict(db("SELECT id,name FROM main WHERE type='x0'")); print([(n,P[s.split('/')[0]]) for n,s in db("SELECT name,stack FROM main JOIN branches USING(id) WHERE type='sample'")],'list',names(t),db("SELECT name FROM main WHERE comment='moved'"))
  def se(d):
    from PySide6.QtWidgets import QMenu
    next(a for m in d.findChildren(QMenu) for a in m.actions() if 'advanced' in a.text()).trigger(); d.projectComboBox.setCurrentText('Second'); btn(d,'Save').click()
  select(t,'delta'); on_modal(se,Form); menu(t.actionMenu,'Edit sequentially'); settle(); print('single edit control',[(n,P[s.split('/')[0]]) for n,s in db("SELECT name,stack FROM main JOIN branches USING(id) WHERE name='delta'")])
  finish(comm,w)
if __name__=='__main__': main()
