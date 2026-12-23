from pcommon import *
from pasta_eln.ui.sidebar.project_card import ProjectCard
def gui(w): return {str(m['gui'][0]) for *_,m,i in items(w)}
def label(w): return [a.text() for a in proj(w).btnVisibility.menu().actions()][3]
def main():
  comm,w=start(); auto(); watch(comm); P1=proj(w).projID
  print('fresh: details shown',gui(w),'menu says',label(w)); header(w,'btnVisibility',' view'); print('after 1 click',gui(w),label(w)); header(w,'btnVisibility',' view'); print('after 2 clicks (compact)',gui(w),label(w))
  print('### new project'); save_as('Second'); w.sidebar.newProjectBtn.click(); settle(); wait(ms=800); print([l.text() for l in proj(w).findChildren(QWidget) if hasattr(l,'text') and callable(l.text) and 'folder' in str(l.text())], 'button visible',proj(w).btnAddSubfolder.isVisible()); shot(w,'project_empty')
  header(w,'btnVisibility',' view'); print('empty project toggled ->',label(w))
  print('### header Add child folder: cancel, then save'); cancel_form(); click(proj(w).btnAddSubfolder); settle(); wait(ms=600); print(len(items(w)),check(),'button visible',proj(w).btnAddSubfolder.isVisible())
  save_as('F1'); click(proj(w).btnAddSubfolder); settle(); wait(ms=600); print(br('F1')[0][:2],'button visible',proj(w).btnAddSubfolder.isVisible(),check()); reopen(w,comm)
  print('second: shown',gui(w),label(w)); 
  comm.changeProject.emit(P1,''); wait(ms=600); print('first: shown',gui(w),'menu says',label(w)); header(w,'btnVisibility',' view'); print('click ->',gui(w),label(w))
  comm,w=restart(comm,w); print('restart',proj(w).docProj['name'],gui(w),label(w))
  finish(comm,w)
if __name__=='__main__': main()
