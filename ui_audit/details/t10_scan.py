from common import *
def main():
  comm,w,D=setup(); auto(); comm.configuration['GUI']['detailsLevel']='Advanced'
  F=DATA/'PastasExampleProject/002_DataFiles'; m=F/'.pastaELN_ignore'
  f=nid('Data files'); tree(w,comm,f); print([x for x in entries(D.actionsMenu) if 'scan' in x])
  pick(D.actionsMenu,'Exclude folder from scans'); settle(); print('marker',m.is_file(),'title',D.titleLabel.text()[-40:],D.titleLabel.toolTip(),[x for x in entries(D.actionsMenu) if 'scan' in x])
  (F/'new.csv').write_text('a,b\n1,2\n2,3\n3,4\n'); 
  import shutil
  def scan(): comm.uiRequestTask.emit(Task.SCAN,{'docID':nid('PASTAs Example Project'),'folderID':nid('PASTAs Example Project')}); wait(ms=500); return dlg(4000)
  print(scan()); print('new.csv in db',db("select path from branches where path like '%new.csv'"),'old ones',db("select count(*) from branches where path like '%002_DataFiles/%'"))
  tree(w,comm,f); pick(D.actionsMenu,'Include folder in scans'); settle(); print('marker',m.is_file(),D.titleLabel.text()); print(scan()); print('new.csv in db',db("select path from branches where path like '%new.csv'"))
  # project & nested folder & after restart
  table(w,'x0',comm,'PASTAs Example Project'); print('project',[x for x in entries(D.actionsMenu) if 'scan' in x])
  tree(w,comm,nid('simple.csv')); print('file',[x for x in entries(D.actionsMenu) if 'scan' in x])
  finish(comm,w)
if __name__=='__main__': main()
