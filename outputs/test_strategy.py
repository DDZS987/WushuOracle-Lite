import unittest,time,threading
from unittest.mock import patch
import strategy,planner,live,rules

class Tests(unittest.TestCase):
 def setUp(self):
  self.c=live.Context()
  self.c.deck=[[3,'A','',False]]*5+[[2,'Q','',False]]
  self.tracker=live.Reminder()
  self.ai=planner.Advisor(False)
  self.s=strategy.Strategy()
 def observe(self,market=None,focus=None):
  return self.s.observe(self.c,self.tracker,self.ai,market,not market,focus)
 def test_cap(self):
  self.c.owned={'汇聚','分支','集群','积累'}
  a=self.observe()
  self.assertIn('4/4',a[0])
  self.assertNotIn('变形',a[3])
  self.assertIn('花色',a[-1])
 def test_threat(self):
  self.assertIn('左家祝福',self.observe(focus=1)[-1])
  self.tracker.archive[1]['owned']={'7的解放'}
  self.assertIn('翻倍',self.observe()[5])
  self.assertIn('左家牌库',self.observe(focus=1)[-1])
  self.tracker.eliminated[1]=2
  self.assertNotIn('左家',self.observe()[5])
 def test_reset(self):
  self.observe()
  self.c=live.Context()
  self.c.epoch=1
  self.observe()
  self.assertFalse(self.s.deck)
  self.assertFalse(self.s.history)
 def test_urgent(self):
  self.c.known_life=True
  self.c.critical=True
  self.assertIn('保住本轮',self.observe())
  self.assertNotIn('攒钱',str(self.observe()))
 def test_nonblocking(self):
  gate=threading.Event()
  self.ai.enabled=True
  with patch.object(planner,'request',side_effect=lambda *args: (gate.wait(2),1)[1]):
   self.observe()
   self.s.since-=1
   self.observe()
   self.assertTrue(self.ai.busy)
   self.c.epoch+=1
   self.c.owned={'忌惮'}
   gate.set()
   for i in range(100):
    if not self.ai.busy:break
    time.sleep(.01)
   self.assertFalse(self.observe()[0].startswith('千问  /'))
   self.assertIsNone(self.s.picked)
 def test_shop(self):
  a=dict(items=[(1,'花色变化','2',False)],gold='8',slots='1')
  self.observe(a)
  self.c.deck=None
  self.assertIn('打开自己',self.observe(dict(a,items=[],gold='6'))[-1])
 def test_pairs(self):
  import itertools
  for a,b in itertools.combinations(rules.RULES,2):
   own={a,b}
   for critical in (True,False):
    route,opts=strategy.plans(own,[],{},4,critical,False)
    self.assertTrue(opts)
    for _,targets,_,_ in opts:
     self.assertFalse((set(targets.split('、'))&rules.RULES.keys())-rules.EXTRA)

if __name__=='__main__':unittest.main()
