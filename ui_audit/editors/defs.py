from common import *
from pasta_eln.ui.definitions.editor import Editor
from pasta_eln.ui.definitions.terminology_lookup_dialog import TerminologyLookupDialog
from pasta_eln.ui.message_dialog import MessageDialog
import pandas as pd
D='Definitions editor'
F=str(TMP/'d.csv')
def alld(): return sorted(db('select * from definitions')), sorted(db('select docType,PURL,title from docTypes'))
def diff(a,b): return [x for i in (0,1) for x in b[i] if x not in a[i]],[x for i in (0,1) for x in a[i] if x not in b[i]]
def op(w,h): opened(w,h,D,Editor)
def edit(comm,w):
  a=alld()
  def h(d):
    t=d.table; print(t.rowCount(), dump(t)[:3], dump(t)[-3:]); print('key editable',cell(t,row(t,'.vendor'),0,'zz'))
    cell(t,row(t,'.vendor'),1,'Which vendor'); cell(t,row(t,'.vendor'),2,'http://a.b/c'); cell(t,row(t,'sample'),1,'Probes'); cell(t,row(t,'sample'),2,'http://s'); shot(d,'editors_defs')
    cc(t,row(t,'.vendor'),3); print([c for c in CALLS if c[0]=='openUrl']); cc(t,row(t,'.status'),3); print(len([c for c in CALLS if c[0]=='openUrl'])); btn(d,'Save').click()
  op(w,h); print('diff',diff(a,alld())); settle(); print('GUI title',comm.docTypesTitles['sample'],[x.text() for x in w.findChildren(QAction) if x.text() in('Samples','Probes')])
def cancel(comm,w):
  a=alld()
  def h(d): t=d.table; cell(t,row(t,'.vendor'),1,'Which vendor'); btn(d,'Cancel').click()
  op(w,h); print('unchanged',a==alld())
def noop(comm,w):
  a=alld()
  def h(d): btn(d,'Save').click()
  op(w,h); print(diff(a,alld()))
def csv(comm,w):
  a=alld()
  def h(d):
    t=d.table; cell(t,row(t,'.vendor'),1,'edited, "q"'); cell(t,row(t,'.vendor'),2,'http://v'); FILES.append((F,'')); btn(d,'Export definitions as CSV').click(); btn(d,'Cancel').click()
  op(w,h); x=pd.read_csv(F); print(x.columns.tolist(),len(x),x[x.key=='.vendor'].values.tolist(),'unchanged',a==alld())
  def h(d): FILES.append((F,'')); btn(d,'Import CSV file').click(); settle(); print(d.table.rowCount()); btn(d,'Save').click()
  op(w,h); print('diff',diff(a,alld()))
def csvpart(comm,w):
  "import a file holding one row, after an unsaved edit; then new key; then invalid file"
  a=alld(); open(F,'w').write('key,description,PURL,defType\n.chemistry,Chem!,http://c,attribute\n.brandnew,New,http://n,attribute\nnewtype,News,http://n,class\n')
  def h(d):
    t=d.table; n=t.rowCount(); cell(t,row(t,'.vendor'),1,'unsaved'); FILES.append((F,'')); btn(d,'Import CSV file').click(); settle(); print(n,'->',t.rowCount(),dump(t)); btn(d,'Save').click()
  op(w,h); print('diff',diff(a,alld()))
  open(F,'w').write('key,PURL\na,b\n')
  def h(d): FILES.append((F,'')); answer(QMessageBox.Ok); btn(d,'Import CSV file').click(); btn(d,'Import CSV file').click(); btn(d,'Export definitions as CSV').click(); btn(d,'Cancel').click()
  op(w,h); print(CALLS)
class R:
  def __init__(s,j,c=200): s.j,s.status_code,s.reason,s.text=j,c,'r','t'
  def json(s): return s.j
def web(m,u,**k):
  q=k.get('params') or {}
  if 'wikipedia' in u: return R({'pages':[{'id':12,'description':'wp '+q['q']},{'id':13,'description':'Topics referred to by the same term'},{'id':14,'description':None}]})
  if 'wikidata' in u: return R({'search':[{'concepturi':'http://www.wikidata.org/entity/Q1','display':{'description':{'value':'wd '+str(q.get('search'))}}}]})
  if 'ebi' in u: return R({'response':{'docs':[{'iri':'http://ols/1','description':['ols one','two']}]}})
  return R({'response':{'docs':[{'iri':'http://tib/1','description':['tib'],'ontology_name':'zz'},{'iri':'http://tib/2','description':['dup'],'ontology_name':'uo'}]}})
def look(comm,w):
  a=alld(); RESPONDER['http']=web
  def h(d):
    t=d.table
    def q(l):
      print('term',l.terminologyLineEdit.text(),[(c.text(),c.toolTip()) for c in l.resultCheckboxes],l.searchProgressBar.value()); shot(l,'editors_lookup'); n=len(CALLS); l.activateWindow(); l.terminologyLineEdit.setFocus(); l.terminologyLineEdit.selectAll(); QTest.keyClicks(l.terminologyLineEdit,'steel'); QTest.keyClick(l.terminologyLineEdit,Qt.Key_Return); settle(); print('Enter: http calls',len([c for c in CALLS[n:] if c[0]=='http']),'open',l.isVisible(),[c.text() for c in l.resultCheckboxes])
      if l.isVisible(): click(l.searchButton); settle(); [l.resultCheckboxes[i].click() for i in (0,2)]; btn(l,'Use selected identifiers').click()
    on_modal(q,TerminologyLookupDialog); cc(t,row(t,'.vendor'),4); settle(); wait(lambda: not (d.terminologyDialog and d.terminologyDialog.isVisible())); print(dump(t)[row(t,'.vendor')])
    on_modal(lambda l:(l.resultCheckboxes[0].click(),btn(l,'Cancel').click()),TerminologyLookupDialog); cc(t,row(t,'sample'),4); settle();settle(); print('cancel',dump(t)[row(t,'sample')])
    on_modal(lambda l:btn(l,'Use selected identifiers').click(),TerminologyLookupDialog); cc(t,row(t,'sample'),4); settle();settle(); print('none selected',dump(t)[row(t,'sample')])
    cc(t,row(t,'.vendor'),3); print([c for c in CALLS if c[0]=='openUrl']); btn(d,'Save').click()
  op(w,h); print('diff',diff(a,alld()))
def offline(comm,w):
  def h(d):
    t=d.table
    def q(l): print('results',len(l.resultCheckboxes),'progress',l.searchProgressBar.value(),'console visible',l.errorConsole.isVisible(),repr(l.errorConsole.toPlainText())); shot(l,'editors_offline'); l.terminologyLineEdit.clear(); answer(QMessageBox.Ok); click(l.searchButton); btn(l,'Cancel').click()
    on_modal(q,TerminologyLookupDialog); cc(t,row(t,'.vendor'),4); settle();settle(); btn(d,'Cancel').click()
  op(w,h); print([c for c in CALLS if c[0]=='QMessageBox'])
def addon(comm,w):
  a=alld(); RESPONDER['http']=web
  def h(d): print('button present by default',[b.text() for b in d.findChildren(QPushButton)]); btn(d,'Cancel').click()
  op(w,h)
  p=Path(comm.addOnPath); print(p); src=(p/'definition_autofill.py').read_text() if (p/'definition_autofill.py').exists() else (AUDIT/'repo/pasta_eln/add_ons/definition_autofill.py').read_text()
  n=TMP/'addons'; n.mkdir(); (n/'definition_autofill.py').write_text(src.replace("# description  =","description  =")); comm.addOnPath=str(n)
  comm.configuration['projectGroups'][comm.projectGroup].setdefault('addOns',{})['definition']={'definition_autofill':'x'}
  def h(d):
    t=d.table; cell(t,row(t,'.vendor'),1,'unsaved label'); cell(t,row(t,'.status'),2,'http://mine'); btn(d,'Autofill PURL').click(); settle(); print('vendor',dump(t)[row(t,'.vendor')],'status',dump(t)[row(t,'.status')],'sample',dump(t)[row(t,'sample')]); btn(d,'Save').click()
  op(w,h); print('diff',[x for x in diff(a,alld())[0]][:6])
def look2(comm,w):
  a=alld(); RESPONDER['http']=web
  def h(d):
    t=d.table
    def q(l):
      l.terminologyLineEdit.selectAll(); QTest.keyClicks(l.terminologyLineEdit,'steel'); click(l.searchButton); settle(); print([c.text() for c in l.resultCheckboxes]); [l.resultCheckboxes[i].click() for i in (0,2)]; l.resultCheckboxes[0].click(); l.resultCheckboxes[1].click(); click(btn(l,'Use selected identifiers'))
    on_modal(q,TerminologyLookupDialog); cc(t,row(t,'.vendor'),4); settle(); settle(); print(dump(t)[row(t,'.vendor')]); cc(t,row(t,'.vendor'),3); print([c for c in CALLS if c[0]=='openUrl'])
    def q(l): l.activateWindow(); l.terminologyLineEdit.setFocus(); l.terminologyLineEdit.selectAll(); QTest.keyClicks(l.terminologyLineEdit,'steel'); QTest.keyClick(l.terminologyLineEdit,Qt.Key_Return); settle(); print('open after Enter',l.isVisible())
    on_modal(q,TerminologyLookupDialog); print('before',dump(t)[row(t,'sample')]); cc(t,row(t,'sample'),4); settle(); settle(); print('after',dump(t)[row(t,'sample')]); btn(d,'Save').click()
  op(w,h); print('diff',diff(a,alld()))
def duptitle(comm,w):
  "give a type the label of another type / empty label"
  def h(d): t=d.table; cell(t,row(t,'sample'),1,'Devices'); cell(t,row(t,'measurement'),1,''); btn(d,'Save').click()
  op(w,h); print(alld()[1]); close_app(comm,w); comm2,w2=open_app()
  def h(d): sel(d,'sample'); print('selected sample -> edits',d.docType,names(d.tabW.widget(0))); sel(d,'measurement'); print('selected measurement -> edits',d.docType,names(d.tabW.widget(0))); btn(d,'Cancel').click()
  opened(w2,h); comm2.shutdownBackendThread()
if __name__=='__main__': run(globals())
