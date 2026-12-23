from cfg import *
def main():
  comm,w=start(); close_app(comm,w)
  from pasta_eln import gui
  from pasta_eln.configuration_file import saveConfiguration
  for upd,lvl in (('No','ERROR'),('Yes','DEBUG')):
    c=conf(); c['GUI']|={'checkForUpdates':upd,'loggingLevel':lvl}; saveConfiguration(c); n=len(CALLS)
    a,w=gui.mainGUI(); w.show(); settle(); print(upd,lvl,'->root level',logging.getLevelName(logging.getLogger().level),'calls',CALLS[n:])
    if lvl=='ERROR':
      def h(d,t): 
        t.detailsLevel.setCurrentText('Advanced'); t.loggingLevel.setCurrentText('DEBUG'); click(btn(t,'Save'))
      openConf(w,h); print('after saving DEBUG in dialog, same session: file', conf()['GUI']['loggingLevel'], 'root', logging.getLevelName(logging.getLogger().level))
    close_app(w.comm,w)
  finish()
if __name__=='__main__': main()
