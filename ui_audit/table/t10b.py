from tlib import *
from pasta_eln.ui.form.form import Form
def main():
  comm,w,pid,t=go(False,'_tags_')
  def new(d): print(d.windowTitle(),d.allUserElements); shot(d,'table_tagnew'); QTest.keyClicks(d.key_0,'viaTags'); btn(d,'Save').click()
  on_modal(new,Form); click(t.newEntryButton); settle(); print('tags new',db("SELECT id,name,type FROM main WHERE name='viaTags'"),names(t),ERRORS)
  u=tab(w,'-'); print('unid',names(u))
  def new2(d): print(d.windowTitle(),d.allUserElements); QTest.keyClicks(d.key_0,'viaDash'); btn(d,'Save').click()
  on_modal(new2,Form); click(u.newEntryButton); settle(); print('dash new',db("SELECT id,name,type FROM main WHERE name='viaDash'"),names(u),ERRORS)
  for n in ('viaTags',): print('shown anywhere',[ (x,n in names(tab(w,x))) for x in ('sample','device','measurement','workflow','-')])
  finish(comm,w)
if __name__=='__main__': main()
