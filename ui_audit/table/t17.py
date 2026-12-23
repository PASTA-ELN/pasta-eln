from tlib import *
from pasta_eln.ui.form.form import Form
from pasta_eln.ui.table.table_header import TableHeader
def main():
  comm,w,pid,t=go()
  # filter keeps working after a column is removed/renamed; subtype switch with sort+filter
  t=tab(w,'device'); sortBy(t,'vendor',2); menu(t.viewMenu,'Add filter'); t.filterRows[0].column.setCurrentText('vendor'); QTest.keyClicks(t.filterRows[0].text,'Company B'); settle(); print(names(t))
  t.subTypeCombo.setCurrentIndex(1); settle(); print(t.docType,names(t),t.filterRows[0].column.currentText()); 
  def e(d):
    click(d.selectedList.viewport(),d.selectedList.visualItemRect(d.selectedList.item(3)).center()); btn(d,'← Remove').click(); btn(d,'Save').click()
  t.subTypeCombo.setCurrentIndex(0); settle(); on_modal(e,TableHeader); menu(t.moreMenu,'Select list columns'); settle(); print('vendor col removed; filter still shown as',t.filterRows[0].column.currentText(),repr(t.filterRows[0].text.text()),names(t))
  # selection survives? paint after add filter / typing
  t=tab(w,'sample'); select(t,'alpha','bravo'); menu(t.viewMenu,'Add filter'); print('add filter: checked',checked(t),selrows(t))
  select(t,'alpha','bravo'); QTest.keyClicks(t.filterRows[0].text,'a'); settle(); print('typing: checked',checked(t),selrows(t))
  # new item from subtype-less with projects none
  # Save&Next in subtype
  t=tab(w,'device'); t.subTypeCombo.setCurrentIndex(1); settle()
  def nx(d): QTest.keyClicks(d.key_0,'nxt1'); btn(d,'Save && Next').click(); settle(); d.key_0.clear(); QTest.keyClicks(d.key_0,'nxt2'); btn(d,'Save').click()
  on_modal(nx,Form); click(t.newEntryButton); settle(); print('save&next in Extensions',db("SELECT name,type FROM main WHERE name LIKE 'nxt%'"),t.docType,t.subTypeCombo.currentText(),names(t))
  finish(comm,w)
if __name__=='__main__': main()
