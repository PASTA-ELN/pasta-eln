from common import *
import json
from pasta_eln.ui.workplan_creator.workplan_creator_dialog import WorkplanCreatorDialog
from pasta_eln.ui.workplan_creator.procedure_list_item import ProcedureListItem
from pasta_eln.ui.workplan_creator.workplan_list_item import WorkplanListItem
from pasta_eln.ui.table.table import TableView, Command
P={}
def setup(comm,w,extra=()):
  "open workplans table of the example project"
  pid=db("select id from main where type='x0'")[0][0]
  from pasta_eln.backend_worker.worker import Task
  for t,n,c in (('sample','S one',''),('sample','S two',''),*extra):
    comm.uiRequestTask.emit(Task.ADD_DOC,{'hierStack':[pid],'docType':t,'doc':{'name':n,'content':c,'comment':'c '+n}}); settle()
  comm.projectID=pid; comm.changeTable.emit('workflow/workplan',pid,''); settle(); settle()
  t=next(x for x in w.findChildren(TableView) if x.isVisible()); print('table',t.docType); return t
def create(t,handler):
  done=[]
  def h(d): settle(); handler(d); done.append(1); d.isVisible() and d.close()
  on_modal(h,WorkplanCreatorDialog); b=[x for x in t.findChildren(QPushButton) if x.isVisible()]; add=[x for x in b if x.text()=='New item' or 'dd' in x.toolTip() or 'ew ' in x.toolTip()]; assert add,[(x.text(),x.toolTip()) for x in b]; click(add[0]); settle(); assert done,[(x.text(),x.toolTip()) for x in b]
def procs(d): return [i for i in d.findChildren(ProcedureListItem)]
def vis(d): return [i.title for i in procs(d) if i.isVisible()]
def items(d): 
  L=d.rightMainWidget.workplanLayout; return [i for i in (L.itemAt(k).widget() for k in range(L.count())) if isinstance(i,WorkplanListItem) and not i.isHidden()]
def pick(d,name): click(next(i for i in procs(d) if i.title==name),QPoint(3,3)); settle()
def form(d):
  f=d.centerMainWidget.parameterForm; r={}
  for i in range(3,f.rowCount()):
    a,b=f.itemAt(i,QFormLayout.LabelRole),f.itemAt(i,QFormLayout.FieldRole)
    if a and b and isinstance(b.widget(),QLineEdit): r[a.widget().text()]=b.widget()
  return r
def save(d,name): inp(name); click(d.rightMainWidget.saveButton); settle()
def plans(): return db("select id,name,content from main where type like 'workflow/workplan%'")
X=[('workflow/procedure','Alpha','# A\n- |temp|20|\n- |time|5|\n'),('workflow/procedure','Beta','# B\n- |temp|99|\n')]
def basic(comm,w):
  t=setup(comm,w,X)
  def h(d):
    print(d.windowTitle(),vis(d)); c=d.centerMainWidget; pick(d,'Alpha'); print('header',c.headerLabel.text(),'|',c.shortDesc.text(),'|',c.description.toPlainText(),{k:v.placeholderText() for k,v in form(d).items()},[c.sampleBox.itemText(i) for i in range(c.sampleBox.count())])
    QTest.keyClicks(form(d)['temp'],'25'); c.sampleBox.setCurrentText('S two'); click(c.addToWorkplanButton); settle(); pick(d,'Beta'); print(form(d).keys()); click(c.addToWorkplanButton); settle(); print([(i.title,i.sample,i.parameters) for i in items(d)]); shot(d,'editors_workplan')
    click(items(d)[0],QPoint(40,20)); settle(); print('reselected',c.headerLabel.text(),c.sampleBox.currentText(),{k:v.text() for k,v in form(d).items()}); c.sampleBox.setCurrentText('S one'); e=form(d)['time']; QTest.keyClicks(e,'7'); print([(i.title,i.sample,i.parameters) for i in items(d)])
    inp('p0',ok=False); click(d.rightMainWidget.saveButton); settle(); print('cancelled',len(plans())); save(d,'myplan'); print('after save visible',d.isVisible(),'entries',len(items(d)))
  create(t,h); print(plans()); print('table shows',[list(t.data['name'])])
def search(comm,w):
  t=setup(comm,w,X)
  def h(d):
    s=d.leftMainWidget.searchbar; print([(i.title,i.tags) for i in procs(d)])
    for q in ('alpha','ALP','a','zzz','#','#none','alpha,beta','al, ph'):
      s.clear(); d.leftMainWidget.filterItems(''); QTest.keyClicks(s,q); wait(ms=100); print(repr(q),vis(d))
    QTest.keyClicks(s,''); s.findChild(QToolButton) and click(s.findChild(QToolButton)); wait(ms=200); print('clear button -> text',repr(s.text()),vis(d))
  create(t,h)
def full(): 
  "newest workplan: complete content from disk / db"
  r=[]
  for i,n,c in plans():
    if n=='workplan.py': continue
    p=db('select path from branches where id=?',(i,)); q=[x[0] for x in p]; r.append((n,q,len(c),c[-60:]))
    for x in q:
      if x and (DATA/x).is_file(): r.append(('FILE',(DATA/x).read_text()))
  return r
class Ev:
  def __init__(s,src,y): s.src,s.y=src,y
  def source(s): return s.src
  def position(s): return QPoint(5,s.y)
  def acceptProposedAction(s): pass
  def ignore(s): print('ignored')
def fill(d,*names):
  for n in names: pick(d,n); click(d.centerMainWidget.addToWorkplanButton); settle()
def st(d): return [(i.title,i.sample,i.parameters) for i in items(d)]
def defaults(comm,w):
  "add without typing parameters: placeholders/tooltips show the defaults"
  t=setup(comm,w,X)
  def h(d): pick(d,'Alpha'); print(form(d)['temp'].toolTip()); fill(d,'Alpha'); save(d,'defs')
  create(t,h); [print(x) for x in full()]
def order(comm,w):
  t=setup(comm,w,X)
  def h(d):
    fill(d,'Alpha'); 
    pick(d,'Beta'); QTest.keyClicks(form(d)['temp'],'1'); click(d.centerMainWidget.addToWorkplanButton); settle(); pick(d,'procedure.md'); click(d.centerMainWidget.addToWorkplanButton); settle(); print([x[0] for x in st(d)])
    i=items(d); i[0].dropEvent(Ev(i[2],2)); settle(); print('3rd above 1st',[x[0] for x in st(d)]); i=items(d); i[2].dropEvent(Ev(i[0],i[2].height()-2)); settle(); print('1st below last',[x[0] for x in st(d)]); i=items(d); i[1].dropEvent(Ev(i[1],2)); settle(); print('on itself',[x[0] for x in st(d)])
    i=items(d); click(i[0],QPoint(40,20)); settle(); print('active',d.centerMainWidget.headerLabel.text()); click(items(d)[0].deleteButton); settle(); print('removed',st(d)); shot(d,'editors_wp_removed'); 
    d.centerMainWidget.sampleBox.setCurrentText('S one'); [e.setText('x') for e in form(d).values()]; print('edit after remove',st(d)); save(d,'ordered')
  create(t,h); [print(x) for x in full()]
def crosstalk(comm,w):
  "several items with the same procedure: edit one, others unchanged"
  t=setup(comm,w,X)
  def h(d):
    c=d.centerMainWidget; fill(d,'Alpha','Alpha','Beta'); 
    for k in (0,1,0,2,1): click(items(d)[k],QPoint(40,20)); settle()
    c.sampleBox.setCurrentText('S two'); form(d)['temp'].setText('77'); print('only item 1 changed',st(d)); click(items(d)[2],QPoint(40,20)); settle(); print(c.sampleBox.currentText()); c.sampleBox.setCurrentText('S one'); print('only 2',st(d)); pick(d,'Alpha'); c.sampleBox.setCurrentText('S two'); form(d)['temp'].setText('5'); print('left-side edits do not change items',st(d))
    for k in (0,1): click(items(d)[k],QPoint(40,20))
    settle(); c.sampleBox.setCurrentText('S one'); print('rapid: only item 1 -> S one',st(d)); click(items(d)[2],QPoint(40,20)); settle(); c.sampleBox.setCurrentText('Example sample'); print('then only item 2 -> Example sample',st(d))
  create(t,h)
def rapid(comm,w):
  "click two procedures quickly after each other"
  t=setup(comm,w,X)
  def h(d):
    a,b=[next(i for i in procs(d) if i.title==n) for n in('Alpha','Beta')]; pick(d,'procedure.md'); click(a,QPoint(3,3)); click(b,QPoint(3,3)); settle(); settle(); c=d.centerMainWidget; print('header',c.headerLabel.text(),'|',c.description.toPlainText()[:50].replace(chr(10),'/'),'|',{k:v.placeholderText() for k,v in form(d).items()}); shot(d,'editors_rapid')
    click(c.addToWorkplanButton); settle(); settle(); print(st(d))
  create(t,h)
def nosample(comm,w):
  "sample subtypes; no text; other project-less"
  t=setup(comm,w,[*X,('sample/x','Sub sample','')])
  def h(d): pick(d,'Alpha'); c=d.centerMainWidget; print([c.sampleBox.itemText(i) for i in range(c.sampleBox.count())]); print('tags/desc',c.shortDesc.text()); save(d,''); 
  create(t,h); [print(x) for x in full()]
  print('hidden/all',db("select name,type from main where type like 'sample%'"))
def noproject(comm,w):
  t=setup(comm,w,X); comm.projectID=''; comm.changeTable.emit('workflow/workplan','',''); settle(); settle(); t=next(x for x in w.findChildren(TableView) if x.isVisible())
  def h(d): print(d.windowTitle(),vis(d)); fill(d,'Alpha'); save(d,'noproj')
  create(t,h); [print(x) for x in full()]; print(db("select stack,path from branches where id in (select id from main where name='noproj')"))
def tagsearch(comm,w):
  t=setup(comm,w,X)
  def h(d):
    s=d.leftMainWidget.searchbar
    for q in ('#v1,#none','#none,#v1','#v1,alpha','alpha,#v1'): s.clear(); d.leftMainWidget.filterItems(''); QTest.keyClicks(s,q); print(q,vis(d))
  create(t,h)
def truncate(comm,w):
  "two procedures -> saved JSON must be complete, after restart"
  t=setup(comm,w,X)
  def h(d): fill(d,'Alpha','Beta'); save(d,'twosteps')
  create(t,h); close_app(comm,w); comm2,w2=open_app(); c=[x[2] for x in plans() if x[1]=='twosteps'][0]; print(len(c),repr(c))
  try: json.loads(c); print('valid json')
  except Exception as e: print('INVALID',e)
  print('on disk:',[str(p) for p in DATA.rglob('*') if p.is_file() and p.suffix!='.db' and 'twosteps' in p.read_text(errors='ignore')]); print('raw db bytes contain Beta step:',db("select count(*) from main where content like '%'||(select id from main where name='Beta')||'%'")); comm2.shutdownBackendThread()
if __name__=='__main__': run(globals())
