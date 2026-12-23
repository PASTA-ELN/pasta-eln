from common import *
import zipfile
def types(tid): return db("select m.name,m.type from main m join branches b on m.id=b.id where b.stack like ? order by m.name",(tid+'%',))
def main():
  comm,w=start(); store=[]
  print('SOURCE', types(comm.projectID))
  f=TMP/'proj.eln'; FILES.append((str(f),'')); msg(store); trig(w,'Export project as ELN'); wait(lambda: store); settle()
  g=TMP/'proj2.eln'
  with zipfile.ZipFile(f) as i, zipfile.ZipFile(g,'w') as o:
    for n in i.infolist():
      d=i.read(n)
      if n.filename.endswith('ro-crate-metadata.json'): d=d.replace(b'"name": "PASTA-ELN"',b'"name": "PASTA ELN"'); print('patched', b'"name": "PASTA ELN"' in d)
      o.writestr(n,d)
  from pasta_eln.backend_worker.worker import Task
  for name,file in (('Target own export',f),('Target patched publisher',g)):
    comm.uiRequestTask.emit(Task.ADD_DOC, {'hierStack':[], 'docType':'x0','doc':{'name':name}}); settle(); comm.changeSidebar.emit('redraw'); settle()
    click([c for c in cards(w) if c.project['name']==name][0]); settle()
    store.clear(); FILES.append((str(file),'')); msg(store); trig(w,'Import ELN into project'); wait(lambda: store); settle()
    print(name, store[0][1][:110]); print('   ', types(comm.projectID))
  finish(comm,w)
if __name__=='__main__': main()
