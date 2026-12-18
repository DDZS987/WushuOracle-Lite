import itertools
import unittest
from unittest.mock import patch
from handrules import Context,ace_split,ace_note,outcome,total,simulate,remaining,recover_held

def hand(*ns):return [(n,'H') for n in ns]

class MultiAceTests(unittest.TestCase):
 def test_all_assignments(self):
  for n in range(1,9):
   possible={sum(x) for x in itertools.product((1,11),repeat=n)}
   for other in (0,2,9,14,21,36):
    for cap in range(15,76):
     want=max((other+x for x in possible if other+x<=cap),default=other+n)
     self.assertEqual(total(other+n,n,cap),want)
 def test_counts(self):
  self.assertEqual(ace_split(hand('A','A','A'),33,36),(3,0))
  self.assertEqual(ace_split(hand('A','A','A'),23,25),(2,1))
  self.assertEqual(ace_split(hand('A','A','A'),13,21),(1,2))
  self.assertEqual(ace_split(hand('A','A','9','9'),20,21),(0,2))
  self.assertEqual(ace_split(hand('A','A'),12,26),None)
 def test_growth_and_shrink(self):
  self.assertEqual(outcome(12,1,'2',21,{'忌惮','绯色之形'},cards=hand('A','A'),suit='H'),(24,24))
  self.assertEqual(outcome(33,3,'10',34,{'歌利亚','虚张声势'},cards=hand('A','A','A')),(23,29))
  self.assertEqual(outcome(22,2,'A',34,set(),cards=hand('A','A')),(33,34))
 def test_discard_high_or_low(self):
  self.assertEqual(outcome(15,1,'A',21,{'裁军'},cards=hand('A','A','3')),(15,21))
  self.assertEqual(outcome(15,1,'2',21,{'裁军'},cards=hand('3','A','A')),(14,21))
 def test_duplicate_faces_and_tags(self):
  deck=[[3,'A','',True],[3,'A','',False],[3,'2','',False],[3,'Q','',False]]
  draws,risk,_,soft=simulate(22,26,hand('A','A'),set(),deck,'',25,{},set())
  self.assertEqual((risk,soft),(0,2))
  self.assertEqual([d[0] for d in draws],[24,22])
 def test_missing_face(self):
  deck=[[3,'A','',True],[3,'A','',True],[3,'8','',False]]
  self.assertEqual(recover_held(hand('A','?'),deck,22,26,set()),hand('A','A'))
  self.assertEqual(recover_held(hand('A','?'),deck,23,26,set()),hand('A','?'))
  self.assertEqual(recover_held(hand('A','?'),deck,22,26,{'裁军'}),hand('A','?'))
  self.assertEqual(simulate(23,26,hand('A','?'),set(),deck,'',0,{},set())[1],-1)
 def test_overlay(self):
  for ns,me,cap,own,txt in [(('A','A'),22,26,set(),'11点×2  1点×0'),(('A','A','3'),15,21,{'虚张声势'},'11点×1  1点×1'),(('A','A','9','9'),20,21,set(),'11点×0  1点×2')]:
   ctx=Context();ctx.owned=own
   with patch('handrules.hand',return_value=hand(*ns)):
    a=ctx.evaluate(None,me,cap,[12,None,None],[False]*3,20,False,'',[0]*4)
    self.assertIn(txt,a[2])
if __name__=='__main__':unittest.main()
