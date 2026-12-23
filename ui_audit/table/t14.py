from tlib import *
from pasta_eln.ui.form.form import Form
from pasta_eln.ui.table.table_header import TableHeader
def main():
  comm,w,pid,t=go()
  sortBy(t,'name',1); bid=db("SELECT id FROM main WHERE name='delta'")[0][0]
  comm.changeTable.emit('sample','',bid); settle(); print('sorted, asked for delta:',names(t),'selected',selrows(t),'checked',checked(t),t.detailsDocID==bid)
  # keyboard: ctrl+A, shift-range, space
  QTest.keyClick(t.table,Qt.Key_A,Qt.ControlModifier); settle(); print('ctrl A',checked(t))
  select(t,'alpha'); QTest.mouseClick(t.table.viewport(),Qt.LeftButton,Qt.ShiftModifier,t.table.visualRect(cell(t,'charlie')).center()); print('shift',checked(t))
  # sort header kept when switching to subtype with other columns / column change
  sortBy(t,'comment',1); h=t.table.horizontalHeader(); print('sorted by comment',h.sortIndicatorSection())
  def e(d):
    click(d.selectedList.viewport(),d.selectedList.visualItemRect(d.selectedList.item(3)).center()); print('moving',d.selectedList.item(3).text()); btn(d,'Move up').click(); btn(d,'Move up').click(); btn(d,'Save').click()
  on_modal(e,TableHeader); menu(t.moreMenu,'Select list columns'); settle(); m=t.table.model(); print('after moving column sorted by',m.headerData(h.sortIndicatorSection(),Qt.Horizontal),names(t))
  # columns movable by drag
  vp=h.viewport(); x0=h.sectionViewportPosition(4)+h.sectionSize(4)//2; x1=h.sectionViewportPosition(1)+5
  QTest.mousePress(vp,Qt.LeftButton,Qt.NoModifier,QPoint(x0,8)); 
  for x in range(x0,x1,-15): QTest.mouseMove(vp,QPoint(x,8)); wait(ms=5)
  QTest.mouseRelease(vp,Qt.LeftButton,Qt.NoModifier,QPoint(x1,8)); settle(); vis=lambda:[t.table.model().headerData(h.logicalIndex(i),Qt.Horizontal) for i in range(h.count())]; print('dragged',vis()); t.refresh(); settle(); print('after refresh',vis())
  # move down/up twice, at ends; add twice; nothing selected
  def g(d):
    a=list(d.selected)
    for b in ('Add →','← Remove','Move up','Move down'): btn(d,b).click()
    print('no selection no change',a==d.selected); d.selectedList.setCurrentRow(0); btn(d,'Move up').click(); d.selectedList.setCurrentRow(len(a)-1); btn(d,'Move down').click(); print(a==d.selected)
    QTest.keyClick(d,Qt.Key_Escape)
  on_modal(g,TableHeader); menu(t.moreMenu,'Select list columns'); settle()
  # group edit: change project + item type + tags
  def ge(d):
    from PySide6.QtWidgets import QMenu
    next(a for m in d.findChildren(QMenu) for a in m.actions() if 'advanced' in a.text()).trigger()
    print([d.projectComboBox.itemText(i) for i in range(d.projectComboBox.count())],[d.docTypeComboBox.itemText(i) for i in range(d.docTypeComboBox.count())])
    d.docTypeComboBox.setCurrentText('Devices'); d.gradeChoices.setCurrentIndex(3); btn(d,'Save').click()
  select(t,'bravo','delta'); on_modal(ge,Form); menu(t.actionMenu,'Edit group'); settle(); print(db("SELECT name,type,(SELECT group_concat(tag) FROM tags WHERE tags.id=main.id) FROM main WHERE type LIKE 's%' OR type LIKE 'd%'"),names(t))
  # details closed if item removed
  finish(comm,w)
if __name__=='__main__': main()
