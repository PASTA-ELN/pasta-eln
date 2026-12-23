from pcommon import *
def main():
  comm,w=start(); close_app(comm,w)
  from pasta_eln.addons import updateAddOnList
  updateAddOnList('research'); comm,w=open_app(); w.resize(1600,3000); settle(); auto(); watch(comm)
  A,B,C='This is an example task','This is another example task','Data files'
  print([a.text() for a in proj(w).btnMore.menu().actions()])
  Y,N,X=QMessageBox.StandardButton.Yes,QMessageBox.StandardButton.No,QMessageBox.StandardButton.Cancel
  def ans(b): autoT.stop(); answer(b)
  kids=lambda: [n for d,n,m,i in items(w) if d==1 and find(w,C)==i.parent()]
  print('### folder: sort asc/desc'); print(kids())
  ans(N); context(w,C,'Project add-ons','Sort child items'); wait(ms=1500); print('desc',kids(),LAST2)
  ans(Y); context(w,C,'Project add-ons','Sort child items'); wait(ms=1500); print('asc',kids(),check())
  ans(X); context(w,C,'Project add-ons','Sort child items'); wait(ms=500); print('cancel',kids())
  print('### project: sort'); ans(N); header(w,'btnMore','Sort child items'); wait(ms=2000); print('tree now',[n for d,n in order(w) if d==0]); reopen(w,comm); print('reopened',[n for d,n in order(w) if d==0],check())
  print('### CSV'); f=TMP/'i.csv'; f.write_text('type,name,comment,.chemistry\nsample,cs A,some,A2\nsample,cs B,other,B2\n')
  FILES.append((str(f),'')); context(w,A,'Project add-ons','Import CSV file'); wait(ms=800); print(br('cs A'),'cs B' in names(w),db("SELECT key,value FROM properties WHERE id=?",(did('cs A'),)))
  FILES.append((str(f),'')); header(w,'btnMore','Import CSV file'); wait(ms=800); print([x[1:3] for x in br('cs A')],len(br('cs A')), db("SELECT count(*) FROM main WHERE name='cs A'"),names(w).count('cs A'))
  print('### HTML report'); r=TMP/'r.html'; 
  FILES.append((str(r),'')); header(w,'btnMore','Create HTML report'); wait(ms=1000); s=r.read_text(); print('all names in report?',[n for n in set(names(w)) if n not in s])
  FILES.append((str(r),'')); context(w,C,'Project add-ons','Create HTML report'); wait(ms=1000); s=r.read_text(); print('folder report',[n for n in ('simple.csv','story.odt','Sensor',C) if n in s])
  context(w,'simple.csv','Compact/Full item view'); 
  hide(w,'story.odt'); FILES.append((str(r),'')); context(w,C,'Project add-ons','Create HTML report'); wait(ms=1000); s=r.read_text(); print('after simple.csv compact, story.odt hidden: in report',[n for n in ('simple.csv','story.odt','example.tif') if n in s])
  print('### rest of names', [i for i in CALLS if 'Message' in i[0]])
  finish(comm,w)
if __name__=='__main__': main()
