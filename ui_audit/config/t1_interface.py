from cfg import *
def main():
  from pasta_eln.constants import configurationGUI
  comm,w=start()
  c0=conf(); print('before', c0['GUI'], c0['scanExcludePatterns'])
  # A: open + save without any change
  answer(QMessageBox.No)
  def h(d,t):
    print('advanced visible', t.sectionGroups['advanced'].isVisible(), 'metaSize shown', t.maxExtractionMetadataSize.currentText()); click(btn(t,'Save'))
  openConf(w,h); c1=conf()
  print('A no-change save, differences:', {k:(c0['GUI'][k],c1['GUI'][k]) for k in c0['GUI'] if c0['GUI'][k]!=c1['GUI'][k]}, c0['scanExcludePatterns']==c1['scanExcludePatterns'])
  # B: every option of every combobox, each to the last / different option, by keyboard-free setCurrentIndex
  want={}
  def h(d,t):
    t.detailsLevel.setCurrentText('Advanced'); settle(); print('advanced visible after choice', t.sectionGroups['advanced'].isVisible())
    shot(d,'config_interface')
    t.detailsLevel.setCurrentText('Default'); settle(); print('  back', t.sectionGroups['advanced'].isVisible()); t.detailsLevel.setCurrentText('Advanced')
    for sec in configurationGUI.values():
      for k in sec:
        x=getattr(t,k)
        if k=='scanExcludePatterns': x.setText('*.foo,  bar , ,Baz*'); continue
        if k=='detailsLevel': want[k]='Advanced'; continue
        i=(x.currentIndex()+1)%x.count(); x.setFocus(); QTest.keyClick(x,Qt.Key_Down if x.currentIndex()<x.count()-1 else Qt.Key_Up); want[k]=x.currentText()
    answer(QMessageBox.No); click(btn(t,'Save'))
  openConf(w,h); c2=conf(); print('want',want); print('B wrong:',{k:(v,c2['GUI'][k]) for k,v in want.items() if str(c2['GUI'][k])!=v}, c2['scanExcludePatterns'], 'msgs', msgs())
  # C: cancel
  def h(d,t):
    print('reopen shows', {k:getattr(t,k).currentText() for k in want}=={k:v for k,v in want.items()}, t.scanExcludePatterns.text())
    t.autosave.setCurrentIndex(1-t.autosave.currentIndex()); t.scanExcludePatterns.setText('zzz'); t.imageSizeDetails.setCurrentIndex(0); click(btn(t,'Cancel'))
  openConf(w,h); print('C cancel file same', conf()==c2)
  close_app(comm,w); comm,w=open_app(); print('after restart: GUI same', conf()['GUI']==c2['GUI'], 'theme', comm.configuration['GUI']['theme'])
  # D Escape inside the tab
  def h(d,t):
    t.autosave.setFocus(); QTest.keyClick(t.autosave, Qt.Key_Escape); settle(); print('D Escape: tab page visible', t.isVisible(), 'dialog open', d.isVisible()); shot(d,'config_escape')
    bar=d.tabW.tabBar(); click(bar,bar.tabRect(2).center()); settle(); click(bar,bar.tabRect(1).center()); settle(); print('   after switching tabs back: visible', t.isVisible())
  openConf(w,h)
  finish(comm,w)
if __name__=='__main__': main()
