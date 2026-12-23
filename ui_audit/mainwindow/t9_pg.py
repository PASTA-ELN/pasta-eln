from common import *
import json, sqlite3
def cfg(): return json.loads((HOME/'.pastaELN.json').read_text())
def main():
  comm,w=start()
  from pasta_eln.configuration_file import saveConfiguration, loadConfiguration
  close_app(comm,w); D2=RUN/'data2'; D3=RUN/'data3'; shutil.copytree(DATA,D2); shutil.copytree(DATA,D3)
  for d,n in ((D2,'Second'),(D3,'Third')):
    c=sqlite3.connect(d/'pastaELN.db'); c.execute("UPDATE main SET name=? WHERE type='x0'",(n+' project',)); 
    if d==D3: c.execute('PRAGMA user_version=0')
    c.commit(); c.close()
  c=loadConfiguration(); import copy
  for n,d in (('second',D2),('third',D3)):
    c['projectGroups'][n]=copy.deepcopy(c['projectGroups']['research']); c['projectGroups'][n]['local']['path']=str(d)
  saveConfiguration(c)
  comm,w=open_app(); print([a[0] for a in allacts(w) if 'Change project' in a[0]], cardinfo(w))
  trig(w,'Samples'); settle()
  trig(w,'second'); wait(ms=2000); print('second', comm.projectGroup, comm.basePath.name, cardinfo(w), tabs(w), 'default', cfg()['defaultProjectGroup'], w.body.tabWidget.widget(0).docProj['name'])
  # work goes in group 2
  w.activateWindow(); QTest.keyClick(w,Qt.Key_S,Qt.ControlModifier); settle(); print('Ctrl+S', tabs(w)[1], len(w.body.tabWidget.currentWidget().data))
  trig(w,'second'); wait(ms=1500); print('second again', cardinfo(w), tabs(w)[1])
  # third needs an upgrade; user declines
  answer(QMessageBox.StandardButton.No); trig(w,'third'); wait(ms=1000)
  print('declined', CALLS[-1][0], 'group', comm.projectGroup, comm.basePath.name, cardinfo(w), 'persisted default', cfg()['defaultProjectGroup'])
  close_app(comm,w)
  # next program start, as gui.py does: Communicate(projectGroup='')
  from pasta_eln.ui.gui_communicate import Communicate
  answer(QMessageBox.StandardButton.No)
  try: Communicate(''); print('next start ok')
  except SystemExit as e: print('NEXT START: program exits', repr(e), CALLS[-1])
  finish()
if __name__=='__main__': main()
