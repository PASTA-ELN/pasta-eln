from common import *
import hashlib
def st(name):
  r=db('select id,type,image,name,dateModified,comment from main where name=? or name like ?',(name,'%/'+name)); return [(x[0][:6],x[1],hashlib.md5(x[2].encode()).hexdigest()[:6],x[3],x[5][:20]) for x in r]
def files(): return sorted(str(p.relative_to(DATA)) for p in DATA.rglob('*') if p.is_file() and not p.name.startswith('.') and 'pastaELN' not in p.name)
def main():
  comm,w,D=setupX(); auto()
  comm.uiRequestTask.emit(Task.ADD_DOC,{'hierStack':[nid('PASTAs Example Project')],'docType':'measurement','doc':{'name':'nofile meas'}}); wait(ms=700)
  print(comm.configuration['projectGroups']['research']['addOns']['extractors'])
  table(w,'measurement',comm,'simple.csv'); a=entries(D.actionsMenu); print(a); print('before',st('simple.csv'))
  for lab in [x.split('>')[1] for x in a if x.startswith('Extraction>')]:
    f0=files(); pick(D.actionsMenu,lab); r=dlg(2500)
    img=D.data.get('image',''); print('CLICK',lab,'\n   ',[(t,x[:130]) for t,x in r],'\n   DB',st('simple.csv'),'details',D.isVisible(),D.data['type'],hashlib.md5(img.encode()).hexdigest()[:6],'new files',set(files())-set(f0))
  for dt,n in [('measurement','nofile meas'),('sample','Example sample'),('x1','Data files'),('x0','PASTAs Example Project'),('workflow/procedure','Example_SOP.md'),('-','example.tif')]:
    table(w,dt,comm,n); a=entries(D.actionsMenu)
    for lab in [x.split('>')[1] for x in a if x.startswith('Extraction>')]:
      f0=files(); b=st(n); pick(D.actionsMenu,lab); r=dlg(2000)
      print(n,'CLICK',lab,[(t,x[:150]) for t,x in r],'DB same' if b==st(n) else ('DB changed',b,st(n)),D.isVisible(),set(files())-set(f0))
  finish(comm,w)
if __name__=='__main__': main()
