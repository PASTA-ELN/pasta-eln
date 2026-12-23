from cfg import *
T='Repository'
def typ(x,s): x.setFocus(); x.selectAll(); QTest.keyClick(x,Qt.Key_Delete); QTest.keyClicks(x,s)
ZK='z'*60; DK='12345678-1234-1234-1234-123456789012'
SW='''<service xmlns="http://www.w3.org/2007/app" xmlns:atom="http://www.w3.org/2005/Atom"><workspace><collection href="https://d/x/dvA"><atom:title>Alpha</atom:title></collection><collection href="https://d/x/dvB"><atom:title>Beta</atom:title></collection></workspace></service>'''
def main():
  comm,w=start(); rep=lambda: conf()['repositories']; from pasta_eln.configuration_file import saveConfiguration
  st={'tok':200}
  def srv(m,u,**k):
    if 'info/version' in u: return Resp(200,{'data':{'version':'6'}})
    if 'users/token' in u: return Resp(st['tok'],{})
    if 'service-document' in u: return Resp(200,None,SW)
    return Resp(200,{})
  RESPONDER['http']=srv
  ok=lambda b: 'green' if '#00FF00' in b.styleSheet() else 'red' if 'FF0000' in b.styleSheet() else 'none'
  from PySide6.QtWidgets import QLineEdit
  # 1 zenodo typed, not verified, Save
  def h(d,t):
    print('fresh', t.urlZenodo.text(), repr(t.dvDataverse.currentText())); typ(t.apiZenodo,ZK); n=t.apiZenodo.echoMode(); click(t.zenodoToggle); a=t.apiZenodo.echoMode(); click(t.zenodoToggle); print('eye', n,a,t.apiZenodo.echoMode())
    typ(t.apiDataverse,DK); click(t.dataverseToggle); print('eye dv', t.apiDataverse.echoMode()); typ(t.apiDataverse,''); click(btn(t,'Help')); print(CALLS[-1]); click(btn(t,'Save')); print('1 closed', not d.isVisible(), msgs())
  openConf(w,h,T); print('1 file after typing Zenodo key without Verify:', rep())
  # 2 reopen after that save
  n=len(ERRORS)
  def h(d,t):
    print('2 tab built', t is not None, newErr(n)); 
    if t is None: return
    m=len(CALLS); print('2 combo', repr(t.dvDataverse.currentText()))
    message(); typ(t.urlZenodo,'nourl'); click(t.zenodoButton); print('2 bad url', msgs()[-1], ok(t.zenodoButton)); message(); typ(t.urlZenodo,'https://zenodo.org'); typ(t.apiZenodo,'short'); click(t.zenodoButton); print('2 short key', msgs()[-1])
    RESPONDER['http']=None; m=len(CALLS); typ(t.urlZenodo,'https://does.not.exist'); typ(t.apiZenodo,ZK); click(t.zenodoButton); print('2 Zenodo verify, network down:', ok(t.zenodoButton), 'http calls', CALLS[m:]); RESPONDER['http']=srv
    recovery(); click(btn(t,'Save'))
  openConf(w,h,T); print('2 file', rep())
  # 3 dataverse
  def h(d,t):
    if t is None: print('3 tab not built'); return
    k=len(ERRORS); m=len(msgs()); RESPONDER['http']=None; typ(t.urlDatavese,'https://dv.org'); click(t.dataverseButton1); print('3 server unreachable:', ok(t.dataverseButton1), msgs()[m:], newErr(k)); RESPONDER['http']=srv
    click(t.dataverseButton1); print('3 server ok', ok(t.dataverseButton1)); st['tok']=401; message(); typ(t.apiDataverse,DK); click(t.dataverseButton2); print('3 key 401', ok(t.dataverseButton2), msgs()[-1]); st['tok']=200
    click(t.dataverseButton2); print('3 key ok', ok(t.dataverseButton2), [t.dvDataverse.itemText(i) for i in range(t.dvDataverse.count())]); t.dvDataverse.setCurrentIndex(1); click(btn(t,'Save'))
  openConf(w,h,T); print('3 file', rep()); good=rep(); shutil.copy(HOME/'.pastaELN.json',TMP/'good.json')
  # 4 reopen, save unchanged
  def h(d,t): print('4 reopen shows', t.dvDataverse.currentText(), t.apiDataverse.echoMode()); shot(d,'config_repo'); click(btn(t,'Save'))
  openConf(w,h,T); print('4 file after unchanged save', rep()['dataverse'])
  n=len(ERRORS)
  def h(d,t): print('4 reopen', t is not None, t and repr(t.dvDataverse.currentText()), newErr(n)); 
  openConf(w,h,T)
  # 5 cancel
  comm.configuration['repositories']=good; saveConfiguration(comm.configuration)
  def h(d,t): typ(t.urlDatavese,'https://zzz.org'); click(t.dataverseButton2); click(btn(t,'Cancel'))
  openConf(w,h,T); print('5 cancel same', rep()==good, comm.configuration['repositories']==good)
  # 6 verify again: preselects old?
  def h(d,t): print('6 before', t.dvDataverse.currentText()); click(t.dataverseButton2); print('6 after Verify selection', t.dvDataverse.currentText(), '(stored dvB)'); typ(t.urlZenodo,'https://changed.org'); click(btn(t,'Save'))
  openConf(w,h,T); print('6 file (zenodo url changed w/o verify)', rep())
  finish(comm,w)
if __name__=='__main__': main()
