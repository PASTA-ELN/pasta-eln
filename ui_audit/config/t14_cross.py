from cfg import *
def main():
  comm,w=start(); from pasta_eln.ui.config.main import Configuration
  c0=conf()
  def tab(d,name): 
    bar=d.tabW.tabBar(); i=[bar.tabText(k) for k in range(bar.count())].index(name); click(bar,bar.tabRect(i).center()); settle(); return d.tabs[name]
  # edit in Interface, Author, Repository; save in X
  for saver in ('Interface','Author','Repository','Project group','Add-on parameters'):
    before=conf(); k=len(msgs())
    def h(d,_):
      print('  tabs', [d.tabW.tabText(i) for i in range(d.tabW.count())]) if saver=='Interface' else None
      i=tab(d,'Interface'); i.imageSizeDetails.setCurrentText('300' if before['GUI']['imageSizeDetails']!=300 else '400')
      a=tab(d,'Author'); a.userTitle.setText('T'+saver[:3])
      r=tab(d,'Repository'); r.urlDatavese.setText('https://'+saver[:3].lower())
      tab(d,'Interface'); print('  switched back, edit kept', i.imageSizeDetails.currentText(), a.userTitle.text())
      click(btn(tab(d,saver),'Save')); print('  closed', not d.isVisible(), 'warnings', msgs()[k:])
    openConf(w,h,'Interface'); wait(ms=500); now=conf()
    print(saver,'saved -> persisted: Interface', now['GUI']['imageSizeDetails']!=before['GUI']['imageSizeDetails'], '| Author', now['authors'][0]['title']=='T'+saver[:3], '| Repository', now.get('repositories',{}).get('dataverse',{}).get('url')=='https://'+saver[:3].lower())
  # upload dialog after empty dataverse
  comm.configuration['repositories']={}
  openConf(w, lambda d,t: click(btn(t,'Save')), 'Repository'); print('repositories after Save of untouched tab', conf()['repositories'])
  proj=db("SELECT id FROM main WHERE type='x0'")[0][0]; comm.changeProject.emit(proj,''); settle()
  from pasta_eln.ui.repositories.upload_gui import UploadGUI
  from PySide6.QtWidgets import QPushButton
  on_modal(lambda d:(wait(ms=300),print('upload buttons', [b.text() for b in d.findChildren(QPushButton)]),d.reject()),UploadGUI); menu(next(a.menu() for a in w.menuBar().actions() if a.text()=='&Project'),'Upload project'); settle()
  # Escape in every tab
  for name in ('Project group','Author','Repository','Add-on parameters','Setup'):
    def h(d,t): 
      t.setFocus(); QTest.keyClick(t,Qt.Key_Escape); settle(); print('Escape in',name,': dialog open',d.isVisible(),'tab content visible',t.isVisible())
    openConf(w,h,name)
  finish(comm,w)
if __name__=='__main__': main()
