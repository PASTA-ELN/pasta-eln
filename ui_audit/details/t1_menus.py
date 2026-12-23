from common import *
def main():
  comm,w,D=setup()
  print('extractors', {k:v for k,v in comm.configuration['projectGroups']['research']['addOns']['extractors'].items()}, comm.configuration['GUI']['detailsLevel'])
  for lvl in ['Default','Advanced']:
    comm.configuration['GUI']['detailsLevel']=lvl
    print('=====',lvl)
    for dt,n in [('measurement','simple.csv'),('measurement','simple.png'),('sample','Example sample'),('workflow/procedure','Example_SOP.md'),('device','Big instrument'),('x1','Data files'),('x0','PASTAs Example Project'),('-','example.tif')]:
      table(w,dt,comm,n)
      print('TABLE',n,'vis',D.isVisible(),entries(D.openMenu),entries(D.actionsMenu)); shot(D,f'details_t_{lvl}_{n[:8].replace(" ","")}')
      print('   sections',[ (s.title,s.contentWidget.isVisible()) for s in [D.bodyL.itemAt(i).widget() for i in range(D.bodyL.count())] if s])
    for n in ['simple.csv','Example sample','Example_SOP.md','Big instrument','Data files']:
      tree(w,comm,nid(n)); print('TREE',n,entries(D.openMenu),D.context.treeStack[-34:]!='')
  finish(comm,w)
if __name__=='__main__': main()
