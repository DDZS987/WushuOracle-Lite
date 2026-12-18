import sys,unittest
from unittest.mock import patch
import live,planner,rules

class Store(unittest.TestCase):
 def setUp(self):
  live.context=live.Context()
  live.reminder=live.Reminder()
 def visit(self,*items,own=(),gold=6,fee=0,slots=None):
  live.panel.clear()
  with patch.object(sys,'argv',['live.py','--panel']):
   return live.shop(dict(items=[(i,n,str(p),False) for i,(n,p) in enumerate(items,1)],
    owned=list(own),slots=str(len(set(own)-rules.EXTRA) if slots is None else slots),gold=str(gold),fee=str(fee)))
 def test_discount(self):
  for name in ('分支','壮大','集群','积累'):
   a=self.visit((name,3),(name,1),own=['汇聚'])
   self.assertIn('2号',a[1])
 def test_first_slot(self):
  self.assertIn('免费刷新',self.visit(('列王',3),('永续支票',3))[1])
  live.context.deck=[[0,'J','',False]]*6
  self.assertIn('列王',self.visit(('列王',3))[1])
 def test_critical_empty(self):
  live.context.critical=True
  self.assertIn('容器扩张',self.visit(('金块增殖',2),('容器扩张',3))[1])
 def test_extra(self):
  own={'命结','消费主义','裁军','分支'}
  self.assertEqual(8,rules.shop_rank('金块增殖',own,None,{})[0])
  self.assertEqual(1,rules.shop_rank('孤注一掷',own,None,{})[0])
 def test_last_slot(self):
  a=self.visit(('金块增殖',1),own=['汇聚','集群','分支'],gold=2,fee=2)
  self.assertIn('攒钱',a[1])
  self.assertIn('最后一槽',a[2])
 def test_reprice(self):
  a=self.visit(('歌利亚',3),('虚张声势',3))
  self.assertIn('核价',a[2])
  self.assertIn('核对',live.context.shopinfo[2])
  self.assertIn('免费刷新',self.visit(('虚张声势',6),own=['歌利亚'],gold=3)[1])
 def test_lock(self):
  self.assertIn('考虑锁',self.visit(('分支',6),gold=4,own=['汇聚'])[1])
  self.assertNotIn('考虑锁',self.visit(('分支',6),gold=2,own=['汇聚'])[1])
 def test_no_income(self):
  self.assertNotIn('考虑锁',self.visit(('分支',6),gold=4,own=['汇聚','孤注一掷'])[1])
 def test_opponent(self):
  def score(rivals):
   return planner.shelf_rank('忌惮',{'众魂'},[[0,'2','',False]]*6,{},False,'1','1',3,rivals)
  self.assertLess(score([['双生子']])[0],score([])[0])
  self.assertIn('对手',score([['双生子']])[1])
 def test_unknown_slots(self):
  self.assertIn('核对祝福槽',self.visit(('分支',3),slots='?')[1])
 def test_incomplete_suit(self):
  live.context.deck=[[0,'2','',False]]*7+[[1,'2','',False]]
  self.assertNotIn('考虑买',self.visit(('同化',1),own=['汇聚'])[1])
