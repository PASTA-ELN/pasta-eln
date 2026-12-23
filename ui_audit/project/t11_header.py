from pcommon import *
import json
cfg=lambda: json.loads((HOME/'.pastaELN.json').read_text())['uiState']
def st(w,t):
  p=proj(w); c=cfg(); print(t,'| details visible',p.allDetails.isVisible(),'| menu',[a.text() for a in p.btnVisibility.menu().actions()],'|',{k:c[k] for k in ('showProjectDetails','showDetailsAll','showHiddenProjectTreeItems')}, '| gui',{x[0] for x in db('SELECT DISTINCT gui FROM main WHERE type!="x0"')} if False else db("SELECT gui,count(*) FROM main WHERE type!='x0' GROUP BY gui"))
def main():
  comm,w=start(); auto(); watch(comm); st(w,'start')
  for k in range(2):
    cur=[a.text() for a in proj(w).btnVisibility.menu().actions()]
    header(w,'btnVisibility','project header'); st(w,f'clicked {cur[0]}')
    if k==0: reopen(w,comm); st(w,'reopened'); comm,w=restart(comm,w); st(w,'restarted')
  for k in range(2):
    header(w,'btnVisibility',' view'); st(w,'view toggled')
    print('  tree gui',{str(m['gui']) for *_,m,i in items(w)}, 'childs changed?',[ (n,m['childNum']) for d,n,m,i in items(w)][:20]); print('  ',check())
    if k==0: reopen(w,comm); st(w,'reopened'); comm,w=restart(comm,w); st(w,'restarted')
  dbtree()
  print('### hide/show project')
  for k in range(2):
    header(w,'btnVisibility',' project') if False else None
    a=[a for a in proj(w).btnVisibility.menu().actions() if a.text() in('Hide project','Show project')][0]; print('click',a.text()); a.trigger(); settle(); wait(ms=500)
    st(w,'  after'); print('  ',db('SELECT show FROM branches ORDER BY stack LIMIT 4'),'items in tree',len(items(w)))
    if k==0: comm,w=restart(comm,w); print('  restart: tree', len(items(w)) if tree(w) else None); st(w,'  ')
  finish(comm,w)
if __name__=='__main__': main()
