from common import *
def msgok(rec): 
  def h(m): rec.append([l.text() for l in m.findChildren(QLabel) if l.text()]+([m.text()] if isinstance(m,QMessageBox) else [])); m.accept() 
  return h
from pasta_eln.ui.message_dialog import MessageDialog
def switch(comm,w):
  "edit, switch type, cancel"
  def h(d):
    sel(d,'sample'); t=tab(d,'default'); cell(t,row(t,'chemistry'),2,'mol'); sel(d,'device'); print('after switch',schema('sample')[2])
    t=tab(d,'default'); cell(t,row(t,'vendor'),2,'eur'); sel(d,'sample'); print('back',dump(tab(d,'default'))[2]); sel(d,'device'); t=tab(d,'default'); cell(t,row(t,'vendor'),2,'usd'); btn(d,'Cancel').click()
  opened(w,h); print('cancel',schema('sample')[2],schema('device')[3], comm.dataHierarchyNodes['device'][3])
def invalid(comm,w):
  "Save with duplicate name, then switch with duplicate name"
  rec=[]
  def h(d):
    sel(d,'sample'); t=tab(d,'default'); cell(t,row(t,'chemistry'),2,'mol'); cell(t,t.rowCount()-1,0,'tags'); on_modal(msgok(rec),MessageDialog); btn(d,'Save').click(); settle(); print('dialog open after invalid Save:',d.isVisible())
    if d.isVisible(): btn(d,'Cancel').click()
  opened(w,h); print(rec,schema('sample')[2:])
  def h(d):
    sel(d,'sample'); t=tab(d,'default'); cell(t,row(t,'chemistry'),2,'mol'); cell(t,t.rowCount()-1,0,'user'); on_modal(msgok(rec),MessageDialog); sel(d,'device'); print('now',d.selectDocType.currentData(),d.docType); btn(d,'Cancel').click()
  opened(w,h); print(rec,schema('sample')[2:])
def edittype(comm,w):
  def h(d):
    sel(d,'sample'); t=tab(d,'default'); cell(t,row(t,'chemistry'),2,'mol')
    def e(q):
      print('fields',q.row1.text(),q.row1.isEnabled(),q.row2.text(),q.comboIcon.currentText(),q.row4.text()); q.row2.selectAll(); QTest.keyClicks(q.row2,'Probes'); q.comboIcon.setCurrentIndex(5); ic=q.comboIcon.currentText(); print('icon',ic)
      q.row4.selectAll(); QTest.keyClicks(q.row4,'m'); print('m taken by measurement ->',repr(q.row4.text())); q.row4.selectAll(); QTest.keyClicks(q.row4,'t'); print('t ->',repr(q.row4.text())); q.row4.selectAll(); QTest.keyClicks(q.row4,'p'); print(repr(q.row4.text())); shot(q,'editors_typeedit'); btn(q,'Save').click()
    on_modal(e,DocTypeEditor); click(btn(d,tip='Edit item type')); settle(); print('combo label right after:',d.selectDocType.currentText()); print(types()[3])
    btn(d,'Save').click()
  opened(w,h); settle(); print(types()[3],schema('sample')[2]); print('comm',comm.docTypesTitles['sample']); print('menu',[(a.text(),a.shortcut().toString()) for a in w.findChildren(QAction) if 'rob' in a.text() or 'ampl' in a.text()])
  def h(d): print([d.selectDocType.itemText(i) for i in range(d.selectDocType.count())]); btn(d,'Cancel').click()
  opened(w,h)
def editcancel(comm,w):
  a=types()
  def h(d):
    sel(d,'sample')
    def e(q): q.row2.setText('Zzz'); q.row4.setText(''); btn(q,'Cancel').click()
    on_modal(e,DocTypeEditor); click(btn(d,tip='Edit item type')); btn(d,'Cancel').click()
  opened(w,h); print('unchanged',a==types())
def emptyshort(comm,w):
  "duplicate label rejected; clear shortcut and icon"
  rec=[]
  def h(d):
    sel(d,'sample')
    def e(q):
      on_modal(msgok(rec),MessageDialog); q.row2.setText('Devices'); btn(q,'Save').click(); print(q.isVisible(),rec); q.row2.setText('Samples'); q.row4.selectAll(); QTest.keyClick(q.row4,Qt.Key_Delete); q.comboIcon.setCurrentIndex(0); print('clear label',repr(q.row2.text())); q.activateWindow(); q.row2.setFocus(); wait(ms=200); print('active',q.isActiveWindow()); QTest.keyClick(q.row2,Qt.Key_Return,Qt.ControlModifier); wait(ms=200); print('ctrl return closed',not q.isVisible()); q.isVisible() and btn(q,'Save').click()
    on_modal(e,DocTypeEditor); click(btn(d,tip='Edit item type')); btn(d,'Cancel').click()
  opened(w,h); print(types()[3])
def x0(comm,w):
  def h(d):
    sel(d,'x0'); print('del enabled',btn(d,tip='Remove item type').isEnabled())
    def e(q): print(q.comboIcon.isEnabled(),q.row4.isEnabled()); q.row2.setText('Vorhaben'); btn(q,'Save').click()
    on_modal(e,DocTypeEditor); click(btn(d,tip='Edit item type')); btn(d,'Save').click()
  opened(w,h); print(types()[0],schema('x0'))
def new(comm,w):
  def h(d):
    sel(d,'sample'); t=tab(d,'default'); cell(t,row(t,'chemistry'),2,'mol')
    def e(q):
      QTest.keyClicks(q.row1,'Alloy'); print('typed Alloy ->',q.row1.text()); q.row1.clear(); QTest.keyClicks(q.row1,'alloy'); QTest.keyClicks(q.row2,'Alloys'); q.comboIcon.setCurrentIndex(3); QTest.keyClicks(q.row4,'a'); btn(q,'Save').click()
    on_modal(e,DocTypeEditor); click(btn(d,tip='New item type')); settle(); print('selected',d.selectDocType.currentText(),dump(tab(d,'default'))); t=tab(d,'default'); cell(t,t.rowCount()-1,0,'grade'); btn(d,'Save').click()
  opened(w,h); settle(); print(types()[-1],schema('alloy'),'edit kept:',schema('sample')[2]); print([a.text() for a in w.findChildren(QAction) if 'lloy' in a.text()])
  close_app(comm,w); comm2,w2=open_app(); print('restart',comm2.docTypesTitles.get('alloy'),[x['name'] for x in comm2.dataHierarchyNodes['alloy']]); comm2.shutdownBackendThread()
def newshort(comm,w):
  "new type: used shortcut, short names, uppercase"
  def h(d):
    def e(q):
      QTest.keyClicks(q.row1,'ab'); QTest.keyClicks(q.row2,'Abs'); QTest.keyClicks(q.row4,'m'); print('name',q.row1.text(),'acceptable',q.row1.hasAcceptableInput(),'shortcut used by Measurements accepted:',repr(q.row4.text()),'known shortcuts',q.shortcuts); btn(q,'Save').click()
    on_modal(e,DocTypeEditor); click(btn(d,tip='New item type')); settle(); btn(d,'Save').click()
  opened(w,h); print([t for t in types() if t[3]=='m' or t[0]=='ab'])
def newcancel(comm,w):
  a=types()
  def h(d):
    def e(q): QTest.keyClicks(q.row1,'alloy'); QTest.keyClicks(q.row2,'Alloys'); btn(q,'Cancel').click()
    on_modal(e,DocTypeEditor); click(btn(d,tip='New item type')); btn(d,'Cancel').click()
  opened(w,h); print('unchanged',a==types())
def newlink(comm,w):
  "create type and link to it from another in the same session; and edit it again"
  def h(d):
    def e(q): QTest.keyClicks(q.row1,'alloy'); QTest.keyClicks(q.row2,'Alloys'); QTest.keyClicks(q.row4,'a'); btn(q,'Save').click()
    on_modal(e,DocTypeEditor); click(btn(d,tip='New item type')); settle()
    def e(q): print('edit new type shows:',q.row1.text(),'|',q.row2.text(),'|',q.row4.text(),'|enabled',q.row1.isEnabled()); btn(q,'Cancel').click()
    on_modal(e,DocTypeEditor); click(btn(d,tip='Edit item type')); settle()
    sel(d,'sample'); t=tab(d,'default'); cell(t,row(t,'chemistry'),4,'Alloys'); print(dump(t)[2]); btn(d,'Save').click(); settle(); print('still open after Save:',d.isVisible())
    if d.isVisible(): btn(d,'Cancel').click()
  opened(w,h); print(schema('sample')[2])
def deltype(comm,w):
  n=db('select count(*) from main')
  def h(d):
    sel(d,'sample'); answer(QMessageBox.No); click(btn(d,tip='Remove item type')); print('no',d.selectDocType.currentData()); answer(); click(btn(d,tip='Remove item type')); settle(); print('now',d.selectDocType.currentData(),d.docType,tabs(d)); btn(d,'Cancel').click()
  opened(w,h); print([t[0] for t in types()],schema('sample'),n,db('select count(*) from main'),comm.docTypesTitles.keys())
  def h(d): sel(d,'measurement'); print(dump(tab(d,'default'))); btn(d,'Save').click(); settle(); print('open after Save',d.isVisible()); d.isVisible() and btn(d,'Cancel').click()
  opened(w,h); print(schema('measurement'))
def delparent(comm,w):
  def h(d): sel(d,'workflow'); answer(); click(btn(d,tip='Remove item type')); settle(); sel(d,'workflow/procedure'); print(names(tab(d,'default'))); btn(d,'Save').click()
  opened(w,h); print([t[0] for t in types()],schema('workflow/procedure'))
def closex(comm,w):
  "delete a type, close by window x / Escape"
  def h(d): sel(d,'device'); answer(); click(btn(d,tip='Remove item type')); settle(); d.close()
  opened(w,h); print('db',[t[0] for t in types()]); print('gui',list(comm.docTypesTitles)); print([a.text() for a in w.findChildren(QAction) if 'evice' in a.text()])
def enter(comm,w):
  "plain Enter in the label field"
  def h(d):
    sel(d,'sample')
    def e(q): q.activateWindow(); q.row2.setFocus(); q.row2.selectAll(); QTest.keyClicks(q.row2,'Probes'); QTest.keyClick(q.row2,Qt.Key_Return); wait(ms=200); print('visible',q.isVisible(),'result',q.result()); q.isVisible() and btn(q,'Cancel').click()
    on_modal(e,DocTypeEditor); click(btn(d,tip='Edit item type')); btn(d,'Cancel').click()
  opened(w,h); print(types()[3])
def icon(comm,w):
  "change only the label of Devices, whose default icon is ri.scales-2-line"
  def h(d):
    sel(d,'device')
    def e(q): print('icon box shows',repr(q.comboIcon.currentText()),'db',[t for t in types() if t[0]=='device']); q.row2.setText('Machines'); btn(q,'Save').click()
    on_modal(e,DocTypeEditor); click(btn(d,tip='Edit item type')); btn(d,'Cancel').click()
  opened(w,h); print([t for t in types() if t[0]=='device'])
def unknown(comm,w):
  "delete sample, then edit measurement and switch away"
  def h(d): sel(d,'sample'); answer(); click(btn(d,tip='Remove item type')); settle(); btn(d,'Save').click()
  opened(w,h)
  def h(d): sel(d,'measurement'); t=tab(d,'default'); cell(t,row(t,'comment'),2,'uu'); sel(d,'device'); print('combo',d.selectDocType.currentText(),'editing',d.docType,names(d.tabW.widget(0))); btn(d,'Cancel').click()
  opened(w,h); print(schema('measurement'))
if __name__=='__main__': run(globals())
