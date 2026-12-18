import unittest
import shopguide as sg

class BuildView(unittest.TestCase):
 def rows(self,own,items=(),selected=None,deck=None,choice=None):
  s=dict(items=[(i,n,'3',False) for i,n in enumerate(items,1)],slots=str(len(own-sg.rules.EXTRA)))
  return sg.overview(s,own,deck,choice or {},False,selected)
 def test_core(self):
  route,core,more,warn=self.rows({'汇聚','分支'})
  self.assertEqual(route,'同花')
  self.assertEqual(set(core.split()),{'汇聚','分支','集群','壮大'})
  self.assertFalse(set(core.split())&set(more.split()))
  self.assertFalse(warn)
 def test_extra(self):
  own={'汇聚','分支','积累','集群','命结'}
  _,core,more,warn=self.rows(own)
  self.assertEqual(set(core.split()),own-{'命结'})
  self.assertIn('命结',more)
  self.assertLessEqual(set(more.split()),sg.rules.EXTRA)
 def test_income(self):
  self.assertIn('避开 2号金块增殖',self.rows({'孤注一掷','众魂'},['裁军','金块增殖'])[3])
 def test_avoid_false_alarm(self):
  self.assertFalse(self.rows({'汇聚'},['黑桃牌牌包'])[3])
  self.assertFalse(self.rows({'汇聚'},['黑桃牌牌包'],choice={'汇聚':'S'})[3])
  self.assertFalse(self.rows({'众魂'},['裁军'],1)[3])
 def test_mix(self):
  self.assertIn('同化',self.rows({'同化'},['黑桃牌牌包'],deck=[[3,'3','',False]]*5)[3])
 def test_unknown(self):
  self.assertEqual(self.rows(set())[1],'')
 def test_draw(self):
  self.assertIn('慎选',self.rows({'簇拥'},['虚张声势'])[3])
