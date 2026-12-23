from tlib import *
from pasta_eln.ui.table.table_header import TableHeader
def main():
  comm,w,pid,t=go()
  V=lambda dt='sample': db("SELECT view FROM docTypes WHERE docType=?",(dt,))[0][0]
  L=lambda l:[l.item(i).text() for i in range(l.count())]
  pick=lambda l,x: click(l.viewport(), l.visualItemRect(next(l.item(i) for i in range(l.count()) if l.item(i).text()==x)).center())
  H=lambda t: [t.table.model().headerData(i,Qt.Horizontal) for i in range(t.table.model().columnCount())]
  print(V(),H(t))
  def c(d): pick(d.availableList,'user'); btn(d,'Add →').click(); btn(d,'Cancel').click()
  on_modal(c,TableHeader); menu(t.moreMenu,'Select list columns'); settle(); print('cancel',V())
  def e(d):
    print('avail',L(d.availableList),'sel',L(d.selectedList)); shot(d,'table_columns')
    for x in ('user','dateCreated','content','image','location','dateModified'): pick(d.availableList,x); btn(d,'Add →').click()
    pick(d.selectedList,'comment'); btn(d,'← Remove').click(); pick(d.selectedList,'name'); btn(d,'← Remove').click(); print(L(d.selectedList))
    pick(d.selectedList,'chemistry'); btn(d,'Move up').click(); btn(d,'Move up').click(); btn(d,'Move up').click(); print(L(d.selectedList))
    pick(d.selectedList,'tags'); btn(d,'Move down').click(); print(L(d.selectedList))
    print('groups',[d.propertyGroup.itemText(i) for i in range(d.propertyGroup.count())],[d.propertyName.itemText(i) for i in range(d.propertyName.count())])
    d.propertyGroup.setCurrentText('geometry'); print([d.propertyName.itemText(i) for i in range(d.propertyName.count())]); d.propertyName.setCurrentIndex(1); d.propertyName.setFocus(); d.propertyName.showPopup(); wait(ms=100); QTest.keyClick(d.propertyName.view(),Qt.Key_Return); wait(ms=100); print(L(d.selectedList))
    btn(d,'Save').click()
  on_modal(e,TableHeader); menu(t.moreMenu,'Select list columns'); settle(); print(V()); print(H(t)); print([t.table.model().index(0,i).data() for i in range(t.table.model().columnCount())]); shot(w,'table_cols_after')
  close_app(comm,w); comm,w=open_app(); openProject(comm); t=tab(w,'sample'); print('restart',H(t))
  # filter column list after column change
  menu(t.viewMenu,'Add filter')
  def f(d): pick(d.selectedList,'geometry.width'); btn(d,'← Remove').click(); pick(d.availableList,'comment'); btn(d,'Add →').click(); btn(d,'Save').click()
  on_modal(f,TableHeader); menu(t.moreMenu,'Select list columns'); settle(); print(H(t)); print('filter cols',[t.filterRows[0].column.itemText(i) for i in range(t.filterRows[0].column.count())])
  # hidden for tags and -
  for x in ('_tags_','-'): print(x,tab(w,x).changeColumnsAction.isVisible())
  # hidden default: subtype
  finish(comm,w)
if __name__=='__main__': main()
