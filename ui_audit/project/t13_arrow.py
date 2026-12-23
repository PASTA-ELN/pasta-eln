from pcommon import *
def arrow(w,name):
  t=tree(w); i=find(w,name); r=t.visualRect(i); click(t.viewport(),QPoint(r.left()-20,r.center().y())); settle(); wait(ms=300)
def main():
  comm,w=start(); w.resize(1600,3000); settle(); auto(); watch(comm)
  A,B,C='This is an example task','This is another example task','Data files'
  arrow(w,B); print('collapse B: expanded?',tree(w).isExpanded(find(w,B)),db('SELECT gui FROM main WHERE name=?',(B,)))
  comm,w=restart(comm,w); w.resize(1600,3000); settle(); print('restart: expanded?',tree(w).isExpanded(find(w,B)))
  arrow(w,B); print('expand B: expanded?',tree(w).isExpanded(find(w,B)),db('SELECT gui FROM main WHERE name=?',(B,)))
  print('### arrow with hidden sibling'); watch(comm)
  hide(w,A); header(w,'btnVisibility','Hide hidden items'); print({n:br(n)[0][:3] for n in(A,B,C)})
  arrow(w,B); print('after collapse of B',{n:br(n)[0][:3] for n in(A,B,C)}); print(check())
  arrow(w,B); print('after expand of B',{n:br(n)[0][:3] for n in(A,B,C)}); print(check())
  print('### same-named hidden sibling'); header(w,'btnVisibility','Show hidden items')
  for i in range(2): save_as('Data'); context(w,C,'Add child folder'); wait(ms=500)
  reopen(w,comm); print([x[:2] for x in br('Data')]); 
  ds=[i for i in items(w) if i[1]=='Data']; print([ (m['childNum'],m['fPath']) for _,_,m,_ in ds])
  q=DATA/ds[1][2]['fPath']; (q/'sub').mkdir(); (q/'f.txt').write_text('precious'); reported(lambda: context(w,C,'Scan folder'))
  print(sorted(str(x.relative_to(DATA)) for x in DATA.rglob('*') if 'Data/' in str(x) or str(x).endswith('Data')))
  hide(w,'Data'); header(w,'btnVisibility','Hide hidden items'); print(pp(order(w)))
  arrow(w,'Data'); wait(ms=600); print('after collapsing visible Data:',check()); print(sorted(str(x.relative_to(DATA)) for x in DATA.rglob('*') if '_Data/' in str(x) or str(x).endswith('_Data')))
  finish(comm,w)
if __name__=='__main__': main()
