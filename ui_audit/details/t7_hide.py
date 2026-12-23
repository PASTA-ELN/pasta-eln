from common import *
def shows(n): return db('select show from branches where id=?',(nid(n),))
def ttree(w,comm):
  if body(w).currentIndex()!=0: body(w).setCurrentIndex(0); settle()
  p=body(w).widget(0); out=[]
  def rec(par):
    m=p.tree.model()
    for r in range(m.rowCount(par)): i=m.index(r,0,par); out.append(i.data()); rec(i)
  if p.tree is None: return None
  rec(QModelIndex()); return out
def tbl(w): t=body(w).currentWidget(); m=t.table.model(); return [db('select name from main where id=?',(m.documentIds[r],))[0][0] for r in range(m.rowCount())]
def main():
  comm,w,D=setup(); comm.saveUIState(showHiddenProjects=False,showHiddenListItems=False,showHiddenProjectTreeItems=False); close_app(comm,w); comm,w=open_app(); D=w.body.detailsW; auto()
  print('ui',{k:v for k,v in comm.configuration['uiState'].items() if 'idden' in k or 'how' in k})
  # from tree
  for n in ['simple.csv','Example sample','Data files']:
    tree(w,comm,nid(n)); pick(D.actionsMenu,'Hide item'); settle(); wait(ms=500)
    print('TREE hide',n,shows(n),'pane',D.isVisible(),'still displayed in tree (no reload):', n in (ttree(w,comm) or []))
    comm.changeProject.emit(comm.projectID,''); settle(); print('    after reload shown:', n in (ttree(w,comm) or []))
  p=body(w).widget(0)
  # show hidden, then "Hide item" on hidden one
  from pasta_eln.ui.project.project import Command as PC
  p.execute(PC.HIDE_SHOW_ITEMS); settle(); n='Example sample'; print('show all tree', n in ttree(w,comm))
  tree(w,comm,nid(n)); print('hidden item menu:',[x for x in entries(D.actionsMenu) if 'ide' in x or 'how' in x]); pick(D.actionsMenu,'Hide item'); settle(); print('after 2nd Hide item',shows(n))
  # from table
  for dt,n in [('measurement','simple.png'),('workflow','procedure.md'),('device','Sensor'),('x0','PASTAs Example Project')]:
    table(w,dt,comm,n); pick(D.actionsMenu,'Hide item'); wait(ms=900)
    print('TABLE hide',n,shows(n),'pane',D.isVisible(),'still displayed in table:',n in tbl(w),'sidebar cards',w.sidebar.projectListL.count())
  shot(w,'details_hide_project')
  comm.changeSidebar.emit(''); settle(); print('sidebar after redraw', [l.text() for l in w.sidebar.findChildren(QLabel) if l.isVisible()][:9])
  finish(comm,w)
if __name__=='__main__': main()
