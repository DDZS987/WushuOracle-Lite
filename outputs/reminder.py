"""Per-round page checklist. Keep portrait patches in memory, never on disk."""
from pathlib import Path
import numpy as np
import cv2 as cv
R=dict(np.load(Path(__file__).with_name('remind.npz')))
def corr(area,template):
 return cv.minMaxLoc(cv.matchTemplate(area,template,cv.TM_CCOEFF_NORMED))[1]

from rules import profile_icons
from deckreader import readdeck
class Reminder:
 def __init__(self):
  self.archive=[{'deck':None,'owned':set()} for _ in range(3)]
  self.mode='idle'
  self.seen=[0]*3
  self.faces=[]
  self.eliminated=[0]*3
  self.pending=None
  self.shops=0

 def shop(self):
  self.shops+=1
  if self.shops==2:self.archive=[{'deck':None,'owned':set()} for _ in range(3)]
  self.pending=None
  if self.shops>=2:self.mode='shop'

 def table(self,im):
  if self.mode!='battle':
   self.seen=[0]*3
   self.eliminated=[0]*3
   self.archive=[{'deck':None,'owned':set()} for _ in range(3)]
   self.mode='battle'
  self.shops=0
  self.pending=None
  self.faces=[im[y-24:y+24,x-24:x+24].copy() for x,y in ((720,62),(208,426),(1095,426))]
  for i,(x,y) in enumerate(((647,174),(388,352),(904,352))):
   if max(corr(im[y-24:y+24,x-64:x+64,1],R[k]) for k in ('out','out2','out3'))>.77:
    self.eliminated[i]=min(2,self.eliminated[i]+1)
   elif self.eliminated[i]<2:self.eliminated[i]=0

 def profile(self,im):
  v=im[:,:,1]
  _,a,_,(x,y)=cv.minMaxLoc(cv.matchTemplate(v[11:61,22:130],R['info'],5))
  if a<.81:
   self.pending=None
   return None
  if x<14:im=cv.copyMakeBorder(im[:-8,:-8],8,0,8,0,cv.BORDER_CONSTANT)
  self.aligned=im
  g=im[:,:,1]
  if corr(g[180:216,165:204],R['self'])>.79:
   self.pending=None
   return 'self'
  def wait(msg):
   self.pending=None
   return ['对手资料',msg,'只标记看过的页面，不写入我的牌库']
  if self.mode!='battle' or not self.faces:return wait('请先回牌桌，确认三家位置')
  k=1 if corr(g[164:222,1040:1215],R['deck'])>.82 else 2 if corr(g[164:222,737:916],R['buff'])>.82 else 0
  if not k:return wait('切到牌库或巫术祝福')
  patch=im[186:231,112:157]
  crops=[cv.resize(patch,(n,n),interpolation=cv.INTER_AREA) for n in (25,27,28,29,30)]
  (a,i),(b,_),_=sorted([(max(corr(f,t) for t in crops),i) for i,f in enumerate(self.faces)],reverse=True)
  if a<.71 or a-b<.105 or self.eliminated[i]>=2:return wait('头像不明确，请回牌桌后再打开')
  if self.pending==(i,k):
   self.seen[i]|=k
   if k==1:
    deck=readdeck(im)
    if deck:self.archive[i]['deck']=deck
   else:self.archive[i]['owned'].update(profile_icons(im))
  self.pending=(i,k)
  label=('上家','左家','右家')[i]+' · '+('牌库' if k==1 else '祝福')
  note='已查看' if self.seen[i]&k else '请停留片刻'
  rec=self.archive[i]
  cards=rec['deck'] or []
  if k==1:msg=f'已解析 {sum(n!="?" for _,n,_,_ in cards)} 张 · 可能未读全'
  else:msg='  '.join(sorted(rec['owned'])) or '未读到完整图标，可缓慢滚动'
  return [label,note,msg]

 def lines(self):
  if self.mode!='battle':
   return ['商店结束后查看对手资料' if self.mode=='shop' else '回到牌桌后开始提醒','','','']
  flags=['out' if e>=2 else str(s) for e,s in zip(self.eliminated,self.seen)]
  left=sum(2-(int(f)&1)-(int(f)>>1) for f in flags if f!='out')
  return [f'本轮还需查看 {left} 页' if left else '本轮对手资料已查看完毕']+flags


