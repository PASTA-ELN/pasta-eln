from common import *
import sys
def dump(t):
  print('--',t)
  for r in db('select b.id,b.idx,b.stack,b.path,b.show,m.name,m.type,m.comment from branches b left join main m on b.id=m.id order by b.path'): print('  ',r[0][:6],'/'.join(x[:6] for x in r[2].split('/')),r[3],r[5:])
def main():
  comm,w,D=setup(); auto()
  which=os.environ.get('W','folder'); dt,n=('x1','Data files') if which=='folder' else ('x0','PASTAs Example Project')
  dump('before'); print('sidebar',w.sidebar.projectListL.count())
  if which=='folder': tree(w,comm,nid(n))
  else: table(w,dt,comm,n)
  print('LABEL shown to user:',D.titleLabel.text(), entries(D.actionsMenu))
  pick(D.actionsMenu,'Rerun extractors'); print(dlg(2500)); dump('after rerun')
  # reported by the application's own check
  comm.uiRequestTask.emit(Task.CHECK_DB,{'style':'text'}); wait(ms=1500); print('CHECKDB',[l for r in REP if r[0]=='CHECK_DB' for l in r[1].split('\n') if '**' in l][:8]) 
  close_app(comm,w); ERRORS.clear(); comm,w=open_app(); print('restart: sidebar',w.sidebar.projectListL.count(), 'project tree items'); 
  p=body(w).widget(0); 
  wait(ms=1500); print('error dialogs',DLG); from t7_hide import ttree; print('TREE',ttree(w,comm))
  if p.tree: print([p.tree.model().index(r,0).data() for r in range(p.tree.model().rowCount())])
  shot(w,'details_rerun_'+which); finish(comm,w)
if __name__=='__main__': main()
