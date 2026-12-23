import common
from common import *
def main():
  from pasta_eln.ui.body.tabBar import ProjectTabBar as P
  init=P.__init__
  def new(self,c): init(self,c); self.tabMoved.disconnect(self.keepHomeTabFirst); self.tabMoved.connect(self.keepHomeTabFirst, Qt.ConnectionType.QueuedConnection)
  P.__init__=new
  import t3b_dragbefore; t3b_dragbefore.main()
if __name__=='__main__': main()
