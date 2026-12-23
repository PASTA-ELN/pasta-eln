from cfg import *
def setGUI(w, tab='Interface', **kw):
  def h(d,t):
    t.detailsLevel.setCurrentText('Advanced')
    for k,v in kw.items():
      x=getattr(t,k); (x.setText if k=='scanExcludePatterns' else x.setCurrentText)(v)
    answer(QMessageBox.No) if 'theme' in kw else None
    click(btn(t,'Save'))
  openConf(w,h); wait(ms=600)
def openTable(comm,w,dt):
  comm.changeTable.emit(dt,'',''); wait(ms=700)
  from pasta_eln.ui.table.table import TableView as Table
  t=next(x for x in w.findChildren(Table) if x.isVisible()); return t, t.table.model().rowCount()
def formOf(comm, docID, f):
  from pasta_eln.ui.form.form import Form
  on_modal(f, Form); comm.formDoc.emit({'id':docID}); settle()
def main():
  comm,w=start()
  from pasta_eln.addons import updateAddOnList
  # showHidden -------------------------------------------------
  mid,=[i for i, in db("SELECT id FROM main WHERE name='simple.csv'")][:1]
  con=sqlite3.connect(f'{DATA}/pastaELN.db'); con.execute("UPDATE branches SET show=substr(show,1,length(show)-1)||'F' WHERE id=?",(mid,)); con.commit(); con.close()
  setGUI(w, showHidden='No', imageSizeDetails='300', projectItemHeight='200', spellcheckLanguage='Deutsch (de)', autosave='Yes', checkForUpdates='No',
         loggingLevel='ERROR', maxUploadSize='50 MB', maxExtractionDuration='10 sec', maxExtractionMetadataSize='32 kB', scanExcludePatterns='*.skip, private')
  g=conf()['GUI']; print('saved', g)
  t,n=openTable(comm,w,'measurement'); print('showHidden=No, same session: rows', n, 'showAll', t.showAll)
  be=comm.backendThread.worker.backend
  print('backend live: limits', be.extractors.timeoutSeconds, be.extractors.metadataLimit, 'upload', be.configuration['GUI']['maxUploadSize'], 'excl', be.configuration['scanExcludePatterns'])
  print('logging level in session', logging.getLogger().level)
  # upload size
  from pasta_eln.backend_worker.elab_ftw_sync import Pasta2Elab
  p=Pasta2Elab.__new__(Pasta2Elab); p.backend=be
  big=TMP/'big.bin'
  for mb in (40,60):
    with open(big,'wb') as f: f.truncate(mb*2**20)
    print('  upload', mb, 'MB allowed', p.rawDataUploadAllowed(big,'x'))
  # form: image size, autosave, spell language
  png,=[i for i, in db("SELECT id FROM main WHERE name='simple.png'")][:1]
  def f(d):
    from PySide6.QtWidgets import QLabel
    print('image px', [ (l.pixmap().width(),l.pixmap().height()) for l in d.findChildren(QLabel) if l.pixmap() and not l.pixmap().isNull() and l.pixmap().width()>60])
    c=d.textEdit_comment; print('spell: Haus', c.checker.unknown(['Haus']), 'house', c.checker.unknown(['house']))
    c.setPlainText('AUTOSAVE TEXT'); d.checkThreadTimer.setInterval(100); wait(ms=500)
    print('autosave file', (HOME/'.pastaELN.temp').is_file() and 'AUTOSAVE' in (HOME/'.pastaELN.temp').read_text()); d.reject()
  formOf(comm,png,f)
  # detailsLevel Advanced: attachment section
  dev,=[i for i, in db("SELECT id FROM main WHERE name='Big instrument'")]
  from pasta_eln.ui.details.context import DetailContext, DetailOrigin
  import inspect
  comm.changeDetails.emit(DetailContext(docID=dev, origin=DetailOrigin.TABLE) if 'docID' in inspect.signature(DetailContext).parameters else DetailContext(dev)); wait(ms=600)
  from PySide6.QtWidgets import QPushButton
  att=lambda: any(b.text()=='Attachments' and b.isVisible() for b in w.findChildren(QPushButton))
  print('Advanced -> attachments shown', att())
  setGUI(w, detailsLevel='Default'); comm.changeDetails.emit(DetailContext(docID=dev, origin=DetailOrigin.TABLE)); wait(ms=600); print('Default -> attachments shown', att())
  # scan exclusions
  proj,ppath=db("SELECT main.id, branches.path FROM main JOIN branches ON main.id=branches.id WHERE main.type LIKE 'x0%'")[0]
  P=DATA/ppath; (P/'private').mkdir(); (P/'private'/'a.txt').write_text('1'); (P/'b.skip').write_text('2'); (P/'c.txt').write_text('3 c')
  comm.changeProject.emit(proj,''); wait(ms=800)
  from pasta_eln.ui.project.project_leaf_renderer import ProjectLeafRenderer
  r=w.findChildren(ProjectLeafRenderer)[-1]; print('project heights max', max(v['size'].height() for v in r.docs.values() if 'size' in v))
  from pasta_eln.backend_worker.worker import Task
  from pasta_eln.ui.message_dialog import MessageDialog
  done=[]; on_modal(lambda d:(done.append(d.messageText[:150]),click(d.okButton)),MessageDialog,timeout=30)
  comm.uiRequestTask.emit(Task.SCAN, {'docID':proj,'folderID':proj}) ; wait(lambda:done,25); print(done)
  print('scan found', [i for i, in db("SELECT path FROM branches WHERE path LIKE '%private%' OR path LIKE '%b.skip' OR path LIKE '%c.txt'")])
  close_app(comm,w); comm,w=open_app()
  t,n2=openTable(comm,w,'measurement'); print('showHidden=No after restart: rows', n2, 'of', db("SELECT count(*) FROM main WHERE type LIKE 'measurement%'"), 'showAll', t.showAll, 'uiState', conf()['uiState']['showHiddenListItems'])
  finish(comm,w)
if __name__=='__main__': main()
