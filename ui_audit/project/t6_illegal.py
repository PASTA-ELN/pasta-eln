from dragplatform import *
from pcommon import *
def msg():
  on_modal(lambda d:(print('  MSG:',getattr(d,'text',lambda:d.windowTitle())()),d.accept()),QDialog,4)
def main():
  comm,w=start(); w.resize(1600,3000); settle(); 
  A,B,C='This is an example task','This is another example task','Data files'
  msg(); scenario(w,comm,'folder A onto file simple.csv',A,'simple.csv','on')
  msg(); scenario(w,comm,'folder A onto sample',A,'Example sample','on')
  msg(); scenario(w,comm,'simple.png(of B) onto C with copy','simple.png',C,'on')
  msg(); scenario(w,comm,'simple.png(of B) above story.odt in C','simple.png','story.odt','above')
  msg(); scenario(w,comm,'B onto own child',B,'This is an example subtask','on')
  msg(); scenario(w,comm,'B onto itself',B,B,'on')
  scenario(w,comm,'subtask onto its own parent B','This is an example subtask',B,'on')
  scenario(w,comm,'subtask above parent (to root)','This is an example subtask',B,'above')
  scenario(w,comm,'subtask onto B again','This is an example subtask',B,'on')
  dbtree()
  print('stack intact?', len(db('SELECT * FROM branches')))
  finish(comm,w)
if __name__=='__main__': main()
