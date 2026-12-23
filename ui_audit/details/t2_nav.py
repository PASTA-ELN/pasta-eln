from common import *
def state(w,D):
  t=body(w).currentWidget(); return (body(w).tabText(body(w).currentIndex()), type(t).__name__, getattr(t,'docType',None), 'details visible',D.isVisible(), D.docID[:6])
def sel(w):
  t=body(w).currentWidget()
  if type(t).__name__=='Project':
    ix=[i.data() for i in t.tree.selectionModel().selectedIndexes()]; c=t.tree.currentIndex()
    return ('proj',t.projID[:6],'sel',[str(i)[:40] for i in ix],'cur',str(c.data())[:40] if c.isValid() else None)
  c=t.table.currentIndex(); return ('tbl', t.table.model().documentIds[c.row()][:6] if c.isValid() else None, len(t.table.selectionModel().selectedRows()))
def main():
  comm,w,D=setup()
  # unassigned items: created through the backend like the form does
  comm.uiRequestTask.emit(Task.ADD_DOC,{'hierStack':[],'docType':'sample','doc':{'name':'loose sample'}})
  comm.uiRequestTask.emit(Task.ADD_DOC,{'hierStack':[nid('PASTAs Example Project')],'docType':'measurement','doc':{'name':'nofile meas'}}); wait(ms=700)
  print(db("select id,stack,path,show from branches where id in (select id from main where name in ('loose sample','nofile meas'))"))
  for dt,n in [('measurement','simple.csv'),('measurement','nofile meas'),('sample','Example sample'),('sample','loose sample'),('workflow/procedure','Example_SOP.md'),('workflow','procedure.md'),('x1','Data files'),('x1','This is an example subtask'),('x0','PASTAs Example Project')]:
    table(w,dt,comm,n); print(n, state(w,D), entries(D.openMenu))
    if n=='PASTAs Example Project' or n=='loose sample': shot(w,'details_before_'+n[:5])
    pick(D.openMenu,'View in project'); wait(ms=900); print('    -> project', state(w,D), sel(w))
  for n in ['simple.csv','nofile meas','Example sample','Example_SOP.md','Big instrument','Sensor','example.tif']:
    if tree(w,comm,nid(n)) is None: print('no tree',n); continue
    pick(D.openMenu,'View in list'); wait(ms=900); print(n,'-> list', state(w,D), sel(w), db('select type from main where name=?',(n,)))
  finish(comm,w)
if __name__=='__main__': main()
