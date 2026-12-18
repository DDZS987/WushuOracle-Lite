import unittest,time
from unittest.mock import patch
import planner,live
class ShopTests(unittest.TestCase):
 def setUp(self):
  live.context=live.Context()
  live.reminder=live.Reminder()
 def buy(self,items,gold=6,own=(),slots=None):
  return live.shop(dict(items=[(i+1,n,str(p),False) for i,(n,p) in enumerate(items)],owned=list(own),gold=str(gold),fee='1',slots=str(len(own) if slots is None else slots)))
 def test_pair(self):
  items=[('歌利亚',3),('虚张声势',3),('金块增殖',3)]
  self.assertIn('合计6金',self.buy(items)[2])
  self.assertNotIn('合计',self.buy(items,5)[2])
  self.assertNotIn('合计',self.buy(items,6,slots=3)[2])
 def test_slots(self):
  a=self.buy([('分支',1),('命结',3)],slots=4)
  self.assertIn('命结',a[1])
 def test_critical(self):
  live.context.critical=True
  a=self.buy([('金块增殖',2),('容器扩张',3)],own=['壮大'])
  self.assertIn('容器扩张',a[1])
 def test_deck(self):
  live.context.deck=[[1,'5','',False]]*6
  a=self.buy([('分支',3),('金块增殖',3)])
  self.assertIn('分支',a[1])
  self.assertIn('方片6张',a[2])
 def test_reread_in_shop(self):
  items=[('分支',3),('金块增殖',3)]
  self.assertIn('金块增殖',self.buy(items)[1])
  live.context.deck=[[1,'5','',False]]*6
  self.assertIn('方片6张',self.buy(items)[2])
  self.assertIn('方片6张',self.buy(items)[2])
  self.assertIsNone(live.context.deck)
 def test_incomplete_refresh(self):
  for name,price in [('?','3'),('分支','?')]:
   a=live.shop(dict(items=[(3,name,price,False)],owned=[],slots='0',gold='6',fee='0'))
   self.assertIn('先核对 3号',a[1])
   self.assertNotIn('免费刷新',a[1])
 def test_timeout(self):
  with patch.object(planner,'request',side_effect=TimeoutError):
   a=planner.Advisor(True)
   for _ in range(100):
    if not a.busy:break
    time.sleep(.01)
   self.assertIn('不可用',a.choose([],set(),None,{},None,False,[])[1])
 def test_disabled(self):
  with patch.object(planner,'request') as request:
   a=planner.Advisor(False)
   self.assertIsNone(a.choose([],set(),None,{},None,False,[])[0])
   request.assert_not_called()
if __name__=='__main__':unittest.main()
