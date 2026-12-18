"""Read hand faces and evaluate one draw from visible information only."""
from pathlib import Path
import cv2 as cv
import numpy as np
from deckreader import readdeck
import rules
D=dict(np.load(Path(__file__).with_name('hand11.npz')))
def match(a,b):
 return cv.minMaxLoc(cv.matchTemplate(a,b,cv.TM_CCOEFF_NORMED))[1]
def badges(im):
 g=cv.cvtColor(im,6)
 out=[]
 for x,y in [(674,406),(671,220),(544,321),(790,321)]:
  area=g[y-6:y+21,x-12:x+43]
  score,n=max((match(area,v),int(k[1:])) for k,v in D.items() if k.startswith('b'))
  out.append(n if score>.84 else 0)
 return out
def hand(im):
 a=im[511:550,412:885,1]
 cards=[]
 parts=sorted(b for b in cv.connectedComponentsWithStats((a<158).astype('uint8'))[2][1:].tolist() if 22<=b[3]<=30 and 6<=b[2]<=40 and 3<=b[1]<=10)
 while parts:
  x,y,w,h,_=parts.pop(0)
  if w<=12 and parts and 0<=parts[0][0]-x-w<=4 and 16<=parts[0][2]<=23:
   u,v,z,t,_=parts.pop(0)
   w=u+z-x;h=max(y+h,v+t)-min(y,v);y=min(y,v)
  q=cv.resize((a[y:y+h,x:x+w]<158).astype('float32'),(22,26),interpolation=cv.INTER_AREA)
  loss,n=min((np.abs(v-q).mean(),k[1]) for k,v in D.items() if k.startswith('r'))
  # A thin vertical seam between overlapping cards is not another rank.
  # Keep a two-part 10 (merged above) and genuine unreadable faces.
  if w<=12 and loss>=.16 and any(0<u-x<22 and z>=16 for u,v,z,t,_ in parts):continue
  accepted=loss<.16
  if n=='7' and .16<=loss<.18:
   other=min(np.abs(v-q).mean() for k,v in D.items() if k.startswith('r') and k[1]!='7')
   accepted=other-loss>.10
  mid=412+x+w//2
  area=im[546:580,mid-23:mid+23,1]
  score,s=max((match(area,v),k[1]) for k,v in D.items() if k.startswith('s'))
  cards.append((('10' if n=='T' else n) if accepted else '?',s if score>.81 else '?'))
 return cards
def value(n):
 return 1 if n=='A' else 10 if n in ('J','Q','K') else int(n)
def total(low,aces,cap):
 # Count every A as 1 first. Each independent upgrade to 11 costs 10.
 return low+10*min(aces,max(0,(cap-low)//10))
def ace_split(cards,me,cap,owned=()):
 # Return both counts. Zero high aces is a valid hand, not a failed read.
 # Hand faces are already modified by 换血. 歌利亚 adds points outside the face.
 if not cards or any(n=='?' for n,_ in cards):return None
 low=sum(value(n)+(10 if '歌利亚' in owned and n.isdigit() else 0) for n,_ in cards)
 count=sum(n=='A' for n,_ in cards)
 if total(low,count,cap)!=me:return None
 high=(me-low)//10
 return high,count-high

def soft_count(cards,me,cap,owned=()):
 split=ace_split(cards,me,cap,owned)
 return split[0] if split is not None else None

def ace_note(cards,soft):
 count=sum(n=='A' for n,_ in cards)
 if not count:return ''
 if soft is None:return 'A 点待核对'
 return f'{count}张A · 11点×{soft}  1点×{count-soft}'

def recover_held(cards,deck,me,cap,own):
 # Only repair a partial read when the held snapshot matches both the score
 # and every visible face. A profile lists suits, not draw order.
 if not deck or own&{'裁军','换血','一即为三'} or not cards:return cards
 if not any(h and n=='A' for _,n,_,h in deck):return cards
 if soft_count(cards,me,cap,own) is not None:return cards
 held=[(n,'SDCH'[i]) for i,n,_,h in deck if h]
 if not any(n=='A' for n,_ in held) or len(held)<len(cards) or soft_count(held,me,cap,own) is None:return cards
 left=held.copy()
 for rank,suit in sorted(cards,key=lambda c:(c[0]=='?',c[1]=='?')):
  idx=next((j for j,(n,s) in enumerate(left) if rank in ('?',n) and suit in ('?',s)),None)
  if idx is None:return cards
  left.pop(idx)
 return held

def next_limit(cap,n,owned):
 # The displayed cap already includes permanent increases.
 return cap-5*('虚张声势' in owned)+4*('夺城' in owned and n.isdigit() and int(n)>=8)

def outcome(me,soft,n,cap,owned,aces=None,cards=(),suit="?",choice=None):
 if aces is None:
  aces=sum(rank=='A' for rank,_ in cards) if cards else soft
 v=value(n)
 if n.isdigit():
  if '换血' in owned and v>=5:v-=1
  if '歌利亚' in owned:v+=10
 limit=next_limit(cap,n,owned)+rules.limit_delta(owned,cards,n,suit,choice or {})
 if '裁军' in owned and len(cards)>=3:
  old=cards[0][0]
  v-=value(old)+10*('歌利亚' in owned and old.isdigit())
  aces-=int(old=='A')
 return total(me-10*soft+v,aces+int(n=='A'),limit),limit

def after(me,soft,n,cap,owned):
 return outcome(me,soft,n,cap,owned)[0]

def remaining(deck,cards,back,own):
 if not deck:return []
 # Remove the cards already marked held, then subtract newly exposed faces.
 extra=sorted(cards,key=lambda card:card[1]=="?")
 pool=[]
 for i,n,tag,held in deck:
  if not held:
   pool.append((n,'SDCH'[i],tag))
   continue
  j=next((j for j,(rank,suit) in enumerate(extra) if rank==n and suit in ('?','SDCH'[i])),None)
  if j is None:return []
  extra.pop(j)
 for n,s in extra:
  if '换血' in own and n.isdigit() and int(n)>=4:return []
  matches=[i for i,(rank,suit,tag) in enumerate(pool) if rank==n and s in ('?',suit)]
  if not matches or (back and len({pool[i][2] for i in matches})>1):return []
  pool.pop(matches[0])
 return [c for c in pool if not back or (c[2] or '普通')==back]

RANKS=('A','2','3','4','5','6','7','8','9','10','J','Q','K')
def simulate(me,cap,cards,own,deck,back,base_risk,choice,ready):
 soft=soft_count(cards,me,cap,own)
 aces=sum(n=='A' for n,_ in cards)
 candidates=remaining(deck,cards,back,own) if soft is not None else []
 if '一即为三' in own and deck and len(cards)!=sum(h for _,_,_,h in deck):candidates=[]
 if '裁军' in own and len(cards)>=3 and deck and sum(1 for *_,h in deck if h)!=len(cards):candidates=[]
 if '入伍检查' in own and (not deck or len(deck)>=12):return [],-1,'三选一',soft
 if '裁军' in own and soft is None:return [],-1,'核对首牌',soft
 if soft is None and (aces or any(n=='?' for n,_ in cards) or (deck and any(h and n=='A' for _,n,_,h in deck))):
  return [],-1,'需核对手牌',soft
 if '壮大' in own and not choice.get('壮大'):return [],-1,'需选花色',soft
 if '换血' in own and '夺城' in own and (not candidates or any(n=='8' for n,_,_ in candidates)):
  return [],-1,'8点顺序待核',soft
 if any(tag=='多彩' for n,s,tag in candidates) and own&{'壮大','绯色之形','黑色幽默'}:
  return [],-1,'多彩花色待核',soft
 if candidates:
  draws=[]
  for n,s,tag in candidates:
   raw,limit=outcome(me,soft,n,cap,own,aces,cards,s,choice)
   x,lim=rules.rescue(raw,limit,ready)
   draws.append((x,lim,s,n,raw,limit))
  return draws,round(100*sum(x>lim for x,lim,*_ in draws)/len(draws)),'牌库估算',soft
 if own&rules.DYNAMIC:
  if soft is None and own&{'双生子','列王'}:return [],-1,'需核对手牌',soft
  possibilities=[rules.rescue(*outcome(me,soft or 0,n,cap,own,aces if soft is not None else 0,cards,s,choice),ready) for n in RANKS for s in rules.SUIT]
  if all(x<=limit for x,limit in possibilities):return [],0,'按祝福',soft
  if soft is not None and all(x>limit for x,limit in possibilities):return [],100,'按祝福',soft
  return [],-1,'需查看牌库',soft
 if ready:return [],-1,'需查看牌库',soft
 if soft:return [],0,'普通抽牌',soft
 if deck and soft is not None:return [],-1,'请重读牌库',soft
 return [],base_risk,'基础',soft

def draw_model(me,cap,cards,own,deck,back,base_risk):
 draws,r,source,soft=simulate(me,cap,cards,own,deck,back,base_risk,{},set())
 return [x[:3] for x in draws],r,source,soft

class Context:
 def __init__(self):
  self.owned=set()
  self.choice={}
  self.ready=set()
  self.manual=set()
  self.excluded=set()
  self.rivals=[]
  self.epoch=0
  self.shopdeck=None
  self.in_shop=False
  self.last_hand=None
  self.detail=''
  self.past_first=False
  self.empty_shop=0
  self.critical=False
  self.rival_caps=[]
  self.deck=None
 def effective(self):
  return (self.owned|self.manual)-self.excluded
 def visit(self,s):
  if not self.in_shop:
   self.ready.clear()
   self.shopdeck=self.deck
   self.in_shop=True
   self.last_hand=None
  elif self.deck is not None:
   # The player opened the deck again after a purchase in this shop.
   self.shopdeck=self.deck
  self.deck=None
  empty=s['slots']=='0' and not s['owned'] and not s.get('extra')
  self.empty_shop=self.empty_shop+1 if empty else 0
  if self.empty_shop==2 and self.owned:
   self.epoch+=1
   self.excluded.clear()
   self.manual.clear()
   self.choice.clear()
   self.shopdeck=None
   self.owned.clear()
  if s['owned']:
   # No sale between shop screenshots. Ignore transient missing symbols.
   if s['slots']=='0':
    self.owned.clear()
   self.owned.update(s['owned'])
 def view(self,im):
  g=im[255:554,490:609,1]
  found={k[4:] for k,t in D.items() if k.startswith('name') and match(g,t)>.88}
  deck=readdeck(im)
  if not deck:found.update(rules.profile_icons(im))
  if found:
   self.owned.update(found)
   return ['我的祝福','已同步 '+' '.join(sorted(found)),'回到牌桌后计算抽牌风险']
  if not deck:return None
  self.deck=deck if all(n!='?' for _,n,_,_ in deck) else None
  if self.in_shop and self.deck is None:self.shopdeck=None
  if not self.deck:return ['牌库未读全','有牌面无法确认，请保持画面无遮挡','本次不按牌库计算']
  return ['牌库 · 已读取 '+str(len(deck))+' 张','回到牌桌后核对手牌与剩余牌','已识别祝福 '+str(len(self.effective()))+' 个']
 def evaluate(self,im,me,cap,opp,bust,r,preview,back,bonus_data=None):
  cards=hand(im)
  self.in_shop=False
  self.empty_shop=0
  own=self.effective()
  cards=recover_held(cards,self.deck,me,cap,own)
  self.detail=''
  state=(me,cap,tuple(n for n,s in cards))
  if self.last_hand and self.last_hand!=state and self.ready:self.ready.clear()
  self.last_hand=state
  if '歌利亚' in own and me<10 and any(n.isdigit() for n,s in cards):
   return ['点数变化中，等待确认','数字牌与读数不符','已计入歌利亚']
  bonus,*other=badges(im) if bonus_data is None else bonus_data
  for i,tags in enumerate(self.rivals):other[i]=max(other[i],rules.earned(tags,[]))
  base_bonus=max(bonus,rules.earned(own,cards)+rules.opening(own,self.deck,self.choice))
  suits={s for _,s in cards if s!='?'}
  parade='花车游行' in own
  lead=max((v+b for v,b,lost in zip(opp,other,bust) if v is not None and not lost),default=-1)
  unseen=max(0,len(self.deck)-len(cards)) if self.deck and soft_count(cards,me,cap,own)!=None and not own&{'一即为三','裁军'} else None
  score,income,healing=rules.settle(own,me,cards,base_bonus,unseen)
  self.score_now=score
  ready=self.ready&own&rules.PROTECT
  if len(ready)>1:ready=set()
  draws,risk,source,soft=simulate(me,cap,cards,own,self.deck,back,r,self.choice,ready)
  safe=bool(soft) and risk==0
  dynamic=bool(own&rules.DYNAMIC)
  limits=[d[5] for d in draws] or [next_limit(cap,n,own)+rules.limit_delta(own,cards,n,s,self.choice) for n in RANKS for s in rules.SUIT]
  ceiling=min(limits)
  ahead=score>lead and lead>=0
  projected=[]
  gold=[]
  for x,lim,s,n,raw,original in draws:
   new=cards+[(n,s)]
   if '裁军' in own:new=new[-3:]
   delta=rules.earned(own,cards+[(n,s)])-rules.earned(own,cards)
   pts,coins,hp=rules.settle(own,x,new,base_bonus+delta,None if unseen is None else unseen-1)
   projected.append(pts if x<=lim else -1)
   gain=rules.economy(own,cards,n,s,self.choice)
   if raw>original and '复生' in ready and '孤注一掷' not in own:gain+=3
   gold.append((coins if x<=lim else 0)+gain)
  if me>cap:return ['已超限，等待结算',f'我 {me}/{cap}   超出 {me-cap} 点','核对实际触发效果']
  if risk==100:tip='停牌，下一抽必超限'
  elif me==cap and not (soft and lead>score and projected and max(projected)>=lead) and not own&{'裁军','列王','忌惮','夺城'}:tip='停牌，已满点'
  elif '三位魔王' in own and score>=66 and len(cards)==3:tip='停牌，保留三位魔王'
  elif '7的解放' in own and me==21 and score>=lead:tip='停牌，保留21翻倍'
  elif projected and lead>=0:
   good=sum(x>=lead for x in projected)
   if score>=lead and min(projected)<lead:tip='倾向停牌，保住当前名次'
   elif score<lead and not good:tip='单抽难追，考虑保名次' if risk else '建议抽牌继续追分'
   elif score<lead:tip='争第一可抽牌'
   elif max(projected)<=score:tip='建议停牌'
   elif risk==0:tip='建议抽牌'
   else:tip='领先，倾向停牌'
  elif safe and ahead and cap-me<=4:tip='倾向停牌，A降点可能落后'
  elif risk==0 or (not dynamic and risk<0 and cap-me>=10):tip='建议抽牌'
  elif ahead and all(v is not None for v in opp):tip='领先，倾向停牌'
  elif dynamic and risk<0:tip='先查看牌库再决定'
  elif lead>score and risk>=0:tip='争先可抽牌' if risk<65 else '追分风险高，考虑停牌'
  elif lead==score and risk>=0:tip='同分，倾向停牌' if risk>=50 else '同分，争先可抽'
  else:tip='暂缓，核对对手点数'
  if source=='三选一':tip='入伍检查，核对三张候选'
  if source in ('需选花色','8点顺序待核','多彩花色待核','核对首牌','需核对手牌','请重读牌库'):tip='信息不全，暂缓判断'
  protection=own&rules.PROTECT
  if protection and not ready and risk!=0:
   self.detail='保护待核 · '+'、'.join(sorted(protection))
   if risk==100:tip='必超限，先核对保护'
  elif ready:self.detail='假设可触发 · '+next(iter(ready))
  elif projected:
   self.detail=f'单抽不低于对手当前分 {sum(x>=lead for x in projected)}/{len(projected)}' if lead>=0 else '按已读牌库计算'
   if '孤注一掷' not in own and any(x!=income for x in gold):
    self.detail+=f'  金币差 {sum(gold)/len(gold)-income:+.1f}'
  elif income or healing:self.detail=f'停牌祝福收益 {income} 金  回复 {healing} 点'
  elif '消耗战' in own and unseen is None:self.detail='消耗战需查看牌库'
  elif '孤注一掷' in own:self.detail='孤注一掷 · 后续无收入'
  if (own&rules.CHOICE)-self.choice.keys():self.detail='在祝福与牌库中选择花色'
  if '消耗战' in own and unseen is None:self.detail='消耗战需查看牌库'
  if protection and not ready and risk!=0:self.detail='保护待核 · '+'、'.join(sorted(protection))
  if '不义之财' in own and '孤注一掷' not in own and not self.detail:self.detail='不义之财 · 再抽扣2金'
  if self.critical and me<cap and source!='三选一' and not (protection and not ready and risk!=0):
   if score<lead and projected and max(projected)>=lead:
    tip='必须争先，建议抽牌'
   elif score<lead and 0<=risk<100:tip='落后即淘汰，建议追分'
   elif score>=lead and projected and risk not in (-1,100):
    threat=max((v+other[i] for i,v in enumerate(self.rival_caps) if v and not bust[i] and opp[i] is not None),default=-1)
    if threat>score and max(projected)>score:
     tip='倾向停牌，仍可能被反超' if risk>=50 else '考虑抽牌扩大领先'
     self.detail=f'对手可见上限含加分 {threat}  ·  抽后更高 {sum(y>score for y in projected)}/{len(projected)}'
  if lead>score and getattr(self,'insights',None):
   gap=lead-score
   self.insights[0]=f'落后{gap}分 · 对手停牌估分'
   # A cap plus existing bonuses is a reference, not a hard ceiling.
   if lead>cap+base_bonus and risk>0 and risk<100 and not dynamic and source!='三选一' and (not projected or max(projected)<lead) and not own&{'7的解放','三位魔王'}:
    tip='追分需额外加成' if self.critical else '满点仍差分，谨慎追牌'
    self.detail=f'上限加已有分约{cap+base_bonus}，还需额外{lead-cap-base_bonus}分'
  elif lead>=0 and getattr(self,'insights',None):
   self.insights[0]=f'暂时领先{score-lead}分 · 留意结算' if score>lead else '当前同分 · 留意结算顺序'
  cleared=len(bust)==3 and all(bust)
  if cleared:
   tip='建议停牌，对手均已出局或爆牌'
   self.detail='核对对手状态，避免继续抽牌超限'
  line=f'我 {me}/{cap}  估分{score}  对手 '+('均出局或爆牌' if cleared else str(lead) if lead>=0 else '?')
  if risk<0:info=source+' · 超限未知'
  else:
   info=source+'爆牌'+str(risk)+'%'

  if own & (rules.DYNAMIC-{'换血'}):
   span=str(ceiling)+(f'～{max(limits)}' if max(limits)!=ceiling else '')
   info=f'下抽上限{span}  '+('超限未知' if risk<0 else f'超限{risk}%')
   if draws:info+=f'({sum(x>lim for x,lim,*_ in draws)}/{len(draws)})'
   if '歌利亚' in own:info+='  数字+10'
   if risk<0 and source!='需查看牌库':self.detail=source
  if source=='需核对手牌' and not cleared:
   tip='手牌待确认，暂缓判断'
   self.detail='请等点数稳定，或打开自己的牌库核对'
  note=ace_note(cards,soft)
  if note:info+='  /  '+note
  return [('预判 · ' if preview else '')+tip,line,info]
