from dragplatform import *
from pcommon import *
def main():
  comm,w=start(); w.resize(1600,3000); settle(); print(pp(order(w)))
  A,B,C='This is an example task','This is another example task','Data files'
  scenario(w,comm,'reorder down: A below collapsed? C (below last row of C is child): A above C',A,C,'above'); 
  scenario(w,comm,'reorder up: A above B',A,B,'above')
  scenario(w,comm,'reorder last->first: C above A',C,A,'above')
  scenario(w,comm,'nest B with children onto A',B,A,'on')
  scenario(w,comm,'move B back above C',B,C,'above')
  scenario(w,comm,'file simple.csv onto A','simple.csv',A,'on')
  scenario(w,comm,'file simple.csv back above story.odt','simple.csv','story.odt','above')
  scenario(w,comm,'sample onto A','Example sample',A,'on')
  scenario(w,comm,'sample back above A','Example sample',A,'above')
  dbtree('end')
  a=order(w); comm,w=restart(comm,w); print('restart same order',a==order(w))
  finish(comm,w)
if __name__=='__main__': main()
