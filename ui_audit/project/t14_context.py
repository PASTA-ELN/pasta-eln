from pcommon import *
def main():
  comm,w=start(); w.resize(1600,3000); settle(); auto(); watch(comm)
  A,B,C='This is an example task','This is another example task','Data files'
  context(w,A,None); print('folder menu',LAST); context(w,'simple.csv',None); print('item menu',LAST)
  print('### add child: save'); save_as('Child one'); context(w,A,'Add child folder'); wait(ms=500); print(br('Child one'), names(w)[:3],check()); reopen(w,comm); print(names(w)[:3])
  print('### add child: cancel'); n=len(db('SELECT * FROM branches')); cancel_form(); context(w,A,'Add child folder'); wait(ms=500); print('rows same',n==len(db('SELECT * FROM branches')),names(w)[:4],check(),[x.name for x in (DATA/br(A)[0][1]).iterdir()])
  print('### add child: Escape'); on_modal(lambda d: QTest.keyClick(d,Qt.Key_Escape),Form); context(w,A,'Add child folder'); wait(ms=500); print('rows same',n==len(db('SELECT * FROM branches')),names(w)[:4],check())
  print('### sibling of folder A'); save_as('Sib folder'); context(w,A,'Add sibling folder'); wait(ms=500); print(br('Sib folder')); reopen(w,comm); print(pp(order(w)))
  print('### sibling at a file'); save_as('Sib file'); context(w,'simple.csv','Add sibling folder'); wait(ms=500); print(br('Sib file'))
  print('### sibling of a top-level sample'); save_as('Sib sample'); context(w,'Example sample','Add sibling folder'); wait(ms=500); print(br('Sib sample')); 
  reopen(w,comm); print(pp(order(w)),check())
  print('### child of nested'); save_as('Deep'); context(w,'This is an example subtask','Add child folder'); wait(ms=500); print(br('Deep')[0][:3])
  a=order(w); comm,w=restart(comm,w); print('restart',pp(order(w)))
  finish(comm,w)
if __name__=='__main__': main()
