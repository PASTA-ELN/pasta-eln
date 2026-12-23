from common import *
import json
def main():
  import t8_sync as S
  comm,w=start(); close_app(comm,w)
  from pasta_eln.configuration_file import loadConfiguration, saveConfiguration
  import keyring as K, base64; K.set_password('com.github.pasta-eln','configuration-master-key',base64.b64encode(b'1'*32).decode())
  c=loadConfiguration(); c['projectGroups']['research']['remote']={'url':'https://fake.test/api/v2/','key':'k','config':{'id':1,'canWrite':'{}','canRead':'{}','title':'x'}}; c['develop']=True
  c['llm']={'active':'mine','profiles':{'mine':{'provider':'openai','model':'m','key':'x','url':'http://localhost'}}}; saveConfiguration(c)
  comm,w=open_app(); store=[]; msg(store)
  d=w.labCompanionDock; print('lab dock', d is not None and d.isVisible(), [a for a in allacts(w) if 'Lab' in a[0]])
  if d: trig(w,'Lab companion (mine)'); settle(); print('toggled', d.isVisible()); trig(w,'Lab companion (mine)'); settle(); print('toggled', d.isVisible())
  trig(w,'Upload'); wait(lambda: store,15); store.clear(); settle()
  p=w.body.tabWidget.widget(0); from anytree import PreOrderIter
  sid,ext=db("select id,externalId from main where name='This is an example task'")[0]; S.STORE['items'][int(ext)]['title']='Renamed on server'
  trig(w,'Download'); wait(lambda: store,15); wait(ms=1000)
  print('DB', db('select name from main where id=?',(sid,)), 'tree', [n.name for n in PreOrderIter(p.hierarchy) if n.id==sid], 'cards', cardinfo(w))
  click(cards(w)[0]); settle(); print('after card click', [n.name for n in PreOrderIter(p.hierarchy) if n.id==sid])
  # wait dialog: close button and escape
  wd=comm.waitDialog; comm.progressWindow(__import__('pasta_eln.backend_worker.worker',fromlist=['Task']).Task.SYNC_ELAB,{}); settle(); print('wait vis', wd.isVisible(), wd.closeButton.isVisible()); wd.updateProgressBar('count','100'); settle(); print('close btn', wd.closeButton.isVisible()); click(wd.closeButton); settle(); print('closed', not wd.isVisible())
  finish(comm,w)
if __name__=='__main__': main()
