import unittest,io
from unittest.mock import patch
from live import Context,Reminder,read_frames

class LiveChecks(unittest.TestCase):
 def test_partial_reads(self):
  class Chunks(io.BytesIO):
   def readinto(self,view):return super().readinto(view[:4093])
  size=1280*720*3
  pipe=Chunks(b'A'*size+b'B'*size+b'partial')
  self.assertEqual([(int(im[0,0,0]),int(im[-1,-1,-1])) for im in read_frames(pipe)],[(65,65),(66,66)])
 def test_empty_shop(self):
  ctx=Context()
  ctx.owned.add('歌利亚')
  ctx.manual.add('虚张声势')
  blank=dict(slots='0',owned=[])
  ctx.visit(blank)
  self.assertEqual(ctx.effective(),{'歌利亚','虚张声势'})
  ctx.visit(dict(slots='1',owned=['歌利亚']))
  ctx.visit(blank)
  self.assertTrue(ctx.owned)
  ctx.visit(blank)
  self.assertFalse(ctx.effective())
  self.assertEqual(ctx.epoch,1)
 def test_rival_memory(self):
  r=Reminder()
  r.archive[0]['owned'].add('分支')
  r.shop()
  self.assertIn('分支',r.archive[0]['owned'])
  r.shop()
  self.assertFalse(r.archive[0]['owned'])
 @patch('handrules.hand',return_value=[('5','S')])
 def test_no_rivals(self,_):
  ctx=Context()
  def tip(bust):return ctx.evaluate(None,5,21,[None]*3,bust,0,False,'',[0]*4)[0]
  self.assertIn('停牌',tip([True]*3))
  self.assertNotIn('均已出局',tip([True,False,True]))
if __name__=='__main__':unittest.main()
