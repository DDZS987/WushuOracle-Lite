"""Shop and card-choice advice, based on visible offers and last deck."""
from collections import Counter
import cv2 as cv,numpy as np
import rules,planner
from handrules import D
T=dict(np.load(rules.ROOT/'shop19.npz'))
FAMILY={'集群','积累','同化'}|planner.FLOW
def suit(own,deck,choice):
 selected=set(choice.values())
 if len(selected)>1:return None
 if selected:return planner.SUITS[rules.SUIT.index(next(iter(selected)))]
 if not deck:return None
 counts=Counter(i for i,n,t,h in deck if t!='多彩')
 small=Counter(i for i,n,t,h in deck if n in ('A','2','3'))
 if not counts:return None
 return planner.SUITS[max(counts,key=lambda i:(counts[i],small[i]))]

def build(own,deck,choice):
 target=suit(own,deck,choice)
 if own&FAMILY:
  if not target:return '同花','先确认主花色，别买杂色包'
  prefix='主花色' if choice else '推测主花色'
  foreign=[n for i,n,t,h in deck or [] if t!='多彩' and planner.SUITS[i]!=target and n!='?']
  if foreign:
   rank=max(foreign,key=rules.face)
   return '同花',f'{prefix}{target} · 先把异色{rank}改为{target}'
  return '同花',prefix+target+' · 优先同色A、2、3'
 if any(n.startswith('7的') for n in own):return '纯7','找7或改7，避免混入非7牌'
 if own&planner.BURST:return '快速冲分','优先8至10' if '夺城' in own else '看上限，避免连续抽大牌'
 if any(rules.RULES.get(n,[''])[0]=='肖像' for n in own):return '肖像','补缺的J、Q、K，少拿数字牌'
 if own&{'忌惮','双生子','簇拥','末位之金','一即为三','众魂','换血'}:return '多抽','有机会把大牌换A或小点，少买大牌'
 return '未定','优先通用加分，先别盲目扩牌'

def offer(n,own,deck,choice):
 route,_=build(own,deck,choice)
 main=suit(own,deck,choice)
 ranks=[r for i,r,t,h in deck or [] if r!='?']
 if n=='花色变化':
  if route=='同花' and main:
   off=sum(planner.SUITS[i]!=main and t!='多彩' for i,r,t,h in deck or [])
   if off or not deck:return 7,'把异色转成'+main+'，保同花加分'
   return 0,'上次牌库已同花'
  return 0,'没确定主花色'
 if n=='随机变化':
  if route=='多抽' and any(rules.face(x)>=8 for x in ranks):return 5,'若有变A，把大牌改小'
  if route=='纯7':return 4,'有改7或删杂牌时再用'
  if route=='同花' and ranks and any(rules.face(x)>=9 for x in ranks):return 3,'随机选项，优先大牌变A'
  return 1,'结果不稳定'
 if n=='附术变化':return (4,'优先强化常用牌') if route!='未定' else (1,'先定流派')
 if not n.endswith('牌包'):return 0,'未知商品'
 if route=='同花':
  if main and n.startswith(main):return 7 if '汇聚' in own else 5,'补'+main+'，优先A或小点'
  return 0,'避免稀释同花'
 if route=='纯7':return (3,'只拿7') if n=='大牌牌包' else (0,'避免混入非7')
 if route=='肖像':return (6,'补缺的肖像') if n=='肖像牌牌包' else (0,'避免稀释肖像')
 if route=='多抽':return (6,'优先A、2、3') if n=='小牌牌包' else (0,'大点不利多抽')
 if '夺城' in own and n=='大牌牌包':return 5,'选8到10触发夺城'
 if '扩军' in own or '兵源完备' in own:return 4 if n=='小牌牌包' else 2,'扩牌优先低点'
 return 1,'暂不扩牌'

def match(a,k):
 return cv.minMaxLoc(cv.matchTemplate(a,T[k],5))[1]
def norm(a):
 m=(a<146).astype('uint8')
 x,y,w,h=cv.boundingRect(m)
 if min(w,h)<10:return None
 return cv.resize(m[y:y+h,x:x+w].astype('float32'),(22,26),interpolation=cv.INTER_AREA)
symbols={k:norm(T[k]) for k in rules.SUIT}
def card(g,x,y):
 crop=g[y:y+171,x:x+123]
 if crop.shape!=(171,123) or crop[6:52,54:81].mean()<190:return '?','?'
 r=norm(crop[4:56,1:52])
 s=norm(crop[62:112,1:48])
 if r is None or s is None:return '?','?'
 err,n=min((np.abs(v-r).mean(),k[1]) for k,v in D.items() if k.startswith('r'))
 loss,k=min((np.abs(v-s).mean(),k) for k,v in symbols.items())
 return ('10' if n=='T' else n) if err<.17 else '?', k if loss<.19 else '?'
def selection(im,context):
 g=im[:,:,1]
 choose=match(g[87:122,590:710],'select')>.87
 if not choose and match(g[64:110,1187:1271],'leave')<.82:return
 own=context.effective();deck=context.shopdeck or context.deck
 choice={k:v for k,v in context.choice.items() if k in own}
 main=suit(own,deck,choice)
 if choose:
  return ['选'+main if main else '选择牌库最多的花色','已有指定花色时优先保持一致','按上次牌库，数量相同优先小牌多的花色']
 pack=match(g[94:130,571:737],'pack')>.86
 if pack:
  cards=[card(cv.resize(g[251:498,x:x+178],(123,171)),0,0) for x in (321,559,797)]
 elif match(g[105:165,66:263],'change')>.84:
  cards=[card(g,x,213) for x in (573,733,894,1055)]+[card(g,x,324) for x in (653,814,974)]
 else:return
 def label(n,k):return ('♠♦♣♥'[rules.SUIT.index(k)] if k!='?' else '?')+n
 text=' '.join(label(*c) for c in cards)
 route,note=build(own,deck,choice)
 known=[(i,n,k) for i,(n,k) in enumerate(cards) if n!='?' and k!='?']
 if not known:return ['核对候选牌',note,'等牌面稳定后再选']
 if pack:
  def value(item):
   i,n,k=item
   if route=='纯7':return 20*(n=='7')
   if route=='肖像':return 20*(n in rules.FACES)+5*all(c[1]!=n for c in deck or [])
   if '夺城' in own:return 20*(n in ('8','9','10'))+rules.face(n)
   return 15*(route=='同花' and planner.SUITS[rules.SUIT.index(k)]==main)-rules.face(n)
  i,n,k=max(known,key=value)
  if route=='纯7' and n!='7':return ['未看到7，考虑放弃',text,note]
  if route=='肖像' and n not in rules.FACES:return ['没看到肖像，考虑放弃',text,note]
  if route=='同花' and main and planner.SUITS[rules.SUIT.index(k)]!=main:return ['没有读到主花色，核对后再选',text,note]
  return [f'优先第{i+1}张 {label(n,k)}',text,'同花优先低点，便于继续抽牌' if route=='同花' else note]
 if match(g[165:209,188:252],'toA')>.86 and route in ('同花','多抽','未定'):
  _,n,k=max(known,key=lambda item:rules.face(item[1]))
  if rules.face(n)>=6:return [label(n,k)+' 改为A',text,'保留原花色，A可降至1点']
 if main and route=='同花' and match(g[236:278,71:150],'heart')>.80:
  other=[c for c in known if planner.SUITS[rules.SUIT.index(c[2])]!=main]
  if other:
   _,n,k=max(other,key=lambda item:rules.face(item[1]))
   return [label(n,k)+' 改成'+main,text,'仅改花色，点数不变 · 核对主花色']
 return ['先核对左侧可选效果',text,note]

def refresh(cash,fee,critical,own,missing,slots):
 if missing:return '先核对未识别商品，暂不刷新'
 if fee=='0':return '跳过本排，免费刷新'
 if cash is None or not fee.isdigit():return '先核对余额和刷新费'
 reserve=2 if slots=='4' and own&FAMILY else 3
 if cash-int(fee)>=reserve and (int(fee)<=1 or critical):
  return f'刷一次 {fee}金，留{cash-int(fee)}金买牌'
 if '孤注一掷' in own:return '保留现有金币，结束购买'
 return '攒钱，结束购买'

def threat(seat,n,extra,tags,deck,desc):
 if '7的解放' in tags and n==21:return f'{seat} 21翻倍，结算至少{42+extra}分'
 if '7的解放' in tags:return seat+' 有7的解放，留意21翻倍'
 if '三位魔王' in tags:return seat+' 有三位魔王，防JQK结算66'
 if '集群' in tags:return seat+' 同花结算可能再加6分'
 if '快照超限' in desc:return seat+desc+'，仅供参考'
 if '歌利亚' in tags:return seat+' 数字牌额外+10，可能快速追分'
 if '忌惮' in tags:return seat+' 每抽一次，全桌上限+2'
 if tags&rules.PROTECT:return seat+' 有爆牌保护，确认是否用过'
 if deck:
  small=sum(n in ('A','2','3') for i,n,t,h in deck)
  if small*2>=len(deck):return seat+' 小牌过半，可能连续追分'
  return seat+f' 牌库快照{len(deck)}张，未确认当前手牌'
 if '分支' in tags:return seat+f' 同花成长，已有加分计入{n+extra}分'
 if '兵源完备' in tags:return seat+' 牌库扩张提高上限，可能继续追分'
 if tags:return seat+f' 可见{n+extra}分，已读{len(tags)}项祝福'
 return seat+f' 可见{n+extra}分，未计隐藏效果'

# Four visible places are a guide to the build, not a claim that effects triggered.
CORES={
 '同花':['汇聚','分支','壮大','集群'],
 '纯7':['7的解放','7的执着','7的引力','7的挽歌'],
 '肖像':['列王','联姻','传承','三位魔王'],
 '快速冲分':['歌利亚','虚张声势','夺城','容器扩张'],
 '多抽':['双生子','簇拥','众魂','换血'],
 '扩军':['兵源完备','扩军','消耗战','精英化']
}
def conflict(n,own,deck,choice):
 if '孤注一掷' in own and n in {'金块增殖','永续支票','不义之财'}:
  return 2,'孤注一掷已断收入'
 if n=='虚张声势' and own&{'双生子','众魂','簇拥','末位之金','一即为三'}:
  return 1,'每抽上限减5，不利多抽'
 if n=='裁军' and own&{'簇拥','末位之金','众魂'}:
  return 1,'会移除早期手牌'
 if n=='肖像牌牌包' and '歌利亚' in own:
  return 1,'肖像不享受数字加成'
 if n=='大牌牌包' and build(own,deck,choice)[0]=='多抽':
  return 1,'大点会挤占连抽空间'
 if own&FAMILY and n.endswith('牌包') and n[:2] in planner.SUITS:
  main=suit(own,deck,choice)
  if main and not n.startswith(main):
   if '同化' in own and deck and all(t=='多彩' or planner.SUITS[i]==main for i,r,t,h in deck):
    return 1,'混入异色可能失去同化'
   return 1,('目标' if choice else '推测')+main+'，可能混入杂色'
 return 0,''

def overview(s,own,deck,choice,critical,selected):
 route,_=build(own,deck,choice)
 if route=='未定' and any(rules.RULES.get(n,[''])[0]=='扩军' for n in own):route='扩军'
 core=CORES.get(route,[])
 taken=sorted(own-rules.EXTRA,key=lambda n:(core.index(n) if n in core else 9,n))
 used=max(len(taken),int(s['slots']) if s['slots'].isdigit() else 4)
 valid=lambda n:n not in own and (used<4 or n in rules.EXTRA) and not conflict(n,own,deck,choice)[0]
 def score(n):
  if used==3 and rules.RULES[n][0]=='经济' and n not in rules.EXTRA:return 0
  return planner.rank(n,own,deck,choice,critical)[0]
 targets=sorted([n for n in core if valid(n) and score(n)>0],key=score,reverse=True)
 visible=(taken+targets[:max(0,4-used)])[:4]
 pool=[n for n,(group,*_) in rules.RULES.items() if group==route or n in {'复生','容器扩张','数值膨胀','命结','消费主义'}]
 if used<2:pool.append('金块增殖')
 other=sorted([n for n in pool if n not in visible and valid(n) and score(n)>0],key=score,reverse=True)
 alerts=[]
 for i,n,p,_ in s['items']:
  if n in own or i==selected or (used>=4 and n in rules.RULES and n not in rules.EXTRA):continue
  level,reason=conflict(n,own,deck,choice)
  if level:alerts.append((level,i,n.replace('牌牌包','牌包'),reason))
 alerts.sort(key=lambda a:-a[0])
 warning=''
 if alerts:
  level,i,n,reason=alerts[0]
  warning=('避开' if level==2 else '慎选')+f' {i}号{n} · {reason}'
 return [route,' '.join(visible),' '.join((sorted(own&rules.EXTRA)+other)[:4]),warning]
