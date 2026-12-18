"""Session-local, event-driven strategic coaching. No frame data reaches Ollama."""
from collections import Counter,deque
import time, threading
import planner,shopguide,rules

SEATS=('上家','左家','右家')
COLORS=dict(zip(planner.SUITS,rules.COLOR))
def summary(deck):
 return tuple(sorted((i,n,t) for i,n,t,h in deck or [] if n!='?'))

def plans(own,deck,choice,slots,urgent,final):
 route,_=shopguide.build(own,deck,choice)
 if route=='未定' and any(rules.RULES[n][0]=='扩军' for n in own):route='扩军'
 main=shopguide.suit(own,deck,choice)
 cards=[n for _,n,_,_ in deck or [] if n!='?']
 big=sum(rules.face(n)>=8 for n in cards)
 small=sum(rules.face(n)<=3 for n in cards)
 left=4-slots
 options=[]
 def add(title,targets,why,avoid):
  allowed=[n for n in targets if n not in own and (left or n not in rules.RULES or n in rules.EXTRA)]
  if allowed:options.append((title,'、'.join(allowed[:2]),why,avoid))
 if urgent or final:
  add('保住本轮' if urgent else '决赛抢分',['命结','复生','数值膨胀','容器扩张'],'优先本轮能触发的保护或加分','慢速经济和高价刷新')
 if route=='同花':
  if main:
   count=sum(planner.SUITS[i]==main or t=='多彩' for i,n,t,h in deck or [])
   off=len(cards)-count
   if off>0:
    add('统一'+main,['花色变化','变形'],f'按快照还差{off}张，先改异色牌','杂色牌包')
   add('补'+main+'低点',[main+'牌包','壮大',COLORS[main]],f'已有{count}张可用，优先A、2、3' if cards else '补主花色，优先低点','大牌包和杂色牌包')
   if big and cards:
    add('降低同花点数',['随机变化',main+'牌包'],f'快照有{big}张大牌，见变A优先改大牌','无条件补大牌')
  else:add('先定主花色',['分支','汇聚','花色变化'],'先核对已选花色，再统一牌库','混买不同花色')
  add('同花连续得分',['分支','积累','集群','壮大'],'同花占比越高，连续得分越稳','不配套的流派核心')
 elif route=='纯7':
  add('凑齐三个7',['7的解放','7的执着','随机变化'],f'快照有{cards.count("7")}张7，优先改7或删杂牌' if cards else '先核对7的数量，优先改7或删杂牌','补入非7牌')
  add('守住21点',['7的挽歌','命结','附术变化'],'有7的解放时保留恰好21点','盲目扩牌')
 elif route=='肖像':
  missing='、'.join(sorted(rules.FACES-set(cards)))
  add('补齐肖像',['肖像牌包','三位魔王','列王'],'快照缺'+missing if cards and missing else '保留J、Q、K各一张','补数字牌')
  add('肖像连抽',['传承','联姻','命结'],'优先连续抽肖像的收益','无关转型')
 elif route=='快速冲分':
  add('少抽冲高分',['虚张声势','夺城','容器扩张','命结'],'尽量少抽，注意下一抽的上限','多抽流组件')
  if '夺城' in own:add('触发夺城',['大牌牌包','附术变化'],'优先8至10，先看超限风险','盲目补肖像')
 elif route in ('多抽','扩军'):
  add('小牌多抽',['小牌牌包','随机变化'],f'快照有{small}张低点，优先大牌变A' if cards else '优先A、2、3，延长抽牌次数','大牌包和裁军')
  add('扩充牌库',['兵源完备','消耗战','扩军'],'优先能利用牌库张数的效果','无收益的删牌')
  add('提高连抽收益',['双生子','簇拥','积累'],'把抽牌次数换成额外分','虚张声势')
 else:
  if main and cards:
   count=sum(planner.SUITS[i]==main for i,n,t,h in deck)
   if count>=3:add('考虑'+main+'同花',['分支','汇聚',COLORS[main]],f'快照有{count}张{main}，先找配套祝福','提前囤杂色大牌')
  if small>=4:add('考虑多抽',['双生子','簇拥','小牌牌包'],f'已有{small}张低点，适合连续抽牌','过早拿大牌')
  if cards.count('7')>=3:add('考虑纯7',['7的解放','7的执着'],'快照已有三张7，可尝试21翻倍','补入非7')
  if sum(n in rules.FACES for n in cards)>=4:add('考虑肖像',['联姻','列王'],'肖像基础足，优先看配套祝福','盲目转型')
 if not urgent and not final and slots<2 and '孤注一掷' not in own:
  add('先积累经济',['金块增殖'],'早拿每轮多3金，留钱等核心','连续付费刷新')
 if not options or (left and route=='未定'):
  add('稳住当前分数',['容器扩张','数值膨胀','命结','附术变化'],'先补可直接生效的加分或保护','硬转新流派')
 if urgent:
  options=[item for item in options if item[0] not in ('扩充牌库','考虑纯7','考虑肖像','考虑多抽')]
 return route,options

def rival_line(rivals):
 for i,(tags,size,sevens,low) in enumerate(rivals):
  seat=SEATS[i]
  if '7的解放' in tags or sevens>=3:return seat+'有纯7威胁，留意21翻倍'
  if '三位魔王' in tags:return seat+'有三位魔王，留意JQK'
  if '忌惮' in tags:return seat+'每抽一次，全桌上限+2'
  if '集群' in tags:return seat+'同花结算可能再加6分'
  if '兵源完备' in tags or size>=16:return seat+'靠牌库成长，别只顾攒钱'
  if size>=6 and low*2>=size:return seat+'小牌多，可能连续追分'
  if set(tags)&rules.PROTECT:return seat+'有保护，先确认是否用过'
 return '尚未看到需要专门应对的组合'

class Strategy:
 def __init__(self):
  self.epoch=None
  self.result=None
  self.next_call=0
  self.failed_until=0
 def reset(self,epoch):
  self.epoch=epoch
  self.last=None
  self.key=None
  self.result=None
  self.deck=()
  self.rivals=[((),0,0,0)]*3
  self.history=deque(maxlen=4)
  self.urgent=self.final=self.stale=False
  self.shop=None
  self.seen=False
  self.picked=None
  self.round=0
  self.out=set()
  self.focus=None
  self.refresh_needed=False
  self.last_gold=None
  self.shelf=[]
 def launch(self,advisor,key,prompt,options):
  advisor.busy=True
  self.next_call=time.monotonic()+2.5
  def work():
   try:
    idx=planner.request(prompt,list(range(1,len(options)+1)),7)
    self.result=(key,options[idx-1])
   except Exception:
    self.failed_until=time.monotonic()+15
   finally:advisor.busy=False
  threading.Thread(target=work,daemon=True).start()
 def observe(self,c,tracker,advisor,market,battle,lead):
  if self.epoch!=c.epoch:self.reset(c.epoch)
  now=time.monotonic()
  if market is not None:
   if not self.shop:
    self.round+=1
    self.stale=True
    self.last_gold=None
   self.shelf=self.shop['items'] if self.shop else []
   self.shop=market
   if market['gold'].isdigit():
    new=int(market['gold'])
    if self.last_gold is not None and new<self.last_gold and self.shelf and len(market['items'])<len(self.shelf):self.refresh_needed=True
    self.last_gold=new
  if battle:
   self.shop=None
   self.seen=True
   self.focus=lead
   if getattr(c,'known_life',False):self.urgent=c.critical
   self.out={i for i,v in enumerate(tracker.eliminated) if v>=2}
   self.final=len(self.out)==2
  if c.deck:
   self.deck=summary(c.deck);self.stale=self.refresh_needed=False
  for i,a in enumerate(tracker.archive):
   if i in self.out:
    self.rivals[i]=((),0,0,0);continue
   tags,size,sevens,low=self.rivals[i]
   if a['owned']:tags=tuple(sorted(a['owned']))
   if a['deck']:
    ranks=[n for _,n,t,h in a['deck'] if n!='?']
    size=len(ranks);sevens=ranks.count('7');low=sum(x in ('A','2','3') for x in ranks)
   self.rivals[i]=(tags,size,sevens,low)
  own=c.effective()
  if not (own or self.deck or self.shop or self.seen):
   return ['整局方向 · 等待开局','先进入牌桌或商店','','','','','']
  slots=len(own-rules.EXTRA)
  if self.shop and self.shop['slots'].isdigit():slots=max(slots,int(self.shop['slots']))
  choice={k:v for k,v in c.choice.items() if k in own}
  shelf=tuple((n,p) for i,n,p,l in self.shop['items'] if n!='?') if self.shop else ()
  deck=[(*x,False) for x in self.deck]
  route,options=plans(own,deck,choice,slots,self.urgent,self.final)
  facts=(c.epoch,tuple(sorted(own)),self.deck,tuple(sorted(choice.items())),slots,self.urgent,self.final)
  key=(facts,self.round,tuple(self.rivals),shelf,self.last_gold)
  if key!=self.key:
   self.key=key;self.since=now
   if self.last!=facts:self.picked=None
   self.last=facts
  if now-self.since>=.35 and (own or deck):
   stamp=(self.round,route,slots,len(deck))
   if not self.history or self.history[-1]!=stamp:self.history.append(stamp)
  received=self.result
  if received and received[0]==key:self.picked=received
  ai=advisor.enabled
  offline=now<max(self.failed_until,advisor.retry)
  if ai and not offline and len(options)>1 and not advisor.busy and now>=self.next_call and now-self.since>=.5 and (not self.picked or self.picked[0]!=key):
   prompt=('四人21点，只有第一不扣血。给整局下一阶段选一个方向，非当下购买。根据已拥有祝福、手牌库和对手趋势决定继续或转型，保命优先。输出pick编号。'
    +f'历次(进店次数,路线,槽位,牌数){list(self.history)} 已有{sorted(own)} 选色{choice} 上次牌库(S黑桃D方片C梅花H红桃){[rules.SUIT[i]+n for i,n,t in self.deck]}'
    +f'上次余额{self.last_gold} 当前货架{shelf} 已见对手(祝福,总数,7数,低点数){self.rivals} 残血{self.urgent} 决赛{self.final}'
    +str(list(enumerate(options,1))))
   self.launch(advisor,key,prompt,options)
  selected=self.picked[1] if self.picked else options[0]
  title,goals,why,skip=selected
  status='本地规则'
  if ai:
   if self.picked:status=planner.AI_NAME if self.picked[0]==key else planner.AI_NAME+' · 上次方向'
   elif offline:status='本地 · AI暂不可用'
   elif len(options)>1:status='本地 · 等待AI'
  mode='残血' if self.urgent else '决赛' if self.final else route
  money='优先保命' if self.urgent else '优先战力' if self.final or '孤注一掷' in own else '酌留2金' if slots>=4 else '酌留3金'
  hint='暂时无需翻看对手资料'
  if not deck or self.refresh_needed or (self.stale and battle):hint='打开自己的牌库，更新剩余牌'
  elif self.focus is not None and not self.shop:
   i=self.focus
   tags,size,seven,low=self.rivals[i]
   if not tags:hint=f'分差较小，选看{SEATS[i]}祝福'
   elif not size and ('7的解放' in tags or '三位魔王' in tags):hint=f'选看{SEATS[i]}牌库，核对关键牌'
  if hint.startswith('暂时') and (own&rules.CHOICE)-choice.keys():hint='在祝福与牌库中核对指定花色'
  if self.stale and deck:why='上次牌库 · '+why.replace('按快照','').replace('快照','')
  return [f'{status}  /  {mode}  ·  槽 {slots}/4',title,why,'留意  '+goals,'避开  '+skip+'  ·  '+money,rival_line(self.rivals),hint]
