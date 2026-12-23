from cfg import *
def main():
  comm,w=start()
  from pasta_eln.configuration_file import saveConfiguration
  c=comm.configuration
  au=lambda: conf()['authors'][0]
  from PySide6.QtWidgets import QComboBox
  # 1 all fields, two organisations, via keyboard
  http=[]
  def resp(m,u,**k):
    http.append(u)
    if 'ror.org' in u: return Resp(200,{'names':[{'value':'FZJ','types':['acronym']},{'value':'Forschungszentrum','types':['ror_display','label']}]})
    return Resp(200,None,'<x><personal-details:given-names>Ada</personal-details:given-names><personal-details:family-name>Lovelace</personal-details:family-name></x>')
  RESPONDER['http']=resp
  def typ(x,s): click(x); x.selectAll(); QTest.keyClick(x,Qt.Key_Delete); QTest.keyClicks(x,s)
  def h(d,t):
    typ(t.userOrcid,'0000-0001-2345-6789'); click(t.userTitle); print('orcid fill', t.userFirst.text(), t.userLast.text())
    typ(t.userTitle,'Dr.'); typ(t.userEmail,'a@b.c')
    typ(t.userRorid,'02nv7yv05'); click(t.userTitle); print('ror fill', t.userOrg.text(), t.orgaCB.currentText())
    click(btn(t,'Add organization')); typ(t.userOrg,'Second'); click(btn(t,'Add organization')); typ(t.userOrg,'Third'); click(t.userTitle)
    print('combo', [t.orgaCB.itemText(i) for i in range(t.orgaCB.count())]); t.orgaCB.setCurrentIndex(0); print('back to first shows', t.userOrg.text(), t.userRorid.text()); click(btn(t,'Save'))
  openConf(w,h,'Author'); print('1 saved', au()); a1=au()
  print('backend has it', comm.backendThread.worker.backend.configuration['authors'][0]==a1)
  # 2 cancel: edit simple + orga; delete orga
  def h(d,t):
    print('reopen', t.userFirst.text(), [t.orgaCB.itemText(i) for i in range(t.orgaCB.count())])
    typ(t.userFirst,'XXX'); t.orgaCB.setCurrentIndex(1); click(btn(t,'Remove organization')); click(btn(t,'Cancel'))
  openConf(w,h,'Author'); print('2 after cancel: file same', au()==a1, 'memory same', comm.configuration['authors'][0]==a1)
  def h(d,t): print('  reopened after cancel:', [t.orgaCB.itemText(i) for i in range(t.orgaCB.count())]); click(btn(t,'Cancel'))
  openConf(w,h,'Author')
  close_app(comm,w); print('2 after closing the app: file same', au()==a1, [o['organization'] for o in au()['organizations']])
  c=conf(); c['authors']=[a1]; saveConfiguration(c)
  comm,w=open_app()
  # 3 delete first
  def h(d,t):
    print('3 fields before', t.orgaCB.currentText(), t.userOrg.text()); click(btn(t,'Remove organization')); settle()
    print('  after deletion of first', t.orgaCB.currentText(), '| org field', t.userOrg.text(), '| ror', t.userRorid.text()); click(btn(t,'Save'))
  openConf(w,h,'Author'); print('3 file', au()['organizations'])
  # 4 delete all, then save, then reopen, add
  def h(d,t):
    while t.orgaCB.count(): click(btn(t,'Remove organization')); 
    print('4 enabled', t.userOrg.isEnabled(), repr(t.userOrg.text())); click(btn(t,'Save'))
  openConf(w,h,'Author'); print('4 file', au()['organizations'])
  def h(d,t):
    print('  reopened, no org: enabled', t.userOrg.isEnabled(), repr(t.userOrg.text())); typ(t.userOrg,'Typed'); click(t.userTitle); click(btn(t,'Save'))
  openConf(w,h,'Author'); print('4b typed into organisation without org: file', au()['organizations'])
  # 5 delete middle/last
  c=comm.configuration; c['authors'][0]['organizations']=[{'organization':n,'rorid':n.lower()} for n in 'ABC']; saveConfiguration(c)
  def h(d,t):
    t.orgaCB.setCurrentIndex(1); click(btn(t,'Remove organization')); print('5 now', t.orgaCB.currentText(), t.userOrg.text()); t.orgaCB.setCurrentIndex(t.orgaCB.count()-1);click(btn(t,'Remove organization')); click(btn(t,'Save'))
  openConf(w,h,'Author'); print('5 file', au()['organizations'])
  # 6 offline
  RESPONDER['http']=None; n=len(ERRORS)
  def h(d,t):
    typ(t.userOrcid,'0000-0001-2345-0000'); click(t.userTitle); print('6 orcid offline', newErr(n), 'msgs', msgs()); typ(t.userFirst,'Enter'); QTest.keyClick(t.userFirst,Qt.Key_Return); settle(); print('Enter key closes/saves:', not d.isVisible(), au()['first'])
    shot(d,'config_author')
  openConf(w,h,'Author'); print('http',http)
  finish(comm,w)
if __name__=='__main__': main()
