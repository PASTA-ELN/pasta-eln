from cfg import *
G='Project group'
def typ(x,s): x.setFocus(); x.selectAll(); QTest.keyClick(x,Qt.Key_Delete); QTest.keyClicks(x,s)
GREEN='#00FF00'
def main():
  comm,w=start(); c0=conf(); R=lambda g='research': conf()['projectGroups'][g]['remote']
  meta={}
  state={'auth':'KEY1','patches':[],'archived':False,'write':True,'code':401}
  def srv(m,u,**k):
    m=m.upper(); auth=(k.get('headers') or {}).get('Authorization')
    if u.endswith('/info'): return Resp(200,{'elabftw_version':'5.3.0'}) if auth==state['auth'] else Resp(state['code'],{})
    if 'items?q=' in u: return Resp(200,[{'title':'Block1','id':11,'canread':'r','canwrite':'w'},{'title':'Block2','id':12,'canread':'r','canwrite':'w'}])
    if m=='PATCH': state['patches'].append((u,k['json'])); return Resp(200 if state['write'] else 403,{})
    if '/items/1' in u: return Resp(200,{'id':11,'body':'hello','state':2 if state['archived'] else 1,'metadata':meta.get('m')})
    return Resp(404,{})
  RESPONDER['http']=srv
  ok=lambda b: 'green' if GREEN in b.styleSheet() else 'red' if 'FF0000' in b.styleSheet() else 'none'
  # 1 address/key entered but never verified
  n=len(ERRORS)
  def h(d,t):
    typ(t.serverLabel,'elab.example.org'); typ(t.apiKeyLabel,'KEY1'); click(btn(t,'Save')); print('1 unverified server+key, Save: dialog open', d.isVisible(), 'msgs', msgs())
  openConf(w,h,G); print('1 file remote', R(), newErr(n))
  # 1b verify api key without server
  def h(d,t):
    typ(t.apiKeyLabel,'KEY1'); click(t.row4Button2); print('1b verify key without server:', ok(t.row4Button2), msgs(), newErr(n)); click(btn(t,'Cancel'))
  openConf(w,h,G)
  # 2 help, server verify for 404, unreachable
  def h(d,t):
    message(); click(t.row4Button1); print('2 help', msgs()[-1][:60])
    state['code']=404; typ(t.serverLabel,'www.no-elab.org'); click(t.row3Button); print('2 server answering 404:', ok(t.row3Button), t.serverLabel.text()); state['code']=401
    RESPONDER['http']=None; message(); typ(t.serverLabel,'nowhere'); click(t.row3Button); print('2 unreachable', ok(t.row3Button), msgs()[-1]); RESPONDER['http']=srv
    typ(t.serverLabel,'elab.example.org'); click(t.row3Button); print('2 good', ok(t.row3Button), t.serverLabel.text())
    message(); click(t.row4Button1); print('  help link', 'https://elab.example.org/ucp.php?tab=4' in msgs()[-1])
    message(); typ(t.apiKeyLabel,'BAD'); click(t.row4Button2); print('2 bad key', ok(t.row4Button2), msgs()[-1])
    typ(t.apiKeyLabel,'KEY1'); click(t.row4Button2); print('2 good key', ok(t.row4Button2), [t.serverProjectGroupLabel.itemText(i) for i in range(t.serverProjectGroupLabel.count())])
    message(); click(btn(t,'Save')); print('2 save before block verified:', d.isVisible(), msgs()[-1])
    message(); click(t.row5Button1); print('  load hierarchy w/o hierarchy:', msgs()[-1])
    state['archived']=True; message(); click(t.row5Button2); print('2 archived', ok(t.row5Button2), msgs()[-1][:40]); state['archived']=False
    state['write']=False; message(); click(t.row5Button2); print('2 no write', ok(t.row5Button2), msgs()[-1][:60]); state['write']=True
    t.serverProjectGroupLabel.setCurrentText('Block1'); click(t.row5Button2); print('2 block', ok(t.row5Button2), state['patches'][-1]);
    t.serverProjectGroupLabel.setCurrentText('Block2'); recovery(); click(btn(t,'Save')); print('2 other block selected after Verify; Save closes:', not d.isVisible())
  openConf(w,h,G); print('2 file', R()); print('  raw key encrypted', raw()['projectGroups']['research']['remote']['key']!='KEY1')
  # 3 reopen; hidden key; QR
  import cv2
  def h(d,t):
    print('3 reopen', t.serverLabel.text(), t.apiKeyLabel.toPlainText(), t.serverProjectGroupLabel.currentText()); click(t.qrButton); p=shot(t.image,'config_qr')
    import cv2; im=cv2.copyMakeBorder(cv2.imread(str(p)),30,30,30,30,cv2.BORDER_CONSTANT,value=(255,255,255)); s=cv2.QRCodeDetector().detectAndDecode(im)[0]; print('3 QR', s, bool(s) and json.loads(s)==R())
    # clear server
    typ(t.serverLabel,''); typ(t.apiKeyLabel,''); click(t.row3Button); click(btn(t,'Save')); print('3 cleared server and key, saved, closed', not d.isVisible())
  openConf(w,h,G); print('3 file after clearing', R())
  def h(d,t): typ(t.serverLabel,'https://other.org'); click(btn(t,'Save')); print('3b changed address, Save, closed', not d.isVisible())
  openConf(w,h,G); print('3b file', R()['url'])
  # 4 load hierarchy
  from pasta_eln.backend_worker import elab_ftw_sync as S
  import pasta_eln.backend_worker.sqlite as q
  dt=[list(r) for r in db('SELECT * FROM docTypes')]; sc=[list(r) for r in db('SELECT * FROM docTypeSchema')]
  dt.append(['robot','','Robots','','','']); sc.append(['robot','','0','name','','T',''])
  meta['m']=json.dumps(H(S,dt,sc))
  def h(d,t):
    message(); click(t.row5Button1); print('4 before key verify', msgs()[-1]); click(t.row4Button2)
    answer(QMessageBox.No); click(t.row5Button1); print('4 No:', len(db('SELECT * FROM docTypes')), msgs()[-1]); answer(); click(t.row5Button1); wait(ms=1500); print('4 Yes:', db("SELECT docType,title FROM docTypes WHERE docType='robot'"), 'nodes', len(comm.dataHierarchyNodes.get('robot',[]))); click(btn(t,'Cancel'))
  openConf(w,h,G); w.viewMenu.aboutToShow.emit(); print('4 lists menu', [x.text() for x in w.viewMenu.actions()])
  finish(comm,w)
def H(S,dt,sc):
  return {'pastaDataHierarchy':S.DATA_HIERARCHY_VERSION,'docTypes':[dict(zip(S.DOC_TYPES,r)) for r in dt],'docTypeSchema':[dict(zip(S.DOC_TYPE_SCHEMA,r)) for r in sc]}
if __name__=='__main__': main()
