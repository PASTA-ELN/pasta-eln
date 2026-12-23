from common import *
from types_ import msgok
def sub(comm,w):
  "create sample/thin; inherited rows and group; x hidden; trash; rename; add to parent"
  def h(d):
    def e(q): QTest.keyClicks(q.row1,'sample/thin'); QTest.keyClicks(q.row2,'Thin samples'); btn(q,'Save').click()
    on_modal(e,DocTypeEditor); click(btn(d,tip='New item type')); settle(); t=tab(d,'default'); print(names(t),tabs(d),'x:',closetab(d,'geometry')); print('db',schema('sample/thin'))
    cc(t,row(t,'chemistry'),7); print('trash inherited',names(t)); t=tab(d,'geometry'); cc(t,row(t,'width'),7); print(names(t))
    inp('own'); clicktab(d,'+'); print('own group x:',closetab(d,'own') is not None,tabs(d)); answer(); click(closetab(d,'own')); settle(); print(tabs(d))
    inp('size'); dbltab(d,'geometry'); print('rename inherited group',tabs(d)); t=tab(d,'default'); cell(t,row(t,'chemistry'),0,'chemx'); btn(d,'Save').click()
  opened(w,h); print('sub',schema('sample/thin'))
  def h(d):
    sel(d,'sample'); t=tab(d,'default'); cell(t,t.rowCount()-1,0,'density'); cc(t,row(t,'chemistry'),7); btn(d,'Save').click()
  opened(w,h); print('parent',schema('sample')); print('sub',schema('sample/thin')); print('inmem==db',[x['name'] for x in comm.dataHierarchyNodes['sample/thin']])
def subgroup(comm,w):
  "remove group from the parent: what happens in subtypes; move up in child persists"
  def h(d):
    sel(d,'workflow'); inp('extra'); clicktab(d,'+'); sel(d,'workflow/procedure'); print(tabs(d),'x:',closetab(d,'extra')); t=tab(d,'default'); cc(t,row(t,'content'),6); print(names(t)); sel(d,'workflow'); answer(); click(closetab(d,'extra')); settle(); print(tabs(d)); btn(d,'Save').click()
  opened(w,h); print(schema('workflow')); print(schema('workflow/procedure'))
def desc(comm,w):
  "definition shared by two groups/types: description empties/edits"
  def h(d):
    sel(d,'sample'); t=tab(d,'geometry'); cell(t,row(t,'height'),1,''); cell(t,row(t,'height'),2,'cm'); t=tab(d,'default'); cell(t,t.rowCount()-1,1,'orphan text'); cell(t,t.rowCount()-1,2,'u'); print(dump(t)[-1]); btn(d,'Save').click()
  opened(w,h); print(db("select * from definitions where key='geometry.height'"),schema('sample'))
def bigname(comm,w):
  def h(d):
    sel(d,'sample'); t=tab(d,'default'); cell(t,t.rowCount()-1,0,'Bad Name_1'); print(names(t)); cell(t,row(t,'chemistry'),0,'x'); print(names(t)); btn(d,'Save').click()
  opened(w,h); print(schema('sample'))
def enterkey(comm,w):
  "Return pressed in the table without editor"
  def h(d):
    sel(d,'sample'); d.activateWindow(); t=tab(d,'default'); t.setFocus(); t.setCurrentCell(2,6); QTest.keyClick(t,Qt.Key_Return); wait(ms=300); print('still open',d.isVisible(), d.result()); d.isVisible() and btn(d,'Cancel').click()
  opened(w,h)
def listcols(comm,w):
  "single visit of the two list columns: tab key navigation"
  def h(d):
    sel(d,'measurement'); d.activateWindow(); t=tab(d,'default'); r=row(t,'sample'); e=cell(t,r,2,'u',key=Qt.Key_Tab); wait(ms=200); print('after tab from unit',dump(t)[r]); 
    for i in range(3):
      f=QApplication.focusWidget(); print(type(f).__name__); QTest.keyClick(f,Qt.Key_Tab); wait(ms=200)
    print(dump(t)[r]); btn(d,'Save').click()
  opened(w,h); print(schema('measurement'))
if __name__=='__main__': run(globals())
