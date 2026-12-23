from cfg import *
from pathlib import Path
G='Project group'
def typ(x,s): x.setFocus(); x.selectAll(); QTest.keyClick(x,Qt.Key_Delete); QTest.keyClicks(x,s)
def main():
  comm,w=start(); from pasta_eln.configuration_file import saveConfiguration
  c=comm.configuration; import copy
  for g in 'BC':
    p=TMP/('d'+g); p.mkdir(); c['projectGroups']['lab'+g]=copy.deepcopy(c['projectGroups']['research']); c['projectGroups']['lab'+g]['local']={'path':str(p)}
  recovery(); c['projectGroups']['research']['remote']={'url':'https://e.org/api/v2/','key':'K','config':{'title':'T','id':1,'canRead':'','canWrite':''}}; saveConfiguration(c)
  print('0 clipboard = recovery key', QApplication.clipboard().text() in MemKeyring.store.values())
  import cv2
  def h(d,t):
    click(t.qrButton); settle(); p=AUDIT/'shots'/'config_qr.png'; t.image.pixmap().save(str(p)); im=cv2.copyMakeBorder(cv2.imread(str(p)),30,30,30,30,cv2.BORDER_CONSTANT,value=(255,255,255)); s=cv2.QRCodeDetectorAruco().detectAndDecode(im)[0]
    print('QR', s, bool(s) and json.loads(s)==c['projectGroups']['research']['remote'])
    # change data folder: cancel, existing DB No, Yes, non-empty No/Yes
    print('A cancelled', (click(t.row1Button), t.directoryLabel.text())[1]==f'Data folder: {DATA}')
    ne=TMP/'nonempty'; ne.mkdir(); (ne/'x').write_text('x'); FILES.append(str(ne)); answer(QMessageBox.No); click(t.row1Button); print('  No', str(ne) in t.directoryLabel.text(), msgs()[-1]); FILES.append(str(ne)); answer(); click(t.row1Button); print('  Yes', str(ne) in t.directoryLabel.text())
    od=TMP/'olddb'; shutil.copytree(DATA,od); FILES.append(str(od)); answer(QMessageBox.No); click(t.row1Button); print('  db No', str(od) in t.directoryLabel.text(), msgs()[-1]); FILES.append(str(od)); answer(); click(t.row1Button); print('  db Yes', str(od) in t.directoryLabel.text())
    # common folder
    print('B common', t.commonFolder.text()); typ(t.commonFolder,'Shared/SOP'); click(t.row4Button); print('  created', (od/'Shared'/'SOP').is_dir()); click(btn(t,'Save'))
  openConf(w,h,G); wait(ms=1000); print('A saved path', conf()['projectGroups']['research']['local'], 'running', comm.basePath, 'backend', comm.backendThread.worker.backend.basePath)
  print('B saved anywhere:', 'Shared' in json.dumps(raw()))
  def h(d,t): print('B reopened common field:', t.commonFolder.text()); typ(t.commonFolder,''); click(btn(t,'Save'))
  openConf(w,h,G)
  def h(d,t): print('B after emptying (=disable) and saving:', t.commonFolder.text()); click(btn(t,'Cancel'))
  openConf(w,h,G)
  # delete: No, then labB (next group labC no remote)
  def dele(name, save):
    n=len(ERRORS)
    def h(d,t):
      t.selectGroup.setCurrentText(name); answer(QMessageBox.No); click(t.delButton); print('C',name,'No:', name in t.configuration['projectGroups']); 
      message(); answer(); 
      click(t.delButton); settle(); print('  Yes: in combo', t.selectGroup.findText(name)>=0, 'now', t.selectGroup.currentText(), newErr(n), msgs()[-1][:60]); click(btn(t,save)); print('  closed', not d.isVisible(), newErr(n)[-1:], msgs()[-1][:60])
    openConf(w,h,G); wait(ms=600); print('  file', list(conf()['projectGroups']), conf()['defaultProjectGroup'], 'running', comm.projectGroup)
  dele('labB','Cancel'); 
  dele('research','Save'); w.changeProjectGroups.aboutToShow.emit(); print('  menu', [x.text() for x in w.changeProjectGroups.actions()], 'data remains', (TMP/'olddb'/'pastaELN.db').exists())
  dele('labC','Save') if 'labC' in conf()['projectGroups'] else None
  dele(list(conf()['projectGroups'])[0],'Save')
  finish(comm,w)
if __name__=='__main__': main()
