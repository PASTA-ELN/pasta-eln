from common import *
import zipfile, json
def ids(f):
  z=zipfile.ZipFile(f); m=[n for n in z.namelist() if n.endswith('ro-crate-metadata.json')][0]
  return {i.get('name') for i in json.loads(z.read(m))['@graph'] if i.get('@type') in ('File','Dataset')}, z.namelist()
def main():
  comm,w=start(); store=[]
  n0=db('select count(*) from main')
  # cancel
  trig(w,'Export project as ELN'); settle(); print('cancel export', CALLS[-1])
  trig(w,'Import ELN into project'); settle(); print('cancel import', CALLS[-1], db('select count(*) from main')==n0)
  f=TMP/'proj.eln'; FILES.append((str(TMP/'proj'),'*.eln')); msg(store); trig(w,'Export project as ELN'); wait(lambda: store); settle()
  print(store); names,files=ids(f); print(sorted(map(str,names))); print(len(files))
  allnames={r[0] for r in db('select name from main')}
  print('NOT EXPORTED', [r for r in db('select name,type from main') if r[0] not in names])
  # hidden item
  sid=db("select id from main where name='simple.png'")[0][0]
  from pasta_eln.backend_worker.worker import Task
  comm.uiRequestTask.emit(Task.HIDE_SHOW,{'docID':sid}); settle()
  store.clear(); FILES.append((str(TMP/'hid.eln'),'*.eln')); msg(store); trig(w,'Export project as ELN'); wait(lambda: store); settle()
  print('hidden exported?', 'simple.png' in ids(TMP/'hid.eln')[0], 'report', store)
  # import in new project
  comm.uiRequestTask.emit(Task.ADD_DOC, {'hierStack':[], 'docType':'x0','doc':{'name':'Target'}}); settle(); 
  comm.changeSidebar.emit('redraw'); settle()
  c=[c for c in cards(w) if c.project['name']=='Target'][0]; click(c); settle()
  store.clear(); FILES.append((str(f),'*.eln')); msg(store); trig(w,'Import ELN into project'); wait(lambda: store); settle(); wait(ms=600)
  print('IMPORT', store); tid=comm.projectID
  print(db("select m.name,m.type,b.path from main m join branches b on m.id=b.id where b.stack like ?",(tid+'%',)))
  p=w.body.tabWidget.widget(0); from anytree import PreOrderIter
  print('tree shows', [n.name for n in PreOrderIter(p.hierarchy)])
  # import files
  from PySide6.QtWidgets import QInputDialog
  a=TMP/'note one.txt'; a.write_text('hello'); b=TMP/'b.csv'; b.write_text('1,2\n3,4\n')
  FILES.append(([str(a),str(b)],'')); on_modal(lambda d:d.reject(), QInputDialog); trig(w,'Import files…'); settle(); n=db('select count(*) from main')
  print('import files cancelled at folder', n, CALLS[-1])
  store.clear(); FILES.append(([str(a),str(b)],'')); on_modal(lambda d:d.accept(), QInputDialog); msg(store); trig(w,'Import files…'); wait(lambda: store); settle(); wait(ms=600)
  print(store, db('select count(*) from main'), db("select path from branches where path like '%note one%' or path like '%b.csv'"))
  print('tree shows', [n.name for n in PreOrderIter(p.hierarchy)][-4:], CALLS[-1])
  # broken file
  bad=TMP/'bad.eln'; bad.write_text('nozip'); store.clear(); FILES.append((str(bad),'')); msg(store); trig(w,'Import ELN into project'); wait(lambda: store); print('bad', store); settle()
  if app.activeModalWidget(): print('still modal', app.activeModalWidget())
  finish(comm,w)
if __name__=='__main__': main()
