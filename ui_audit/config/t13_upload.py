from cfg import *
import zipfile
def main():
  comm,w=start(); from pasta_eln.configuration_file import saveConfiguration
  from pasta_eln.ui.repositories.upload_gui import UploadGUI
  proj=db("SELECT id FROM main WHERE type='x0'")[0][0]; reqs=[]; st={'dep':201}
  def srv(m,u,**k):
    reqs.append((m,u,k.get('json')))
    if k.get('files'):
      f=k['files']['file']; f=f[1] if isinstance(f,tuple) else f; (TMP/'up.eln').write_bytes(f.read())
    if u.endswith('/api/deposit/depositions'): return Resp(st['dep'],{'id':7},'denied' if st['dep']!=201 else '')
    if u.endswith('/files'): return Resp(201,{})
    if u.endswith('/actions/publish'): return Resp(202,{'doi':'10.5/7','doi_url':'https://doi.org/10.5/7'})
    if u.endswith('/datasets'): return Resp(201,{'data':{'persistentId':'doi:1/2'}})
    if u.endswith(':publish'): return Resp(200,{'data':{'protocol':'doi','authority':'10.7','identifier':'X','persistentUrl':'https://doi.org/10.7/X'}})
    if u.endswith('/add'): return Resp(200,{'data':{}})
    return Resp(404,{})
  RESPONDER['http']=srv
  def upload(handler):
    from pasta_eln.ui.message_dialog import MessageDialog
    seen=[]; n=len(ERRORS)
    def h(d):
      wait(lambda: len(d.allCheckboxes)>0); handler(d); 
      if d.isVisible(): print('  dialog still open', newErr(n)); d.close()
      else:
        on_modal(lambda m:(seen.append(m.messageText),click(m.okButton)),MessageDialog,timeout=20)
    on_modal(h,UploadGUI); w.menuBar(); 
    pm=next(a.menu() for a in w.menuBar().actions() if a.text()=='&Project'); menu(pm,'Upload project'); wait(lambda:seen or not True,20) if handler.__name__!='cancel' else settle(); print('  report:', [s[:250] for s in seen], newErr(n))
  def names(p=None): 
    z=zipfile.ZipFile(TMP/'up.eln'); g=json.loads(z.read(next(n for n in z.namelist() if n.endswith('ro-crate-metadata.json'))))['@graph']; return [x['name'] for x in g if x.get('genre')]+sorted(n.split('/')[-1] for n in z.namelist() if n.split('/')[-1] and 'ro-crate' not in n)
  comm.changeProject.emit(proj,''); settle(); print('projectID', bool(comm.projectID))
  def cancel(d): print('0 no repository configured: buttons', [b.text() for b in d.findChildren(__import__('PySide6.QtWidgets').QtWidgets.QPushButton)]); click(btn(d,'Cancel'))
  upload(cancel)
  c=comm.configuration; c['authors'][0]|={'first':'Ada','last':'Lovelace','email':'a@b.c','orcid':'1'}; c['authors'][0]['organizations']=[{'organization':'FZJ','rorid':''}]
  recovery(); c['repositories']={'zenodo':{'url':'https://zenodo.org','key':'Z'},'dataverse':{'url':'https://dv.org','key':'D','dataverse':'dvB'}}; saveConfiguration(c)
  def cancel(d): d.leCategory.setText('CANCELLED'); shot(d,'config_upload'); print('1 shows', d.leTitle.text(), '|', d.leDescription.text(), '|', d.leKeywords.text(), '|', d.leAdditional.text(), [(x.text(),x.isChecked()) for x in d.allCheckboxes]); click(btn(d,'Cancel'))
  upload(cancel); print('1 cancel: file', 'CANCELLED' in json.dumps(raw()), 'http', reqs)
  def z(d): d.leTitle.setText('My title'); d.leKeywords.setText('k1, k2,'); d.leCategory.setText('comm1'); d.leAdditional.setText('{"notes":"N"}'); click(btn(d,'Upload to Zenodo'))
  upload(z); print('2 zenodo', reqs[0][1], reqs[0][2]); print('2 ELN, all boxes checked, items:', names()); print('2 file', {k:v for k,v in conf()['repositories'].items() if k in('category','additional')}, 'project', db("SELECT key,value FROM properties WHERE key LIKE '%repository%'"))
  # reference: menu export of the project
  FILES.append((str(TMP/'ref.eln'),'')); from pasta_eln.ui.message_dialog import MessageDialog
  seen=[]; on_modal(lambda m:(seen.append(1),click(m.okButton)),MessageDialog,timeout=20); menu(next(a.menu() for a in w.menuBar().actions() if a.text()=='&Project'),'Export project'); settle(); wait(ms=1500); shutil.copy(TMP/'ref.eln',TMP/'up.eln'); print('  reference Export project as ELN:', names())
  reqs.clear()
  def dv(d): print('3 category remembered', d.leCategory.text(), d.leAdditional.text()); d.leTitle.setText('My title'); d.leAdditional.setText('{}'); d.leDescription.setText('My description'); click(btn(d,'Upload to Dataverse'))
  upload(dv); print('3 dataverse', [r[:2] for r in reqs]); j=json.dumps(reqs[0][2]); print('3 sent json (len %d)'%len(j), j[:600]); print('  contains title/description/author:', 'My title' in j, 'My description' in j, 'Lovelace' in j)
  def bad(d): d.leAdditional.setText('{bad'); click(btn(d,'Upload to Zenodo'));
  def cancel(d): bad(d)
  print('4 invalid additional'); upload(cancel)
  st['dep']=400; print('5 server refuses'); upload(lambda d: click(btn(d,'Upload to Zenodo')))
  st['dep']=201; c['authors'][0]['organizations']=[]; print('6 author without organisation'); upload(lambda d: click(btn(d,'Upload to Zenodo')))
  finish(comm,w)
if __name__=='__main__': main()
