from common import *
import zipfile, json
from pasta_eln.ui.data_hierarchy.doc_types_eln import DocTypeSelectDialog, DocTypeImportDialog
from pasta_eln.ui.message_dialog import MessageDialog
F=str(TMP/'t.eln'); MSG=[]
def okmsg(): on_modal(lambda m:(MSG.append([l.text() for l in m.findChildren(QLabel) if l.text()]+[x.toPlainText() for x in m.findChildren(QTextEdit)]),m.accept()),MessageDialog)
def export(d,types_,ok=True):
  def s(q):
    print('preselected',[q.listW.item(i).text() for i in range(q.listW.count()) if q.listW.item(i).checkState()==Qt.Checked],'of',q.listW.count())
    for i in range(q.listW.count()): q.listW.item(i).setCheckState(Qt.Checked if q.listW.item(i).data(Qt.UserRole) in types_ else Qt.Unchecked)
    if not types_: okmsg()
    q.findChild(QDialogButtonBox).button(QDialogButtonBox.Ok if ok else QDialogButtonBox.Cancel).click()
    if not types_: print('empty: still open',q.isVisible()); q.reject()
  on_modal(s,DocTypeSelectDialog); (types_ and ok) and QTimer.singleShot(1300,okmsg); click(btn(d,tip='Export item types as ELN file')); wait(ms=2500)
def imp(d,actions,ok=True,confirm=None):
  FILES.append((F,''))
  def s(q):
    print('table',[[q.table.item(r,c).text() for c in range(3)]+[[q.comboBoxes[r].itemText(k) for k in range(q.comboBoxes[r].count())]] for r in range(q.table.rowCount())]); shot(q,'editors_import')
    for r,e in enumerate(q.comparison):
      if e['docType'] in actions: i=q.comboBoxes[r].findText(actions[e['docType']]); assert i>=0; q.comboBoxes[r].setCurrentIndex(i)
    if confirm: answer(confirm)
    if ok: QTimer.singleShot(900,okmsg)
    btn(q,'Import' if ok else 'Cancel').click()
    if confirm==QMessageBox.No: print('replace refused, open:',q.isVisible()); q.reject()
  on_modal(s,DocTypeImportDialog); click(btn(d,tip='Import item types from ELN file')); settle(); settle()
def nodes(): 
  z=zipfile.ZipFile(F); g=json.loads(z.read(next(n for n in z.namelist() if n.endswith('ro-crate-metadata.json'))))['@graph']
  return [n for n in g if n['@type'] in('DefinedTermSet','DefinedTerm')]
def exp(comm,w):
  def h(d):
    sel(d,'sample'); t=tab(d,'default'); cell(t,row(t,'chemistry'),2,'mol'); FILES.append((F,'')); export(d,['sample','workflow/procedure'])
    print([ (n['@type'],n.get('name'),n.get('unitText')) for n in nodes()]); export(d,[]); print(MSG,'files',CALLS); btn(d,'Cancel').click()
  opened(w,h); print(schema('sample')[2])
def roundtrip(comm,w):
  a=(schema('sample'),types()[3])
  def h(d):
    sel(d,'sample'); FILES.append((F,'')); export(d,['sample']); answer(); click(btn(d,tip='Remove item type')); settle(); print('deleted',schema('sample')); imp(d,{}); print('combo',d.selectDocType.currentText(),d.selectDocType.findData('sample')); sel(d,'sample'); print(tabs(d)); btn(d,'Save').click()
  opened(w,h); print(a==(schema('sample'),next(t for t in types() if t[0]=='sample')),MSG); print(schema('sample'),types()[-1])
def merge(comm,w):
  def h(d):
    sel(d,'sample'); FILES.append((F,'')); export(d,['sample']); t=tab(d,'default'); cc(t,row(t,'qrCodes'),7); cell(t,t.rowCount()-1,0,'own'); cell(t,row(t,'chemistry'),2,'mol')
    imp(d,{},ok=False); print('cancel',names(tab(d,'default')),schema('sample')[2:5]); imp(d,{'sample':'Add missing fields'}); print('merged',names(tab(d,'default'))); print(schema('sample')); 
    imp(d,{'sample':'Replace'},confirm=QMessageBox.No); print('refused',names(tab(d,'default')))
    imp(d,{'sample':'Replace'},confirm=QMessageBox.Yes); print('replaced',names(tab(d,'default'))); btn(d,'Save').click()
  opened(w,h); print(schema('sample')); print(MSG); print([c for c in CALLS if c[0]=='QMessageBox'])
def bad(comm,w):
  open(F,'w').write('nope')
  def h(d):
    FILES.append((F,'')); okmsg(); click(btn(d,tip='Import item types from ELN file')); settle(); click(btn(d,tip='Import item types from ELN file')); btn(d,'Cancel').click()
  a=types(); opened(w,h); print(MSG,a==types())
if __name__=='__main__': run(globals())
