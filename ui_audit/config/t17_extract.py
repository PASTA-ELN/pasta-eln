from cfg import *
def main():
  comm,w=start(); add=TMP/'ad'; shutil.copytree(comm.addOnPath,add)
  api="PASTA_ELN_EXTRACTOR_API = 2\ndef use(filePath, style={'main':''}, saveFigure=None):\n  import time\n"
  (add/'extractor_slw.py').write_text('"""slow"""\n'+api+"  time.sleep(14)\n  return {'image':'','style':{'main':'measurement/slow'},'metaVendor':{},'metaUser':{}}\n")
  (add/'extractor_big.py').write_text('"""big"""\n'+api+"  return {'image':'','style':{'main':'measurement/big'},'metaVendor':{'k%05d'%i:'v'*90 for i in range(1000)},'metaUser':{}}\n")
  def h(d,t): FILES.append(str(add)); answer(QMessageBox.No); click(t.row2Button); click(btn(t,'Save'))
  openConf(w,h,'Project group')
  proj,p=db("SELECT main.id,path FROM main JOIN branches ON main.id=branches.id WHERE type='x0'")[0]
  from pasta_eln.backend_worker.worker import Task
  from pasta_eln.ui.message_dialog import MessageDialog
  def run(tag,dur,size):
    def h(d,t): t.detailsLevel.setCurrentText('Advanced'); t.maxExtractionDuration.setCurrentText(dur); t.maxExtractionMetadataSize.setCurrentText(size); click(btn(t,'Save'))
    openConf(w,h); (DATA/p/f'{tag}.slw').write_text(tag); (DATA/p/f'{tag}.big').write_text(tag+'b'); done=[]
    on_modal(lambda m:(done.append(1),click(m.okButton)),MessageDialog,timeout=60); t0=time.time(); comm.uiRequestTask.emit(Task.SCAN,{'docID':proj,'folderID':proj}); wait(lambda:done,60)
    print(dur,size,'scan took %.0f s'%(time.time()-t0)); 
    for x in ('slw','big'): 
      i=db("SELECT id,type FROM main WHERE name=?",(f'{tag}.{x}',)); print('  ',x,i and i[0][1], 'metaVendor chars', i and db("SELECT sum(length(key)+length(value)) FROM properties WHERE id=? AND key LIKE 'metaVendor%'",(i[0][0],)), i and [(k,v[:80]) for k,v in db("SELECT key,value FROM properties WHERE id=? AND key LIKE '%rror%'",(i[0][0],))])
  run('one','10 sec','32 kB'); run('two','1 min','128 kB'); finish(comm,w)
if __name__=='__main__': main()
