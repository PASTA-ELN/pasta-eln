from pcommon import *
from pasta_eln.ui.sidebar.project_card import ProjectCard
def newproj(w,name):
  save_as(name); w.sidebar.newProjectBtn.click(); settle(); wait(ms=500)
def state(): 
  print('  DB  ',db("SELECT name,path FROM main JOIN branches USING(id) WHERE type='x0'")); print('  disk',sorted(x.name for x in DATA.iterdir() if x.is_dir()), check())
def main():
  comm,w=start(); auto(); watch(comm)
  print('### edit project, rename'); save_as('Renamed Project'); header(w,'btnMore','Edit project'); state(); print('  header',[l.text() for l in proj(w).findChildren(QWidget) if hasattr(l,'text') and 'roject' in str(l.text())][:3], 'cards',[c.project['name'] for c in w.sidebar.findChildren(ProjectCard)])
  print('### edit project, cancel'); cancel_form(); header(w,'btnMore','Edit project'); state()
  print('### two projects same name'); newproj(w,'Twin'); newproj(w,'Twin'); state()
  print('current',proj(w).docProj['branch'][0]['path'])
  print('### second Twin: Edit > Cancel'); cancel_form(); header(w,'btnMore','Edit project'); state()
  print('current',proj(w).docProj['branch'][0]['path'])
  finish(comm,w)
if __name__=='__main__': main()
