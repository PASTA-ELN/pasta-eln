from common import *
def newgroup(comm,w):
  "unsaved cell edit, then + tab"
  def h(d):
    sel(d,'sample'); t=tab(d,'default'); cell(t,row(t,'chemistry'),2,'mol'); cell(t,t.rowCount()-1,0,'extra')
    print('before',names(t)); inp('optics'); clicktab(d,'+'); print(tabs(d)); t=tab(d,'default'); print('after',names(t),dump(t)[2]); btn(d,'Save').click()
  opened(w,h); print(schema('sample'))
def newgroupcancel(comm,w):
  def h(d):
    sel(d,'sample'); inp('optics',ok=False); clicktab(d,'+'); print(tabs(d),'current',d.tabW.currentIndex()); shot(d,'editors_pluscancel'); btn(d,'Save').click()
  opened(w,h); print(schema('sample'))
def dupgroup(comm,w):
  "new group with an existing name"
  def h(d):
    sel(d,'sample'); inp('geometry'); clicktab(d,'+'); print(tabs(d)); print(dump(tab(d,'geometry'))); btn(d,'Save').click()
  opened(w,h); print(schema('sample'))
def defaultgroup(comm,w):
  def h(d):
    sel(d,'sample'); inp('default'); clicktab(d,'+'); print(tabs(d)); btn(d,'Save').click()
  opened(w,h); print(schema('sample'))
def rename(comm,w):
  def h(d):
    sel(d,'sample'); inp('size'); dbltab(d,'geometry'); print(tabs(d)); btn(d,'Save').click()
  opened(w,h); print(schema('sample'), db("select * from definitions where key like 'size.%' or key like 'geometry.%'"))
def renamecancel(comm,w):
  def h(d):
    sel(d,'sample'); inp('size',ok=False); dbltab(d,'geometry'); print(tabs(d)); dbltab(d,'default'); print(tabs(d)); btn(d,'Save').click()
  opened(w,h); print(schema('sample'))
def renamedup(comm,w):
  def h(d):
    sel(d,'sample'); inp('optics'); clicktab(d,'+'); inp('geometry'); dbltab(d,'optics'); print(tabs(d)); btn(d,'Save').click()
  opened(w,h); print('saved',schema('sample'))
  def h(d):
    sel(d,'sample'); print(tabs(d)); print(dump(tab(d,'geometry'))); btn(d,'Save').click()
  opened(w,h); print('reopened+saved',schema('sample'))
def delgroup(comm,w):
  "delete first of two groups, unsaved edits elsewhere survive, No keeps; second x still right"
  def h(d):
    sel(d,'sample'); inp('optics'); clicktab(d,'+'); t=tab(d,'default'); cell(t,row(t,'chemistry'),2,'mol')
    answer(QMessageBox.No); click(closetab(d,'geometry')); print('no',tabs(d))
    answer(); click(closetab(d,'geometry')); settle(); print('yes',tabs(d),dump(tab(d,'default'))[2])
    answer(); click(closetab(d,'optics')); settle(); print(tabs(d)); btn(d,'Cancel').click()
  opened(w,h); print(schema('sample'))
def delgroupdup(comm,w):
  "delete group while default has a duplicated name"
  def h(d):
    sel(d,'sample'); t=tab(d,'default'); cell(t,t.rowCount()-1,0,'tags'); on_modal(lambda m:None,QMessageBox) if 0 else None
    answer(); 
    def ok(m): print('MSG',type(m).__name__,[l.text() for l in m.findChildren(QLabel)]); m.accept()
    click_later=closetab(d,'geometry')
    def two(m):
      m.button(QMessageBox.Yes).click()
    QTimer.singleShot(1500,lambda:on_modal(ok)); click(click_later); settle(); print(tabs(d),names(tab(d,'default'))); btn(d,'Cancel').click()
  opened(w,h); print(schema('sample'))
if __name__=='__main__': run(globals())
