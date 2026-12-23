from cfg import *
from pathlib import Path
T='Add-on parameters'
def main():
  comm,w=start(); from pasta_eln.addons import updateAddOnList
  # own add-on folder with two add-ons with parameters
  add=TMP/'addons'; shutil.copytree(comm.addOnPath, add)
  (add/'form_auto.py').write_text((add/'form_auto.py').read_text().replace("# description","description"))
  (add/'project_two.py').write_text("description='Two'\nreqParameter={'url':'the url','user':'the user'}\ndef main(comm,c,w,parameter={}):\n  open(%r,'w').write(repr(parameter))\n  return True\n"%str(TMP/'par.txt'))
  (add/'table_bad.py').write_text("description='Bad'\nreqParameter={}\n")
  def h(d,t): 
    FILES.append(str(add)); answer(QMessageBox.No); click(t.row2Button); click(btn(t,'Save'))
  openConf(w,h,'Project group'); print('addOns after change of folder', comm.configuration['projectGroups']['research']['addOns'])
  # context menu of image in form
  from pasta_eln.ui.form.form import Form
  png=db("SELECT id FROM main WHERE name='simple.png'")[0][0]; n=len(ERRORS)
  def f(d):
    d.imageL.parentWidget().customContextMenuRequested.emit(QPoint(5,5)); wait(ms=200); print('form image right click (signal emitted):', newErr(n)); d.reject()
  on_modal(f,Form); comm.formDoc.emit({'id':png}); settle()
  (add/'table_bad.py').write_text("import doesnotexist\n")
  close_app(comm,w); (add/'table_bad.py').write_text("description='Bad'\nreqParameter={}\n")
  print('update list', {k:v for k,v in updateAddOnList('research').items() if k in('form','project','table')})
  (add/'table_bad.py').write_text("import doesnotexist\n"); comm,w=open_app()
  par=lambda: conf().get('addOnParameter')
  def fields(t): return [(n,p,e.text(),e.isVisible()) for _,n,p,e in t.allLineEdits]
  def h(d,t):
    print('groups', [g[2].title() for g in t.allGroupBoxes]); click(btn(t,'Save')); print(' save without scan: closed', not d.isVisible())
  openConf(w,h,T); print(' file', par())
  recovery()
  def h(d,t):
    click(t.scanBtn); settle(); shot(d,'config_addon'); print('scan', fields(t), 'hidden groups', [g[1] for g in t.allGroupBoxes if g[2].isHidden()])
    message(); click(btn(t,'?')); print(' help', msgs()[-1][:50])
    for _,n,p,e in t.allLineEdits: click(e); QTest.keyClicks(e,f'{n}-{p}')
    recovery(); d.activateWindow(); wait(ms=100); QTest.keyClick(t.allLineEdits[0][3], Qt.Key_Return, Qt.ControlModifier); settle(); print(' Ctrl+Return closed', not d.isVisible())
  openConf(w,h,T); print(' file', par(), 'raw', str(raw()['addOnParameter'])[:60])
  # effect
  from pasta_eln.addons import callAddOn
  callAddOn('project_two', comm, None, w); print(' add-on receives', (TMP/'par.txt').read_text())
  def h(d,t): click(t.scanBtn); settle(); print('reopen+scan', fields(t)); click(t.allLineEdits[0][3]); QTest.keyClicks(t.allLineEdits[0][3],'zz'); click(btn(t,'Cancel'))
  openConf(w,h,T); print(' cancel: file', par())
  # change only one, save
  def h(d,t):
    click(t.scanBtn); settle(); i=[x[2] for x in t.allLineEdits].index('user'); e=t.allLineEdits[i][3]; click(e); QTest.keyClicks(e,'newuser'); click(btn(t,'Save'))
  openConf(w,h,T); print('changed only user: file', par())
  # scan twice after typing
  def h(d,t):
    click(t.scanBtn); settle(); e=t.allLineEdits[0][3]; click(e); QTest.keyClicks(e,'typed'); click(t.scanBtn); settle(); print('scan twice: fields visible', len([x for x in t.findChildren(type(e)) if x.isVisible()]), 'tracked', len(t.allLineEdits)); shot(d,'config_addon2'); click(btn(t,'Save'))
  openConf(w,h,T); print(' file', par())
  finish(comm,w)
if __name__=='__main__': main()
