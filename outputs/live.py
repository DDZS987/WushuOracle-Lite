import cv2 as cv,numpy as np
def split(im,k):
 x,y,w,h=[(620,424,56,25),(674,464,34,23),(625,235,47,23),(503,335,52,24),(741,335,52,24)][k]
 a=im[y:y+h,x:x+w]
 mask=(a.min(2)>(115 if k==1 else 165)).astype('uint8')
 parts=[]
 for u,v,w,h,n in sorted(cv.connectedComponentsWithStats(mask)[2][1:].tolist()):
  if h>=(11 if k==1 else 15) and w>=5:
   parts.append(cv.resize(mask[v:v+h,u:u+w].astype('float32'),(16,20),interpolation=cv.INTER_AREA))
 return parts
import sys,re
from recognition import scan,base,back,score
cv.setNumThreads(2)
bank=dict(np.load(base/'turns.npz'))
digits={}
for cap in (False,True):
 pairs=[(k[2],v) for k,v in bank.items() if k.startswith('d') and (k[1]=='1')==cap]
 digits[cap]=np.array([n for n,_ in pairs]),np.stack([z for _,z in pairs])
def number(im,k):
 labels,arr=digits[k==1]
 a=split(im,k)
 if not 1<=len(a)<=2:return None
 if k==0 and len(a)==1:
  # A lone digit is centered. Reject a partial pair during dimming.
  xs=np.where(im[424:449,620:675].min(2)>165)[1]
  if len(xs) and abs((int(xs.min())+int(xs.max()))/2-27)>8:return None
 s=''
 for z in a:
  err=np.mean(abs(arr-z),axis=(1,2))
  i=err.argmin()
  if err[i]>.17 or err[labels!=labels[i]].min()-err[i]<.035:return None
  s+=labels[i]
 return int(s) if len(s)==1 or s[0]!='0' else None
def percent_parts(a):
 m=(a<98).astype('uint8')
 pieces=[]
 for x,y,w,h,n in sorted(cv.connectedComponentsWithStats(m)[2][1:].tolist()):
  if 9<=x<=30 and 5<=w<=13 and 12<=h<=18:
   pieces.append(cv.resize(m[y:y+h,x:x+w].astype('float32'),(16,20),interpolation=cv.INTER_AREA))
 return pieces
library=[]
for key,a in bank.items():
 if key.startswith('risk') and len(key)==6:
  parts=percent_parts(a)
  if len(parts)==2:library.extend(zip(key[4:],parts))
def risk(g):
 area=g[596:672,1050:1110]
 def locate(k):
  _,v,_,(x,y)=cv.minMaxLoc(cv.matchTemplate(area,bank[k],5))
  return v,k,x,y
 v,color,x,y=max(map(locate,['hint','red']))
 if v<.76 or abs(x-4)>3:return None
 patch=g[596+y:625+y,1139:1200]
 (a,k),(b,_)=sorted([(cv.minMaxLoc(cv.matchTemplate(patch,bank[k],5))[1],k) for k in bank if k.startswith('risk')],reverse=True)[:2]
 if a>.91 and a-b>.045:return int(k[4:])
 if color=='red':return -1
 parts=percent_parts(patch[:,2:-2])
 if len(parts)!=2:return -1
 result=''
 for z in parts:
  errs=sorted((np.abs(z-t).mean(),n) for n,t in library)
  loss,n=errs[0]
  if loss>.135 or min(d for d,j in errs if j!=n)-loss<.04:return -1
  result+=n
 return int(result)
table=dict(np.load(base/'table.npz'))
from reminder import Reminder
import rules
from session15 import Session
session=Session(sys.argv)
reminder=Reminder()
panel=[]
from strategy import Strategy
strategist=Strategy()
def display(im):
 panel.clear()
 context.insights=None
 context.market=None
 context.focus=None
 context.detail=""
 session.sync(context)
 lines=advise(im)
 if '--panel' not in sys.argv:return lines
 session.publish(context,reminder)
 names=sorted(context.effective())
 extra=panel or ['实时建议','','','','']
 shop_open=panel and panel[0]=='商店'
 footer=context.shopinfo if shop_open else reminder.lines()
 if '--coach' in sys.argv and not shop_open:
  footer=getattr(context,'insights',None) or ['选看对手资料','先看自己的牌库，更新抽牌概率','有威胁时再查看领先者的祝福','无需每轮打开六页']
 result=lines+extra+['  '.join(names[:4]),'  '.join(names[4:])]+footer+[context.detail]
 if '--strategy' in sys.argv:
  battle_open=bool(panel and panel[0].startswith(('发牌预判','对战')))
  try:result+=strategist.observe(context,reminder,advisor,context.market,battle_open,context.focus)
  except Exception:result+=['整局方向暂不可用','即时建议仍可用','','','','','']
 if shop_open and '--strategy' in sys.argv and '--build-ui' in sys.argv:
  result+=context.build_ui
 return result
status_images=dict(np.load(base/'status15.npz'))
def life(im):
 g=im[:,:,1]
 def corr(area,k):return cv.minMaxLoc(cv.matchTemplate(area,status_images[k],5))[1]
 (a,penalty),(b,_),_=sorted([(corr(g[19:54,375:455],'loss'+str(i)),i) for i in (1,2,3)],reverse=True)
 if a<.79 or a-b<.045:return None
 flags=[]
 for i in range(10):
  x=578+i*22; area=g[645:683,x-15:x+16]
  full=corr(area,'life1');empty=corr(area,'life0')
  if max(full,empty)<.60 or abs(full-empty)<.065:return None
  flags.append(full>empty)
 if not flags[0] or flags!=sorted(flags,reverse=True):return None
 return sum(flags),penalty
def opponent_limit(im,i):
 x,y=[(670,266),(550,372),(792,372)][i]
 mask=(im[y:y+20,x:x+32].min(2)>109).astype('uint8')
 labs,arr=digits[True]
 text=''
 for u,v,w,h,n in sorted(cv.connectedComponentsWithStats(mask)[2][1:].tolist()):
  if h<10 or w<4:continue
  z=cv.resize(mask[v:v+h,u:u+w].astype('float32'),(16,20),interpolation=cv.INTER_AREA)
  err=np.mean(abs(arr-z),axis=(1,2));j=err.argmin()
  if err[j]>.21 or err[labs!=labs[j]].min()-err[j]<.035:return None
  text+=labs[j]
 return int(text) if len(text)==2 and int(text)>=10 else None

def battle(im,r,preview=False):
 # A confirmed return to round one invalidates the previous match.
 first=cv.minMaxLoc(cv.matchTemplate(im[19:55,141:189,1],bank['round1'],5))[1]
 if first>.9 and getattr(context,'past_first',False):
  epoch=context.epoch+1
  context.__init__()
  context.epoch=epoch
  reminder.__init__()
 elif .38<first<.8:
  context.past_first=True
 reminder.table(im)
 me,cap,*opp=[number(im,i) for i in range(5)]
 hp=life(im)
 context.known_life=hp is not None
 context.critical=bool(hp and hp[0]<=hp[1])
 context.rival_caps=[opponent_limit(im,i) for i in range(3)]
 bust=[]
 for x,y in [(629,230),(507,328),(746,328)]:
  a=im[y:y+34,x:x+39].astype('int16')
  bust.append(reminder.eliminated[len(bust)]>=2 or ((a[:,:,2]-a[:,:,1])>70).mean()>.15)
 from handrules import badges
 bonus_data=badges(im)
 tag=back(im)
 if '--panel' in sys.argv:
  mods=bonus_data[1:]
  phase='发牌预判' if preview else '对战'
  if hp:phase+=f'  ·  {hp[0]}血  败扣{hp[1]}'+('  ·  必须争第一' if context.critical else '')
  panel.extend([phase,'对手可见点数    ·    我的牌背 '+(tag or '未知')])
  threats=[]
  for seat,n,lost,add in zip(['上家','左家','右家'],opp,bust,mods):
   detail='未读到点数' if n is None else '已爆牌' if lost else f'{n} + {add} = {n+add}' if add else str(n)
   i=len(panel)-2
   record=reminder.archive[i]
   tags=record['owned']
   if reminder.eliminated[i]>=2:detail='已淘汰'
   elif n is not None and not lost:
    guarantee=max(add, rules.earned(tags,[]))
    if guarantee>add:detail=f'{n} + {guarantee} = {n+guarantee}'
   deck=record['deck'] or []
   cap_i=context.rival_caps[i]
   if cap_i and n is not None and not lost and reminder.eliminated[i]<2:
    detail=f'{n}/{cap_i}'+(f' +{guarantee}' if guarantee else '')
   desc='    '+str(sum(n!='?' for _,n,_,_ in deck))+'张' if deck else ''
   desc+='  '+' '.join(sorted(tags)[:2])
   if deck and cap_i and n and n<=cap_i and not lost and reminder.eliminated[i]<2 and all(d[1]!='?' for d in deck):
    from handrules import soft_count,simulate
    visible=[(rank,rules.SUIT[suit]) for suit,rank,tag,h in deck if h]
    if soft_count(visible,n,cap_i,tags) is not None and visible:
     draws,p,_,_=simulate(n,cap_i,visible,tags,deck,'',-1,{},set())
     if draws:desc=f'  快照超限约{p}%'
   if not lost and n is not None:
    threat_score=n+guarantee
    msg=shopguide.threat(seat,n,guarantee,tags,deck,desc)
    if '7的解放' in tags and n==21:threat_score+=21
    if '快照超限' in desc:
     settled=rules.settle(tags,n,visible,guarantee,len(deck)-len(visible))[0]
     if settled>threat_score:
      threat_score=settled
      msg=f'{seat} 按已读手牌，停牌估分{settled}'
    bonus_data[i+1]=threat_score-n
    threats.append((threat_score,msg))
   if reminder.eliminated[i]>=2:desc=''
   panel.append(seat+'   '+detail+desc)
  notes=[m for _,m in sorted(threats,reverse=True)]
  context.insights=['当前威胁 · 按可见分排序']+(notes+['']*3)[:3]
 if me is not None and cap is not None and cap>=15:
  context.rivals=[a['owned'] for a in reminder.archive]
  result=context.evaluate(im,me,cap,opp,bust,r,preview,tag,bonus_data)
  contenders=[(v+bonus_data[i+1],i) for i,v in enumerate(opp) if v is not None and not bust[i]]
  if contenders:
   points,i=max(contenders)
   if abs(points-getattr(context,'score_now',me))<=6:context.focus=i
  return result
 return ['点数未读全，暂缓判断','请保持点数和上限可见','基础爆牌 '+('未知' if r<0 else str(r)+'%')]
from handrules import Context
context=Context()
import planner,shopguide
advisor=planner.Advisor("--qwen" in sys.argv and __name__=="__main__")
family={n:v[0] for n,v in rules.RULES.items()}
def shop(s):
 context.market=s
 if not context.in_shop:
  context.last_rivals=[sorted(a['owned']) for a in reminder.archive]
  context.last_critical=context.critical
 reminder.shop()
 epoch=context.epoch
 context.visit(s)
 if context.epoch!=epoch:
  context.last_rivals=[];context.last_critical=False
 owned=context.effective();gold=s['gold'];fee=s['fee'];slots=s['slots']
 critical=getattr(context,'last_critical',False)
 deck=context.shopdeck
 choice={k:v for k,v in context.choice.items() if k in owned}
 route,suit=planner.plan(owned,deck,choice,critical)
 head=f'商店  {gold} 金   刷新 {fee}   槽 {slots}/4'
 options=[]
 for i,n,p,locked in s['items']:
  if not p.isdigit() or n in owned or n=='?':continue
  if n not in family:
   value,why=shopguide.offer(n,owned,deck,choice)
   if '孤注一掷' not in owned or not gold.isdigit() or int(p)<=int(gold):
    options.append((value-int(p),i,n,int(p),locked,why))
   continue
  if n not in rules.EXTRA and (not slots.isdigit() or int(slots)>=4 or len(owned-rules.EXTRA)>=4):continue
  net,why=planner.shelf_rank(n,owned,deck,choice,critical,slots,fee,int(p),getattr(context,'last_rivals',[]))
  if '孤注一掷' in owned and gold.isdigit() and int(p)>int(gold):continue
  options.append((net,i,n,int(p),locked,why))
 options=planner.pair_bonus(options,owned,gold,slots)
 options.sort(key=lambda a:(-a[0],a[3],a[1]))
 affordable=[a for a in options if gold.isdigit() and a[3]<=int(gold) and a[0]>0]
 close=[a for a in affordable if a[2] in family and affordable[0][0]-a[0]<=1] if affordable and affordable[0][2] in family else []
 close=[a for a in close if not any(b[2]==a[2] and b[3]<a[3] for b in close)]
 pick,status=advisor.choose(close,owned,deck,choice,s,critical,getattr(context,'last_rivals',[]))
 best=next((a for a in close if a[1]==pick),None) or (affordable or options or [None])[0]
 missing=[str(i) for i,n,p,_ in s['items'] if n=='?' or not p.isdigit()]
 cash=int(gold) if gold.isdigit() else None
 if not affordable:
  best=next((a for a in options if planner.lockable(a,cash,critical,owned)),best)
 refresh=shopguide.refresh(cash,fee,critical,owned,missing,slots)
 if not slots.isdigit() and any(n in family and n not in rules.EXTRA for _,n,_,_ in s['items']):
  refresh='先核对祝福槽，暂不刷新'
 if '--panel' in sys.argv:
  panel.extend(['商店','优先级  ·  按当前余额和构筑'])
  ordered=([best] if best else [])+[a for a in options if a!=best]
  rows=[];skip=[]
  for net,i,n,p,lock,reason in ordered:
   if net<=0:
    skip.append(f'{i}号{n}')
    continue
   action='选'
   if cash is not None and p>cash:
    action='已锁' if lock else '可锁' if planner.lockable((net,i,n,p,lock,reason),cash,critical,owned) else '余额不足'
   rows.append(f'{len(rows)+1}. {i}号 {n} {p}金  '+(action if action!='选' else reason))
  listed={a[1] for a in options}
  skip.extend(f'{i}号{n}' for i,n,p,l in s['items'] if i not in listed and n!='?' and p.isdigit())
  panel.extend((rows+['']*3)[:3])
  flow,note=shopguide.build(owned,deck,choice)
  if flow!='未定' and (not route.startswith(flow) or critical):route=flow+' · '+('先保命' if critical else '按当前组合补强')
  follow=refresh
  if affordable:
   remain=cash-best[3]
   filled=max(int(slots) if slots.isdigit() else 4,len(owned-rules.EXTRA))+int(best[2] in family and best[2] not in rules.EXTRA)
   second=next((a for a in affordable if a!=best and a[3]<=remain and
                (a[2] not in family or a[2] in rules.EXTRA or filled<4)),None)
   if missing:follow='先核对剩余商品，暂不刷新'
   elif second and second[2] in family:follow=f'买后余{remain}金 · 核对{second[1]}号新价'
   elif second:follow=f'买后余{remain}金 · 再看{second[1]}号{second[2]}'
   elif best[2] in family and any(a!=best and a[0]>0 and a[2] in family and
        (a[2] in rules.EXTRA or filled<4) for a in options):
    follow=f'买后余{remain}金 · 先核价再决定刷新'
   elif fee=='0':follow=f'买后余{remain}金 · 无其他目标再免费刷'
   else:follow=f'买后余{remain}金 · '+shopguide.refresh(remain,fee,critical,owned,missing,slots)
  if flow=='同花' and slots=='4':route='同花 · 补同色，减少杂色'
  if missing and not affordable:follow='先核对商品，暂不刷新'
  if not s['items']:follow='等商品加载，暂不刷新'
  if cash==None:follow='先核对余额'
  if '--build-ui' in sys.argv:
   context.build_ui=shopguide.overview(s,owned,deck,choice,critical,best[1] if affordable else None)
  context.shopinfo=[route,note,follow,status]
  context.detail=('跳过 '+'、'.join(skip[:3]) if skip else '暂未发现明显冲突')
  if missing:context.detail='待核对 '+'、'.join(missing)+'号，先别刷新'
 if not best or best[0]<=0:
  if missing:return [head,'先核对 '+ '、'.join(missing)+'号商品','名称或价格未读全，暂缓刷新']
  if not s['items']:return [head,'等商品加载，暂不刷新','已识别 '+(' '.join(sorted(owned)[:3]) or '暂无')]
  if not best:return [head,refresh,'没有适合当前槽位的商品']
  why=best[5]
  if best[2] in family and best[3]>=5 and best[0]<=0:why=f'{best[3]}金偏贵，等折扣或更合适的牌'
  return [head,refresh,'跳过 '+best[2]+' · '+why]
 net,i,n,p,locked,why=best
 if not gold.isdigit():return [head,f'优先看 {i}号 {n} {p}金','先核对余额']
 if not affordable:
  if not planner.lockable(best,cash,critical,owned):return [head,refresh,'余额不足，先不锁牌']
  if '--panel' in sys.argv:context.shopinfo[2]='确认锁定后再免费刷' if fee=='0' and not missing else '锁住后攒钱，结束购买'
  return [head,('已锁' if locked else '考虑锁')+f' {i}号 {n} {p}金',f'差{p-int(gold)}金，下轮核对价格']
 action='AI建议买' if pick is not None else '考虑买'
 return [head,f'{action} {i}号 {n} {p}金',why]
def advise(im):
 if im.shape[:2]!=(720,1280):im=cv.resize(im,(1280,720),interpolation=cv.INTER_AREA)
 g=cv.cvtColor(im,6)
 def shift():
  return cv.copyMakeBorder(im[:-8,:-8],8,0,8,0,cv.BORDER_CONSTANT)
 if score(g[86:121,203:398],'shop')>.85:return shop(scan(shift(),0))
 if score(g[94:129,211:406],'shop')>.85:return shop(scan(im,0,g))
 for aligned in (im,None):
  pick=shopguide.selection(shift() if aligned is None else aligned,context)
  if pick:
   context.insights=['选择提示','以当前实际候选和已选花色为准','问号表示该张未看清','买牌后重新打开自己的牌库']
   return pick
 # Locate the score panel independently of the animated risk badge.
 _,conf,_,(x,y)=cv.minMaxLoc(cv.matchTemplate(g[450:496,580:690],table['limit'],5))
 if conf>.81 and min(abs(y-8),abs(y-16))<=3:
  aligned,gray=(shift(),cv.copyMakeBorder(g[:-8,:-8],8,0,8,0,cv.BORDER_CONSTANT)) if y<12 else (im,g)
  r=risk(gray)
  button=cv.minMaxLoc(cv.matchTemplate(gray[655:720,1080:1205],table['draw'],5))[1]>.83
  return battle(aligned,-1 if r is None else r,not button and r is None)
 sg=cv.copyMakeBorder(g[:-8,:-8],8,0,8,0,cv.BORDER_CONSTANT)
 for gray in (sg,g):
  r=risk(gray)
  if r is not None:return battle(shift() if gray is sg else im,r)
 profile=reminder.profile(im)
 if profile=='self':
  view=context.view(reminder.aligned)
  if view:return view
  return ['我的资料','切到牌库可更新剩余牌','查看自己的资料不会勾选对手']
 if profile:return profile
 return ['未识别到牌桌或商店','请回到牌桌，保持点数区可见','Ctrl + Alt + F10  停止建议']
def read_frames(pipe):
 buf=bytearray(1280*720*3)
 view=memoryview(buf)
 while True:
  offset=0
  while offset<len(buf):
   n=pipe.readinto(view[offset:])
   if not n:return
   offset+=n
  yield np.frombuffer(buf,np.uint8).reshape(720,1280,3)

if __name__=='__main__':
 for im in read_frames(sys.stdin.buffer):
  try:
   print('|'.join(display(im)),flush=True)
  except Exception as e:print('识别异常|'+type(e).__name__,flush=True)
