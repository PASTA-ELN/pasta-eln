"""#67: filters and sorting follow a change of the columns"""
from tlib import *
from pasta_eln.ui.table.table_header import TableHeader
def main():
  comm,w,pid,t=go()
  L=lambda l:[l.item(i).text() for i in range(l.count())]
  pick=lambda l,x: click(l.viewport(), l.visualItemRect(next(l.item(i) for i in range(l.count()) if l.item(i).text()==x)).center())
  def state(tag):
    h=t.table.horizontalHeader(); m=t.table.model()
    print(tag,names(t),'sorted by',repr(m.headerData(h.sortIndicatorSection(),Qt.Horizontal)),'filters',[(f.column.currentText(),f.text.text(),f.column.count()) for f in t.filterRows],t.filterW.isVisible())
  def change(f):
    on_modal(lambda d:(f(d),btn(d,'Save').click()),TableHeader); menu(t.moreMenu,'Select list columns'); settle()
  sortBy(t,'chemistry'); menu(t.viewMenu,'Add filter'); t.filterRows[0].column.setCurrentText('chemistry'); t.filterRows[0].text.setText('>= 10'); settle(); state('start')
  def up(d): pick(d.selectedList,'chemistry'); btn(d,'Move up').click()
  change(up); state('moved')
  def add(d): pick(d.availableList,'user'); btn(d,'Add →').click()
  change(add); state('added')
  def rem(d): pick(d.selectedList,'chemistry'); btn(d,'← Remove').click()
  change(rem); state('removed')
  finish(comm,w)
if __name__=='__main__': main()
