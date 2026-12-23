from cfg import *
from pathlib import Path
import sys
def main():
  mode=sys.argv[1] if len(sys.argv)>1 else os.environ.get('MODE','fresh')
  from pasta_eln.ui.config.main import Configuration
  from pasta_eln.configuration_file import saveConfiguration
  P=lambda f:(HOME/f).exists()
  if mode=='fresh':
    from pasta_eln.ui.gui_communicate import Communicate
    from pasta_eln.ui.main_window import MainWindow
    comm=Communicate(''); print('conf', comm.configuration); new=TMP/'new'; new.mkdir(); (HOME/'Desktop').mkdir(); (HOME/'.local/share/applications').mkdir(parents=True)
    def h(d):
      print('tabs enabled', [(d.tabW.tabText(i),d.tabW.isTabEnabled(i)) for i in range(d.tabW.count())]); t=d.tabs['Setup']; shot(d,'config_setup'); FILES.append(str(new)); print('link', t.text.openExternalLinks())
      seq=[QMessageBox.Yes,QMessageBox.No]
      def nxt(b): b=seq.pop(0) if seq else None; 
      def one(m): CALLS.append(('QMessageBox',(m.text(),))); b=seq.pop(0); on_modal(one,QMessageBox) if seq else None; m.button(b).click()
      on_modal(one,QMessageBox); click(t.button1); settle(); print('text', [l for l in t.mainText.splitlines() if l.startswith('- ')], 'buttons', t.button1.isVisible(), t.button2.isVisible()); print('conf', P('.pastaELN.json') and (conf()['projectGroups'],conf()['authors']), 'desktop', P('Desktop/pastaELN.desktop'), P('.local/share/applications/pastaELN.desktop')); click(t.button2); print('finish', [c for c in CALLS if c[0]=='os.execv']); d.close()
    on_modal(h,Configuration); w=MainWindow(comm); w.close(); 
    comm,w=open_app(); print('starts after setup', w.sidebar.projectListL.count(), comm.basePath); finish(comm,w)
  comm,w=start(); seq=[]
  def run(answers, folder):
    def h(d,t):
      seq[:]=answers; FILES[:]=[folder] if folder else []
      def one(m): CALLS.append(('QMessageBox',(m.text()[:60],))); b=seq.pop(0); on_modal(one,QMessageBox,timeout=20) if seq else None; m.button(b).click()
      on_modal(one,QMessageBox); k=len(CALLS); click(t.button1); settle(); print('  asked', [c for c in CALLS[k:]]); print('  text', [l for l in t.mainText.splitlines() if l.startswith('- ')], 'progress', t.progressBar.value(), t.progressBar.maximum())
    openConf(w,h,'Setup')
  Y,N=QMessageBox.Yes,QMessageBox.No
  if mode=='keep':
    print('A complete configuration'); c=conf(); run([N,N],None); print('  data kept', db('select count(*) from main'))
    # config incomplete, non-empty folder chosen, Yes = remove all content
    c=conf(); del c['qrPrinter'] ; saveConfiguration(c); tgt=TMP/'full'; tgt.mkdir(); (tgt/'precious.txt').write_text('x')
    print('B incomplete, non-empty, remove=No'); run([N,N,N],str(tgt)); print('  repaired', 'qrPrinter' in conf())
    print('C incomplete, non-empty, remove=Yes'); run([Y,N,N],str(tgt)); print('  repaired', 'qrPrinter' in conf(), '| content removed', not (tgt/'precious.txt').exists(), '| data folder now', conf()['projectGroups']['research']['local']['path'], 'chosen', tgt)
    c=conf(); del c['qrPrinter'] ; saveConfiguration(c); print('D cancel folder'); run([N,N],None)
    print('E desktop missing: shortcut Yes'); run([Y,N],None); print('  created', P('Desktop/pastaELN.desktop'), P('.local/share/applications/pastaELN.desktop'))
  if mode=='example':
    # running project group is lab2
    import copy; l2=TMP/'lab2'; l2.mkdir(); c=conf(); c['projectGroups']['lab2']=copy.deepcopy(c['projectGroups']['research']); c['projectGroups']['lab2']['local']={'path':str(l2)}; c['defaultProjectGroup']='lab2'; saveConfiguration(c); comm.configuration=c; comm.start('lab2'); wait(ms=1500)
    (DATA/'mine.txt').write_text('research data'); print('running', comm.projectGroup)
    run([N,Y],None); print('  example created in lab2:', sqlite3.connect(l2/'pastaELN.db').execute('select count(*) from main').fetchall(), 'research folder wiped:', not (DATA/'mine.txt').exists(), 'research items', db('select count(*) from main'))
  if mode=='nogroup':
    c=conf(); c['projectGroups']={'lab2':c['projectGroups']['research']}; c['defaultProjectGroup']='lab2'; saveConfiguration(c); comm.configuration=c; comm.projectGroup='lab2'; n=len(ERRORS); run([N,Y],None); print('  no group named research: ', newErr(n))
  finish(comm,w)
if __name__=='__main__': main()
