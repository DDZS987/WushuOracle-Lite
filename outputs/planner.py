"""Local shop planning. Only comparable, legal purchases reach the optional model."""
from collections import Counter
import json,threading,time,urllib.request
import rules

FLOW={'分支','汇聚','壮大','变形'}
BURST={'歌利亚','虚张声势','夺城'}
SUITS='黑桃 方片 梅花 红桃'.split()
def target(deck,choice):
 counts=Counter(i for i,n,t,h in deck or [] if n!='?' and t!='多彩')
 chosen=set(choice.values())&set(rules.SUIT)
 if len(chosen)>1:return None,0,'已选花色不一致'
 if chosen:i=rules.SUIT.index(next(iter(chosen)))
 elif counts:
  small=Counter(i for i,n,t,h in deck if n in ('A','2','3'))
  i=max(counts,key=lambda j:(counts[j],small[j]))
 else:return None,0,'未读牌库'
 return i,counts[i],SUITS[i]+str(counts[i])+'张' if counts else '已选'+SUITS[i]

def rank(name,own,deck,choice,critical):
 v,why=rules.shop_rank(name,own,deck,choice)
 f=rules.RULES[name][0]
 fam=Counter(rules.RULES[n][0] for n in own if n in rules.RULES)
 used=len(own-rules.EXTRA)
 ranks=[n for i,n,t,h in deck or [] if n!='?']
 _,count,label=target(deck,choice)
 if name in FLOW:
  if name=='分支':
   v+=2 if count>=4 or not ranks else 0
   if count:why=f'{label}，上限和额外分各+{count//2}'
  if name=='壮大' and count>=4:v+=2;why=label+'，抽同花赚金加上限'
  if name=='汇聚' and used<2 and not critical:v+=2;why='早拿，补同花赚金加上限'
  if own&FLOW:v+=2
  if name=='变形' and not critical:v+=1
 if name=='同化' and deck and count<sum(t!='多彩' for i,n,t,h in deck):
  v=0;why='整副同花后才加分'
 if name=='忌惮':
  if ranks and sum(n in ('A','2','3') for n in ranks)*2>=len(ranks):v+=3;why='小牌多，可多抽，但也帮对手'
  elif not fam['多抽']:v-=3;why='全桌加上限，缺小牌支撑'
 if name=='歌利亚' and ranks and sum(n.isdigit() for n in ranks)*2<len(ranks):
  v-=4;why='数字牌偏少，A和肖像不加'
 if (name in BURST and fam['多抽']>=2) or (f=='多抽' and '虚张声势' in own):
  v-=4;why='多抽与快速冲分冲突'
 if f=='纯7' and name not in {'7的解放','7的执着','7的引力'} and ranks and '7' not in ranks and not fam[f]:
  v-=3;why='牌库还没有7'
 if name=='列王' and ranks and not rules.FACES.intersection(ranks):
  v-=5;why='牌库没有肖像牌'
 if name in {'集群','积累'} and own&FLOW:v+=1
 if used>=3 and name not in rules.EXTRA and f not in ('经济','通用','上限') and not fam[f]:
  v-=3;why='只剩一槽，转型成本高'
 if critical:
  if name in ('金块增殖','永续支票','汇聚','食腐者','7的引力'):v-=5;why='残血先保本轮'
  if name in ('数值膨胀','容器扩张','复生','命结','虚张声势'):v+=3
  if name=='孤注一掷':v=12;why='残血冲分，之后无收入'
 return v,why

def shelf_rank(name,own,deck,choice,critical,slots,fee,price,rivals):
 # Scores compare choices on this shelf. Unknown future rolls have no assumed odds.
 value,why=rank(name,own,deck,choice,critical)
 net=value-price
 used=max(len(own-rules.EXTRA),int(slots) if slots.isdigit() else 0)
 if name=='忌惮' and any({'双生子','簇拥','众魂'} & set(tags) for tags in rivals):
  net-=2;why='对手走多抽，全桌加上限也帮他'
 if not critical and name=='金块增殖' and used>=2 and '孤注一掷' not in own:
  net=min(net,4-price)
 if critical or name in rules.EXTRA:return net,why
 if used==3 and rules.RULES[name][0]=='经济':
  return min(net,0),'最后一槽优先补战力'
 if used==3 and net==1:
  return 0,'最后一槽留给更强的搭配'
 if used==0 and fee=='0':
  if name=='列王' and not deck and price>=3:
   return 0,'尚未确认肖像数量，先留槽'
  if net==1:return 0,'收益偏低，先留首个槽位'
 return net,why

def lockable(a,cash,critical,own):
 net,_,name,price,_,_=a
 return (cash is not None and not critical and '孤注一掷' not in own
         and name in rules.RULES and net>=2 and 0<price-cash<=2)

def pair_bonus(options,own,gold,slots):
 # Only suggest a pair when both can be bought on this shelf.
 if not gold.isdigit() or not slots.isdigit() or max(int(slots),len(own-rules.EXTRA))>2:
  return options
 result=[]
 for a in options:
  v,i,n,p,locked,why=a
  for w,j,m,q,_,_ in sorted(options,key=lambda b:(-b[0],b[3],b[1])):
   if n==m or min(v,w)<=0 or p+q>int(gold):continue
   pair={n,m}
   if pair<=FLOW or pair=={'歌利亚','虚张声势'}:
    result.append((v+2,i,n,p,locked,f'搭{m}现价合计{p+q}金，买后核价'))
    break
  else:result.append(a)
 return result

def plan(own,deck,choice,critical):
 fam=Counter(rules.RULES[n][0] for n in sorted(own) if n in rules.RULES and rules.RULES[n][0] not in ('通用','经济'))
 route=fam.most_common(1)[0][0] if fam else '未定'
 if own&BURST and route=='上限':route='快速冲分'
 missing={'同花':['分支','壮大','汇聚','变形'],'多抽':['双生子','簇拥','忌惮'],'纯7':['7的解放','7的执着'],'肖像':['列王','联姻'],'快速冲分':['虚张声势','夺城'],'扩军':['兵源完备','消耗战']}.get(route,[])
 goal='、'.join([n for n in missing if n not in own][:2])
 note='优先本轮生存' if critical else '常规槽满，找附加祝福' if len(own-rules.EXTRA)>=4 else '留意 '+goal if goal else '按牌库和折扣选购'
 return route+'  ·  '+note,target(deck,choice)[2] if deck else '还没有可用牌库快照'

import os,urllib.parse
PROVIDER=os.environ.get('ORACLE_MODE','local')
AI_NAME='API' if PROVIDER=='api' else '本地AI'
class DirectOnly(urllib.request.HTTPRedirectHandler):
 def redirect_request(self,*args,**kwargs):return None

def request(prompt,allowed,timeout):
 remote=PROVIDER=='api'
 url=os.environ.get('ORACLE_URL','' if remote else 'http://127.0.0.1:11435').strip().rstrip('/')
 model=os.environ.get('ORACLE_MODEL','' if remote else 'qwen3.5:9b-q4_K_M')
 loc=urllib.parse.urlsplit(url)
 if not model or not loc.hostname or loc.username or loc.password or loc.query or loc.fragment:raise ValueError('endpoint')
 loopback=loc.hostname in ('localhost','127.0.0.1','::1')
 if loc.scheme!='https' and not (loopback and loc.scheme=='http'):raise ValueError('scheme')
 headers={'Content-Type':'application/json'}
 if remote:
  key=os.environ.get('ORACLE_TOKEN','').strip()
  if key:headers['Authorization']='Bearer '+key
  if not url.endswith('/chat/completions'):url+='/chat/completions'
  data=dict(model=model,stream=False,messages=[dict(role='system',content='只输出一个JSON对象，格式为{"pick":1}。pick必须是候选编号之一。'),dict(role='user',content=prompt+' 可选编号'+str(allowed))])
 else:
  if not loopback:raise ValueError('local only')
  schema={'type':'object','properties':{'pick':{'type':'integer','enum':allowed}},'required':['pick'],'additionalProperties':False}
  data=dict(model=model,think=False,stream=False,keep_alive='3m',format=schema,
            options=dict(num_ctx=2048,num_thread=4,num_predict=20,temperature=0),messages=[dict(role='user',content=prompt)])
  url+='/api/chat'
 req=urllib.request.Request(url,json.dumps(data,ensure_ascii=False).encode(),headers)
 with urllib.request.build_opener(urllib.request.ProxyHandler({}),DirectOnly()).open(req,timeout=timeout) as response:
  body=json.loads(response.read(65536))
  content=(body['choices'][0] if remote else body)['message']['content'].strip()
  if content.startswith('`' * 3):content=content.strip('`').removeprefix('json').strip()
  pick=json.loads(content)['pick']
 if type(pick)!=int or pick not in allowed:raise ValueError('candidate')
 return pick

class Advisor:
 def __init__(self,enabled):
  self.enabled=enabled
  self.busy=False
  self.cached={}
  self.last=None
  self.retry=0
  if enabled and PROVIDER!='api':self.start('',[1])
 def start(self,key,ids):
  self.busy=True
  def worker():
   try:
    result=request(key or '预热，选1',[*ids],6 if key else 45)
    if key:
     if len(self.cached)>=32:self.cached.pop(next(iter(self.cached)))
     self.cached[key]=result
   except Exception:
    self.retry=time.monotonic()+15
   finally:self.busy=False
  threading.Thread(target=worker,daemon=True).start()
 def choose(self,options,own,deck,choice,s,critical,rivals):
  if not self.enabled:return None,'本地规则'
  if time.monotonic()<self.retry:return None,'AI暂不可用，按规则'
  if len(options)<2:return None,'无需复核'
  ranks=Counter(n for i,n,t,h in deck or [])
  prompt=('四人21点，只有第一不扣血。只选一个最值得买的编号pick。优先现有组合和即时收益，前期可投资，残血保命。'
   +f"余额{s['gold']}，刷新{s['fee']}，常规槽{s['slots']}/4，淘汰风险{critical}。"
   +'已有'+str(sorted(own))+'，牌库快照'+str(dict(ranks))+str(Counter(SUITS[i] for i,n,t,h in deck or []))
   +'，选色'+str(choice)+'，上轮对手祝福'+str(rivals)
   +'，候选'+str([(i,n,p,rules.RULES[n][3],why) for v,i,n,p,l,why in options]))
  if prompt in self.cached:return self.cached[prompt],AI_NAME+'复核'
  stable=self.last==prompt
  self.last=prompt
  if stable and not self.busy:self.start(prompt,[a[1] for a in options])
  return None,'AI分析中，先按规则'
