from common import *
from t7_hide import ttree,tbl
def br(n): return [(r[0].count('/'),r[1],(DATA/r[1]).exists() if r[1]!='*' else None) for r in db('select stack,path from branches where id in (select id from main where name=?)',(n,))]
def ask(label,rec):
  def h(d):
    rec.append((d.text(),[b.text() for b in d.buttons()])); next(b for b in d.buttons() if b.text().replace('&','')==label).click()
  on_modal(h,QMessageBox)
def trash(): return [str(p.relative_to(DATA)) for p in DATA.rglob('trash_*')]
def rm(D,label):
  r=[]; ask(label,r); pick(D.actionsMenu,'Remove…'); wait(ms=1000); return r
def main():
  comm,w,D=setup(); auto(); part=os.environ.get('P','a')
  proj=nid('PASTAs Example Project')
  if part=='a':
    comm.uiRequestTask.emit(Task.ADD_DOC,{'hierStack':[proj],'docType':'measurement','doc':{'name':'nofile meas'}}); wait(ms=600)
    i=nid('simple.png'); tree(w,comm,i,nid('Data files')); n0=db('select count(*) from main')
    print(rm(D,'Cancel'),n0==db('select count(*) from main'),D.isVisible())
    print('current:',rm(D,'Remove from current location'),br('simple.png'),trash(),D.isVisible(),'tree count',(ttree(w,comm) or []).count('simple.png'))
    tree(w,comm,i); print('current, last one:',rm(D,'Remove from current location'),br('simple.png'),trash(),'tree',(ttree(w,comm) or []).count('simple.png'))
    for dt,n in [('measurement','simple.csv'),('measurement','nofile meas'),('sample','Example sample'),('workflow/procedure','Example_SOP.md'),('device','Sensor')]:
      table(w,dt,comm,n); r=rm(D,'Remove everywhere'); print('TABLE',n,r[0][1],'db',br(n),D.isVisible(),'in table',n in tbl(w) if body(w).currentWidget().table.model() else None, body(w).currentWidget().docType, trash()[-1:])
  if part=='b':
    i=nid('simple.png'); table(w,'measurement',comm,'simple.png'); print('both',rm(D,'Remove everywhere')[0][1],br('simple.png'),trash())
    tree(w,comm,nid('This is another example task')); print('folder',rm(D,'Remove from current location')[0][1],br('This is another example task'),br('This is an example subtask'),trash(),'tree',ttree(w,comm))
    f=nid('Data files'); tree(w,comm,f); print('folder everywhere',rm(D,'Remove everywhere')[0][1],br('Data files'),br('simple.csv'),trash(), body(w).tabText(body(w).currentIndex()))
    print('orphans',db("select count(*) from branches where stack like ?",(f'%{f}%',)))
    table(w,'x0',comm,'PASTAs Example Project'); print('project',rm(D,'Remove everywhere')[0],db('select count(*) from branches'),db('select name from main'),trash()[:3],w.sidebar.projectListL.count(),[l.text() for l in w.sidebar.findChildren(QLabel) if l.isVisible()][:4])
    print('current', body(w).tabText(body(w).currentIndex()), 'projectID',comm.projectID); shot(w,'details_removed_project')
    close_app(comm,w); comm,w=open_app(); print('restart',db('select name from main'))
  finish(comm,w)
if __name__=='__main__': main()
