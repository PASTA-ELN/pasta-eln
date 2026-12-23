from cfg import *
G='Project group'
def typ(x,s): 
  click(x); x.selectAll() ; QTest.keyClick(x,Qt.Key_Delete); QTest.keyClicks(x,s)
def main():
  comm,w=start(); c0=conf()
  pg=lambda: conf()['projectGroups']
  a=TMP/'groupA'; a.mkdir(); addon=TMP/'addonsA'; addon.mkdir()
  from pathlib import Path as P
  # 1 new group: name, folder, NO add-on folder (code: 'set default'), save
  n=len(ERRORS)
  def h(d,t):
    shot(d,'config_pg'); click(t.newButton); settle(); shot(d,'config_pg_new'); print('1 name field visible', t.groupTextField.isVisible())
    QTest.keyClicks(t.groupTextField,'labA'); FILES.append(str(a)); click(t.row1Button); print('  label', t.directoryLabel.text(), '| group', t.selectGroup.currentText())
    click(btn(t,'Save')); print('  dialog still open', d.isVisible(), newErr(n), msgs()[-1:])
  openConf(w,h,G); print('1 file groups', list(pg()))
  # 2 with add-on folder, copy = No and Yes; custom file in old folder
  def h(d,t):
    click(t.newButton); QTest.keyClicks(t.groupTextField,'labA'); FILES.append(str(a)); click(t.row1Button)
    FILES.append(str(addon)); answer(QMessageBox.Yes); click(t.row2Button); print('2', t.addOnLabel.text(), 'copied files', len(list(addon.iterdir()))); click(btn(t,'Save')); print('  open?', d.isVisible(), newErr(n)[-1:], msgs()[-1:])
  openConf(w,h,G); print('2 file', pg().get('labA'), 'default', conf()['defaultProjectGroup'], 'running', comm.projectGroup)
  # menu lists the new group; switch to it
  w.changeProjectGroups.aboutToShow.emit(); print('  menu', [x.text() for x in w.changeProjectGroups.actions()])
  n2=len(ERRORS); menu(w.changeProjectGroups,'labA'); wait(ms=1500); print('  switched', comm.projectGroup, comm.basePath, 'db exists', (a/'pastaELN.db').exists(), newErr(n2))
  # config dialog tab Add-on parameters in the new group
  n2=len(ERRORS)
  def h(d,t): print('  add-on tab built', t is not None, newErr(n2))
  try: openConf(w,h,'Add-on parameters')
  except BaseException as e: print('EXC',repr(e))
  # details/form context menu in new group: extractor list
  print('  addOns', comm.configuration['projectGroups']['labA'].get('addOns'))
  close_app(comm,w); comm,w=open_app(); print('  restart: group', comm.projectGroup, list(pg()))
  # 3 change add-on folder with a custom add-on in the old folder
  (addon/'project_custom.py').write_text('description="C"\nreqParameter={}\n'); new=TMP/'addonsB'; new.mkdir()
  def h(d,t):
    t.selectGroup.setCurrentText('labA'); FILES.append(str(new)); answer(QMessageBox.Yes); click(t.row2Button); click(btn(t,'Save'))
  openConf(w,h,G); print('3 copied', len(list(new.iterdir())), 'custom add-on copied', (new/'project_custom.py').exists(), 'path', pg()['labA']['addOnDir'])
  # 4 same name twice
  before=pg()['research']
  def h(d,t):
    click(t.newButton); QTest.keyClicks(t.groupTextField,'research'); b=TMP/'other'; b.mkdir(); FILES.append(str(b)); click(t.row1Button)
    print('4 combo', [t.selectGroup.itemText(i) for i in range(t.selectGroup.count())]); print('  research now', t.configuration['projectGroups']['research'], msgs()[-1:]); click(btn(t,'Cancel'))
  openConf(w,h,G); print('4 cancel: file same', pg()['research']==before)
  # 5 new twice in the same dialog
  def h(d,t):
    click(t.newButton); QTest.keyClicks(t.groupTextField,'labB'); c=TMP/'b1'; c.mkdir(); FILES.append(str(c)); click(t.row1Button)
    click(t.newButton); settle(); print('5 second New: field visible', t.groupTextField.isVisible(), 'content', t.groupTextField.text(), 'data label', t.directoryLabel.text()); shot(d,'config_pg_new2'); click(btn(t,'Cancel'))
  openConf(w,h,G)
  # 6 new then only Save; new then type server first
  def h(d,t):
    message(); click(t.newButton); QTest.keyClicks(t.groupTextField,'labC'); click(btn(t,'Save')); print('6 save early:', msgs()[-1:])
    click(t.serverLabel); QTest.keyClicks(t.serverLabel,'elab.example.org'); RESPONDER['http']=lambda m,u,**k: Resp(401,{}); click(t.row3Button); print('6 server after Verify click', repr(t.serverLabel.text()), repr(t.row3Button.styleSheet())); click(btn(t,'Cancel'))
  openConf(w,h,G); print('6 file', list(pg()))
  finish(comm,w)
if __name__=='__main__': main()
