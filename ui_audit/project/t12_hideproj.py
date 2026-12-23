from pcommon import *
from pasta_eln.ui.sidebar.project_card import ProjectCard
def vis(w):
  a=[a for a in proj(w).btnVisibility.menu().actions() if a.text() in('Hide project','Show project')][0]
  h=[l.text() for l in proj(w).findChildren(QWidget) if hasattr(l,'text') and callable(l.text) and 'PASTAs' in str(l.text())]
  return a,(a.text(),h,db("SELECT show FROM branches WHERE stack NOT LIKE '%/%'"),'cards',[c.project['name'] for c in w.sidebar.findChildren(ProjectCard)], 'rows',len(items(w)))
def main():
  comm,w=start(); print(vis(w)[1])
  for k in range(4):
    a=vis(w)[0]; print('click',a.text()); a.trigger(); wait(ms=1500); print('  ',vis(w)[1])
    if k==0: reopen(w,comm); print('  reopened',vis(w)[1])
  header(w,'btnVisibility','Hide hidden items'); a=vis(w)[0]; print('with hidden items not shown: click',a.text()); a.trigger(); wait(ms=1500); print('  ',vis(w)[1])
  finish(comm,w)
if __name__=='__main__': main()
