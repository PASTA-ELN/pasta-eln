from tlib import *
from pasta_eln.ui.table.table_header import TableHeader
from pasta_eln.ui.form.form import Form
def main():
  comm,w,pid,t=go(True,'sample')
  V=lambda dt: db("SELECT view FROM docTypes WHERE docType=?",(dt,))[0][0]
  L=lambda l:[l.item(i).text() for i in range(l.count())]
  pick=lambda l,x: click(l.viewport(), l.visualItemRect(next(l.item(i) for i in range(l.count()) if l.item(i).text()==x)).center())
  H=lambda t: [t.table.model().headerData(i,Qt.Horizontal) for i in range(t.table.model().columnCount())]
  t=tab(w,'device'); c=t.subTypeCombo; print('combo',[c.itemText(i) for i in range(c.count())],c.isVisible(),names(t))
  c.setFocus(); QTest.keyClick(c,Qt.Key_Down); settle(); print(t.docType,c.currentText(),names(t),H(t)); shot(w,'table_subtype')
  def e(d): print('title sel',L(d.selectedList)); pick(d.availableList,'content'); btn(d,'Add →').click(); btn(d,'Save').click()
  on_modal(e,TableHeader); menu(t.moreMenu,'Select list columns'); settle(); print('ext',V('device/extension'),'| dev',V('device'),H(t),t.docType,c.currentText())
  def new(d): QTest.keyClicks(d.key_0,'ext2'); btn(d,'Save').click()
  on_modal(new,Form); click(t.newEntryButton); settle(); print('new sub',db("SELECT name,type FROM main WHERE type LIKE 'device%'"),names(t),t.docType)
  t=tab(w,'sample'); t=tab(w,'device'); print('back',t.docType,t.subTypeCombo.currentText(),names(t))
  c.setFocus(); QTest.keyClick(c,Qt.Key_Up); settle(); print(t.docType,names(t))
  # group edit across subtypes: keep types
  select(t,*names(t))
  def ge(d): d.textEdit_comment.setPlainText('G2'); btn(d,'Save').click()
  on_modal(ge,Form); menu(t.actionMenu,'Edit group'); settle(); print(db("SELECT name,type,comment FROM main WHERE type LIKE 'device%'"), db("SELECT id,key,value FROM properties WHERE id LIKE 'd-%'"))
  w1=tab(w,'workflow'); c=w1.subTypeCombo; print([c.itemText(i) for i in range(c.count())],names(w1))
  for i in range(4): c.setCurrentIndex(i); settle(); print(w1.docType,names(w1),w1.changeColumnsAction.isVisible())
  # property with empty group in column dialog: chemistry already there
  t=tab(w,'sample')
  def dup(d): d.propertyGroup.setCurrentIndex(0); d.propertyName.setFocus(); QTest.keyClick(d.propertyName,Qt.Key_F4); d.propertyName.showPopup(); wait(ms=100); QTest.keyClick(d.propertyName.view(),Qt.Key_Return); wait(ms=100); print('dup',repr(d.propertyGroup.currentText()),L(d.selectedList)); shot(d,'table_dupcol'); btn(d,'Save').click()
  on_modal(dup,TableHeader); menu(t.moreMenu,'Select list columns'); settle(); print(V('sample'),H(t),names(t)); n=len(ERRORS)
  t=tab(w,'device'); t=tab(w,'sample'); print('after switch',names(t),H(t)); 
  t.table.model(); addSamples(comm,pid,[('zulu','5')]); t.refresh(); settle(); print('zulu visible',names(t)); shot(w,'table_dupcol2')
  finish(comm,w)
if __name__=='__main__': main()
