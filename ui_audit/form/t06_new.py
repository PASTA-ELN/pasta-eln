from lib import *
def allids(): return {r[0] for r in db('SELECT id FROM main')}
def main():
  comm,w=start(); t=auto()
  def new(doc,fn,ms=900):
    b=allids(); r=opened(comm,doc,fn,ms); wait(ms=300)
    for i in allids()-b: print('  NEW',{k:str(v)[:120] for k,v in rec(i).items() if v not in('',[])})
    return r
  for dt in ('measurement','sample','workflow/procedure','device','device/extension','x0','-'):
    print('###',dt)
    def f(d):
      print(' ',d.windowTitle(),keys(d),'project:',d.projectComboBox.currentText(),'advanced rows',d.advancedSection.formL.rowCount())
      if 'name' in keys(d): typ(el(d,'name'),'new '+dt.replace('/',' '))
      QTest.keyClicks(el(d,'comment'),"it's");
      if 'content' in keys(d): QTest.keyClicks(el(d,'content'),'word '*80)
      for k,g in d.allUserElements:
        if g=='ComboBox': c=el(d,k); c.setFocus(); QTest.keyClick(c,Qt.Key_Down); print('  combo',k,c.count(),c.currentText())
        elif g=='LineEdit' and k!='name': typ(el(d,k),'7')
      save(d)
    new({'type':[dt],'_projectID':P},f)
  print('content length stored', db("SELECT name,length(content) FROM main WHERE name='new workflow procedure'"),'typed',len(('word '*80).strip()))
  print('### empty name'); new({'type':['sample'],'_projectID':P},lambda d:(save(d),wait(ms=400),click(d.cancelBtn)),1500)
  print('### unassigned')
  def f(d): more(d,'Show advanced'); typ(el(d,'name'),'free sample'); d.projectComboBox.setFocus(); QTest.keyClick(d.projectComboBox,Qt.Key_Home); print(d.projectComboBox.currentText()); save(d)
  new({'type':['sample'],'_projectID':P},f)
  F=nid('Data files'); print('### below folder'); new({'type':['sample'],'_hierStack':[P,F]},lambda d:(typ(el(d,'name'),'in folder'),save(d)))
  print('### name equal to an existing file: new procedure called procedure.md'); i=nid('procedure.md'); a=rec(i)
  new({'type':['workflow/procedure'],'_projectID':P},lambda d:(typ(el(d,'name'),'procedure.md'),QTest.keyClicks(el(d,'comment'),'brand new'),save(d))); print('  existing item',diff(a,rec(i)))
  finish(comm,w)
if __name__=='__main__': main()
