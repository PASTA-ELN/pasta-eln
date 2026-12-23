from tlib import *
import json
from pasta_eln.ui.form.form import Form
def main():
  comm,w,pid,t=go()
  H=lambda: db("SELECT name,show FROM main JOIN branches USING(id) WHERE type LIKE 'sample%' ORDER BY name")
  cfg=lambda: json.loads((HOME/'.pastaELN.json').read_text())['uiState']['showHiddenListItems']
  L=lambda: [a.text() for a in t.viewMenu.actions()]
  print('init',L(),cfg(),t.showAll)
  sortBy(t,'name'); select(t,'alpha','delta'); menu(t.actionMenu,'Hide/show'); settle(); print(H()); print(names(t),'checked',checked(t))
  menu(t.viewMenu,'hidden items'); settle(); print('toggled',L(),cfg(),names(t))
  t2=tab(w,'device'); print('other tab',[a.text() for a in t2.viewMenu.actions()],'showAll',t2.showAll,'cfg',cfg())
  t=tab(w,'sample'); select(t,'bravo'); menu(t.actionMenu,'Hide/show'); settle(); print('while hidden not shown',names(t),H())
  close_app(comm,w); comm,w=open_app(); openProject(comm); t=tab(w,'sample'); print('restart',L(),names(t))
  menu(t.viewMenu,'hidden items'); settle(); print(L(),cfg(),names(t))
  select(t,'alpha','bravo','delta'); menu(t.actionMenu,'Hide/show'); settle(); print(H())
  # new item
  def new(d): print(d.windowTitle(),d.projectComboBox.currentText()); QTest.keyClicks(d.key_0,'newOne'); btn(d,'Save').click()
  on_modal(new,Form); click(t.newEntryButton); settle(); print('new',names(t),db("SELECT stack,type,path FROM main JOIN branches USING(id) WHERE name='newOne'"))
  def newC(d): QTest.keyClicks(d.key_0,'cancelled'); btn(d,'Cancel').click()
  on_modal(newC,Form); click(t.newEntryButton); settle(); print('cancel new',db("SELECT * FROM main WHERE name='cancelled'"))
  def newN(d): 
    QTest.keyClicks(d.key_0,'nextA'); btn(d,'Save && Next').click(); settle(); d.key_0.clear(); QTest.keyClicks(d.key_0,'nextB'); btn(d,'Save').click()
  on_modal(newN,Form); click(t.newEntryButton); settle(); print('next',names(t),db("SELECT name FROM main WHERE name LIKE 'next%'"))
  # double click with sort
  sortBy(t,'name')
  got=[]
  def ed(d): got.append(d.doc.get('id')); d.textEdit_comment.setPlainText('DBL'); btn(d,'Save').click()
  on_modal(ed,Form); QTest.mouseDClick(t.table.viewport(),Qt.LeftButton,Qt.NoModifier,t.table.visualRect(cell(t,'charlie')).center()); settle()
  print('dbl',names(t),db("SELECT name FROM main WHERE comment='DBL'"))
  det=[]; comm.changeDetails.connect(lambda c: det.append(c.docID)); select(t,'bravo'); settle(); print('single',db("SELECT name FROM main WHERE id=?",(det[-1],)))
  # filter then click
  menu(t.viewMenu,'Add filter'); QTest.keyClicks(t.filterRows[0].text,'l'); settle(); print(names(t)); select(t,'charlie'); settle(); print('single flt',db("SELECT name FROM main WHERE id=?",(det[-1],)))
  finish(comm,w)
if __name__=='__main__': main()
