"""Run with the bundled Python interpreter. Tests use no game or network."""
import itertools
import unittest
from rules import *
from handrules import outcome,simulate,soft_count,remaining
from recognition import labels

def hand(*ranks):return [(x,'H') for x in ranks]
class RuleChecks(unittest.TestCase):
 def test_shop_fallback(self):
  import live
  old=live.context,live.reminder
  try:
   live.context,live.reminder=live.Context(),live.Reminder()
   s=dict(items=[],slots='1',owned=['歌利亚'],fee='2',gold='1')
   self.assertIn('歌利亚',live.shop(s)[2])
   s.update(items=[(1,'虚张声势','3',False)])
   self.assertIn('考虑锁',live.shop(s)[1])
   s.update(gold='5')
   self.assertIn('考虑买',live.shop(s)[1])
  finally:live.context,live.reminder=old
 def test_catalog(self):
  self.assertEqual(len(RULES),55)
  self.assertEqual(set(RULES),set(labels))
  for n in RULES:
   weight,why=shop_rank(n,set(),None,{})
   self.assertTrue(why)
   self.assertIsInstance(weight,int)
 def test_combinations(self):
  for a,b in itertools.combinations(RULES,2):
   own={a,b}
   cards=hand('7','Q')
   deck=[[3,'7','',True],[3,'Q','',True],[0,'8','',False],[2,'K','',False]]
   score=27 if '歌利亚' in own else 17
   effects,prob,_,_=simulate(score,35,cards,own,deck,'',0,{'壮大':'S'},set())
   self.assertTrue(-1<=prob<=100)
   self.assertGreaterEqual(settle(own,score,cards,earned(own,cards),2)[0],0)
   self.assertTrue(shop_rank(a,{b},deck,{})[1])
 def test_timing(self):
  self.assertEqual(outcome(31,0,'8',51,{'虚张声势','歌利亚'}),(49,46))
  self.assertEqual(outcome(31,0,'Q',51,{'虚张声势','歌利亚'}),(41,46))
  self.assertEqual(outcome(31,0,'8',51,{'虚张声势','歌利亚','夺城'}),(49,50))
  self.assertEqual(outcome(22,2,'8',26,{'虚张声势','歌利亚'}),(20,21))
  self.assertEqual(outcome(18,0,'9',21,{'裁军'},0,hand('8','6','4')),(19,21))
  self.assertEqual(outcome(19,0,'4',21,{'换血','绯色之形','壮大'},0,[],'H',{'壮大':'H'}),(23,23))
  self.assertEqual(outcome(19,0,'5',21,{'换血','黑色幽默','忌惮'},0,[],'C'),(23,24))
 def test_sets(self):
  self.assertEqual(earned({'传承','数值膨胀','孤注一掷'},hand('Q','J','K')),15)
  self.assertEqual(settle({'三位魔王','联姻','众王之礼'},30,hand('J','K','Q'),0),(69,9,2))
  self.assertEqual(settle({'三位魔王'},30,hand('Q','Q','K'),0)[0],30)
  self.assertEqual(settle({'7的解放','7的赠物'},21,hand('7','7','7'),3),(45,5,0))
  self.assertEqual(settle({'7的解放','7的赠物'},18,hand('7','7','4'),3),(21,2,0))
  self.assertEqual(limit_delta({'列王'},hand('J','K'),'Q','D',{}),3)
  self.assertEqual(limit_delta({'列王'},hand('J','K','Q'),'Q','D',{}),0)
  self.assertEqual(limit_delta({'双生子'},hand('K'),'10','D',{}),0)
  self.assertEqual(limit_delta({'双生子'},hand('K'),'7','D',{}),1)
  self.assertEqual(earned({'双生子'},hand('J','10')),1)
 def test_color(self):
  self.assertEqual(settle({'花车游行','集群'},8,hand('2','6'),0),(15,4,0))
  self.assertEqual(settle({'花车游行','集群'},8,[('2','H'),('6','?')],0),(9,0,0))
  self.assertEqual(earned({'积累','昭示赤诚'},hand('2','5','6')),5)
  self.assertEqual(opening({'同化','分支','授勋'},[[3,'Q','',False]]*6,{'分支':'H'}),17)
 def test_economy(self):
  self.assertEqual(settle({'簇拥','末位之金','消耗战','金块增殖'},20,hand(*(['A']*15)),2,6),(40,9,0))
  self.assertEqual(settle({'孤注一掷','金块增殖','联姻'},20,hand('K','K'),6),(29,0,0))
  self.assertEqual(economy({'换血','不义之财'},[],'3','H',{}),-1)
  self.assertEqual(economy({'换血','孤注一掷'},[],'3','H',{}),0)
 def test_rescue(self):
  self.assertEqual(rescue(23,21,{'命结'}),(2,21))
  self.assertEqual(rescue(23,21,{'复生'}),(23,23))
  self.assertEqual(rescue(30,21,{'暴君'}),(30,31))
  self.assertEqual(rescue(29,21,{'暴君'}),(29,21))
  self.assertEqual(rescue(24,21,{'7的挽歌'}),(21,21))
  self.assertEqual(rescue(25,21,{'7的挽歌'}),(25,21))
  self.assertEqual(rescue(24,21,{'复生','命结'}),(24,21))
 def test_uncertainty(self):
  self.assertEqual(simulate(21,25,hand('7','7','7'),{'壮大'},None,'',0,{},set())[1],-1)
  self.assertEqual(simulate(21,25,hand('7','7','7'),{'入伍检查'},None,'',0,{},set())[1],-1)
  self.assertEqual(remaining([[3,'3','',True],[0,'4','黄金',False],[2,'9','',False]],hand('3'),'黄金',set()),[('4','S','黄金')])
if __name__=='__main__':unittest.main()
