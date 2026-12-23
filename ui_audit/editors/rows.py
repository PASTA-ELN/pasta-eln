from common import *
def delegates(comm,w):
  def h(d):
    sel(d,'sample'); t=tab(d,'default'); print('names',names(t))
    r=row(t,'chemistry')
    cell(t,r,1,'New chem description'); cell(t,r,2,'mol'); cc(t,r,3)
    cell(t,r,4,'Devices'); print(dump(t)[r])
    r=row(t,'qrCodes'); cell(t,r,5,'a,b,c'); print(dump(t)[r])
    n=t.rowCount(); cell(t,n-1,0,'newfield'); print('rows',n,'->',t.rowCount(),names(t))
    cell(t,row(t,'newfield'),1,'my new field'); cell(t,t.rowCount()-1,0,'second')
    print('edit fixed name ->', cell(t,row(t,'tags'),0,'xx'), names(t))
    shot(d,'editors_delegates'); btn(d,'Save').click()
  opened(w,h); print(schema('sample')); print(db("select * from definitions where key in ('.chemistry','.newfield')"))
  def h2(d):
    sel(d,'sample'); t=tab(d,'default'); cc(t,row(t,'chemistry'),3); cell(t,row(t,'chemistry'),4,''); cell(t,row(t,'chemistry'),0,'chem2'); btn(d,'Save').click()
  opened(w,h2); print('toggled back',schema('sample'))
def esc(comm,w):
  def h(d):
    sel(d,'measurement'); t=tab(d,'default'); r=row(t,'sample'); cell(t,r,5,'zz',key=Qt.Key_Escape); print('esc in free list, had item list:',dump(t)[r])
    btn(d,'Save').click()
  opened(w,h); print(schema('measurement'))
  def h(d):
    sel(d,'x0'); t=tab(d,'default'); r=row(t,'status'); cell(t,r,4,None,key=Qt.Key_Escape); print('esc in item list, had free list:',dump(t)[r]); btn(d,'Save').click()
  opened(w,h); print(schema('x0'))
def move(comm,w):
  def h(d):
    sel(d,'sample'); t=tab(d,'geometry'); cc(t,row(t,'length'),6); print(names(t)); cc(t,row(t,'length'),6); print(names(t)); btn(d,'Save').click()
  opened(w,h); print('moved to first',schema('sample'))
def movefirst(comm,w):
  def h(d):
    sel(d,'sample'); t=tab(d,'geometry'); cc(t,0,6); print('after up on first',dump(t)); btn(d,'Save').click()
  opened(w,h); print(schema('sample'))
def movefirstdef(comm,w):
  def h(d):
    sel(d,'sample'); t=tab(d,'default'); cc(t,0,6); print('after up on first',dump(t)); btn(d,'Save').click()
  opened(w,h); print(schema('sample'))
def trash(comm,w):
  def h(d):
    sel(d,'sample'); t=tab(d,'geometry'); cc(t,row(t,'width'),7); print(names(t)); t=tab(d,'default')
    for n in ('name','tags','comment'): cc(t,row(t,n),7)
    cc(t,t.rowCount()-1,7); print(names(t)); btn(d,'Save').click()
  opened(w,h); print(schema('sample'))
  def h(d):
    sel(d,'sample'); t=tab(d,'geometry')
    while t.item(0,0): cc(t,0,7)
    print('all removed',names(t)); btn(d,'Save').click()
  opened(w,h); print(schema('sample'))
def freenocomma(comm,w):
  def h(d):
    sel(d,'sample'); t=tab(d,'default'); cell(t,row(t,'qrCodes'),5,'single'); btn(d,'Save').click()
  opened(w,h); print('1',schema('sample'))
  def h(d):
    sel(d,'sample'); t=tab(d,'default'); print(dump(t)[row(t,'qrCodes')]); cell(t,row(t,'chemistry'),2,'mol'); btn(d,'Save').click(); settle(); print('dialog still visible after Save:',d.isVisible())
    if d.isVisible(): btn(d,'Cancel').click()
  opened(w,h); print('2',schema('sample'))
def openeditor(comm,w):
  "Save clicked while a cell editor is still open"
  def h(d):
    sel(d,'sample'); t=tab(d,'default'); cell(t,row(t,'chemistry'),2,'mol',key=None); click(btn(d,'Save'))
  opened(w,h); print(schema('sample'))
def descblank(comm,w):
  def h(d):
    sel(d,'sample'); t=tab(d,'default'); cell(t,row(t,'chemistry'),0,''); print(dump(t)); btn(d,'Save').click()
  opened(w,h); print(schema('sample'))
if __name__=='__main__': run(globals())
