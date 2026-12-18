import unittest,sys
from unittest.mock import patch
from pathlib import Path
import live,shopguide
class Advice(unittest.TestCase):
 def setUp(self):
  live.context=live.Context()
  live.reminder=live.Reminder()
  live.context.deck=[[3,'3','',False]]*7+[[2,'J','',False]]
  self.own=['汇聚','分支','集群','积累']
 def shop(self,gold,fee,items):
  live.panel.clear()
  with patch.object(sys,'argv',['live.py','--coach','--panel']):
   return live.shop(dict(gold=str(gold),fee=str(fee),slots='4',owned=self.own,items=[(i+1,n,str(p),False) for i,(n,p) in enumerate(items)]))
 def test_full(self):
  self.assertIn('1号 红桃',self.shop(5,1,[('红桃牌牌包',1),('大牌牌包',1),('花色变化',2)])[1])
  self.assertIn('大牌',live.context.detail)
  self.assertIn('再看3号',live.context.shopinfo[2])
 def test_refresh(self):
  for g,f,msg in [(2,0,'免费刷新'),(6,1,'刷一次'),(2,2,'攒钱')]:
   self.assertIn(msg,self.shop(g,f,[('肖像牌牌包',1)])[1])
 def test_change(self):
  self.assertIn('花色变化',self.shop(2,1,[('大牌牌包',1),('花色变化',2)])[1])
  self.assertIn('异色J',live.context.shopinfo[1])
 def test_threat(self):
  self.assertIn('45分',shopguide.threat('上家',21,3,{'7的解放'},None,''))
 def test_manual(self):
  live.context.choice={'汇聚':'C'}
  self.assertIn('梅花',self.shop(3,0,[('红桃牌牌包',1),('梅花牌牌包',1)])[1])
if __name__=='__main__':unittest.main()
