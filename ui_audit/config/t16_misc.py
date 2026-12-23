from cfg import *
G='Project group'
def typ(x,s): x.setFocus(); x.selectAll(); QTest.keyClick(x,Qt.Key_Delete); QTest.keyClicks(x,s)
def main():
  comm,w=start(); import copy; from pasta_eln.configuration_file import saveConfiguration
  # theme, restart = Yes
  def h(d,t): t.theme.setCurrentText('dark'); answer(); click(btn(t,'Save'))
  openConf(w,h); print('theme Yes: execv', [c[0] for c in CALLS if c[0]=='os.execv'], conf()['GUI']['theme'])
  close_app(comm,w); comm,w=open_app(); print('theme after restart: window colour', w.palette().window().color().name(), app.palette().window().color().name())
  # storage block verify after reopening with stored server
  c=comm.configuration; l2=TMP/'l2'; l2.mkdir(); c['projectGroups']['lab2']=copy.deepcopy(c['projectGroups']['research']); c['projectGroups']['lab2']['local']={'path':str(l2)}
  recovery(); 
  for g,i in (('research',1),('lab2',2)): c['projectGroups'][g]['remote']={'url':f'https://{g}.org/api/v2/','key':'K'+g,'config':{'title':'T'+g,'id':i,'canRead':'','canWrite':''}}
  saveConfiguration(c); patches=[]
  def srv(m,u,**k):
    if u.endswith('info'): return Resp(200,{'elabftw_version':'5.1.0'})
    if 'items?q' in u: return Resp(200,[{'title':'A1','id':21,'canread':'','canwrite':''},{'title':'Tlab2','id':2,'canread':'','canwrite':''}])
    if m.upper()=='PATCH': patches.append(u)
    return Resp(200,{'body':'','state':1,'metadata':None})
  RESPONDER['http']=srv; n=len(ERRORS)
  def h(d,t):
    k=len(msgs()); m=len(CALLS); click(t.row5Button2); print('Verify storage block of stored server: style', repr(t.row5Button2.styleSheet()), 'msgs', msgs()[k:], 'http', CALLS[m:], newErr(n))
    message(); t.selectGroup.setCurrentText('lab2'); click(t.row4Button2); 
    print('verified key: server list', [t.serverProjectGroupLabel.itemText(i) for i in range(t.serverProjectGroupLabel.count())]); message(); click(t.row5Button1); print('load hierarchy for other group:', msgs()[-1]); click(btn(t,'Cancel'))
  openConf(w,h,G)
  # verified status is per dialog, not per group: verify nothing for research, edit both
  # delete group with next group having a remote: writes to that server
  def h(d,t): 
    t.selectGroup.setCurrentText('research'); answer(); click(t.delButton); settle(); print('deleted research (not yet saved): PATCH sent to other group', patches, '| block now', t.serverProjectGroupLabel.currentText(), 'tested', t.projectGroupTested); click(btn(t,'Cancel'))
  openConf(w,h,G); print('  cancel keeps', list(conf()['projectGroups']))
  # name rules
  def h(d,t):
    click(t.newButton); QTest.keyClicks(t.groupTextField,'a b-c!'); print('typed "a b-c!" ->', t.groupTextField.text()); t.groupTextField.clear(); QTest.keyClicks(t.groupTextField,'ab'); f=TMP/'zz'; f.mkdir(); FILES.append(str(f)); click(t.row1Button); print('2-letter name accepted:', t.selectGroup.currentText()); click(btn(t,'Cancel'))
  openConf(w,h,G)
  os.chdir(TMP)
  def h(d,t):
    click(t.newButton); click(t.row1Button); print('no name + folder button: groups', list(t.configuration['projectGroups']), 'name field visible', t.groupTextField.isVisible()); click(btn(t,'Cancel'))
  openConf(w,h,G)
  def h(d,t):
    click(t.newButton); QTest.keyClicks(t.groupTextField,'labZ'); k=len(msgs()); click(t.row4Button); print('Create folder in group without data folder: created in cwd', (TMP/'commonFiles').is_dir(), msgs()[k:]); click(btn(t,'Cancel'))
  openConf(w,h,G)
  # dataverse list refused
  RESPONDER['http']=lambda m,u,**k: Resp(403 if 'service' in u else 200,{}); n=len(ERRORS); c['repositories']={'dataverse':{'url':'https://dv','key':'12345678-1234-1234-1234-123456789012','dataverse':'dvB'}}
  def h(d,t): click(t.dataverseButton2); print('dv list refused: combo', t.dvDataverse.count(), newErr(n)); click(btn(t,'Cancel'))
  openConf(w,h,'Repository')
  finish(comm,w)
if __name__=='__main__': main()
