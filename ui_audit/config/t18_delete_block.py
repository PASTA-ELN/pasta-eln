from cfg import *
def main():
  comm,w=start(); import copy; from pasta_eln.configuration_file import saveConfiguration
  c=comm.configuration; l2=TMP/'l2'; l2.mkdir(); c['projectGroups']['lab2']=copy.deepcopy(c['projectGroups']['research']); c['projectGroups']['lab2']['local']={'path':str(l2)}; recovery()
  c['projectGroups']['lab2']['remote']={'url':'https://lab2.org/api/v2/','key':'K','config':{'title':'Block of lab2','id':2,'canRead':'','canWrite':''}}; saveConfiguration(c); pat=[]
  def srv(m,u,**k):
    if u.endswith('info'): return Resp(200,{'elabftw_version':'5.1.0'})
    if 'items?q' in u: return Resp(200,[{'title':f'Other block {i}','id':20+i,'canread':'','canwrite':''} for i in range(9)]+[{'title':'Block of lab2','id':2,'canread':'','canwrite':''}])
    if m.upper()=='PATCH': pat.append(u)
    return Resp(200,{'body':'','state':1})
  RESPONDER['http']=srv; print('before', conf()['projectGroups']['lab2']['remote']['config'])
  def h(d,t): t.selectGroup.setCurrentText('research'); answer(); click(t.delButton); settle(); answer(QMessageBox.No); click(btn(t,'Save'))
  openConf(w,h,'Project group'); wait(ms=800); print('after deleting ANOTHER group + Save', conf()['projectGroups']['lab2']['remote']['config'], 'groups', list(conf()['projectGroups']), 'written to', pat); finish(comm,w)
if __name__=='__main__': main()
