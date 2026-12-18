from deckreader import readdeck
import cv2 as cv,numpy as np
from pathlib import Path
from functools import lru_cache
base=Path(__file__).resolve().parent
ref=dict(np.load(base/'features.npz'))
def score(area,key):
 return cv.minMaxLoc(cv.matchTemplate(area,ref[key],cv.TM_CCOEFF_NORMED))[1]
def identify(area,prefix,threshold=.78):
 return cached_identify(area.tobytes(),area.shape,prefix,threshold)
@lru_cache(maxsize=96)
def cached_identify(raw,size,prefix,threshold):
 area=np.frombuffer(raw,np.uint8).reshape(size)
 scores=sorted(((score(area,k),k[len(prefix):].split('_')[0]) for k in ref if k.startswith(prefix)),reverse=True)
 return scores[0][1] if scores[0][0]>=threshold else '?'
def extra_count(area):
 a,b=score(area,'extra'),score(area,'extra2')
 return (2 if b>a else 1) if max(a,b)>.82 else 0
backs=dict(np.load(base/'backs.npz'))
def back(im):
 c=cv.resize(im[558:671,899:990],(23,28),interpolation=cv.INTER_AREA)
 def delta(x):
  m=cv.absdiff(c,x).mean(2)
  return np.minimum(np.vstack((m[:7],m[16:])),65).mean()
 scores=sorted((min(delta(x) for k,x in backs.items() if k.startswith(n)),n) for n in ("普通","多彩","黄金","王国","回溯"))
 return scores[0][1] if scores[0][0]<18 and scores[1][0]-scores[0][0]>4 else ''
icons=dict(np.load(base/'blessings.npz'))

with np.load(base/'shop19.npz') as new:
 ref.update({k:new[k] for k in new if k.startswith('gold')})
 icons['集群']=new['cluster']

def shape(a,thr):
 m=(a>thr).astype('uint8')
 x,y,w,h=cv.boundingRect(m)
 if min(w,h)<8:return np.zeros(576)
 z=cv.resize(m[y:y+h,x:x+w].astype('float32'),(24,24),interpolation=cv.INTER_AREA).flatten()
 z-=z.mean()
 return z/(np.linalg.norm(z)+1e-6)

wiki=dict(np.load(base/'wiki_shapes.npz'))
vectors=np.stack(list(wiki.values()))
labels=list(wiki)
def glyph(a):
 vals=vectors@shape(a,170)
 i,j=vals.argsort()[-2:]
 return labels[j] if vals[j]>.70 and vals[j]-vals[i]>.12 else '?'
def shop_icon(im,x):
 a=im[239:327,x+54:x+142,1].copy()
 a[:9,:10]=0
 a[:9,-10:]=0
 return glyph(a)
def owned(im):
 panel=im[634:685,247:583,1]
 result=[]
 for i in range(6):
  crop=panel[:,48*i:48*i+48]
  (a,name),(b,_)=sorted(((cv.minMaxLoc(cv.matchTemplate(crop,t,cv.TM_CCOEFF_NORMED))[1],n) for n,t in icons.items()),reverse=True)[:2]
  if a<=.78 or a-b<=.09:name=glyph(crop[7:43,7:43])
  if name!='?' and name not in result:result.append(name)
 return result

def scan(frame,t,g=None):
 im=frame if frame.shape[:2]==(720,1280) else cv.resize(frame,(1280,720))
 if g is None:g=cv.cvtColor(im,cv.COLOR_BGR2GRAY)
 if score(g[94:129,211:406],'shop')<.85:
  deck=readdeck(im)
  if deck and sum(x[1]=="?" for x in deck)<=1 and sum(x[3] for x in deck)<=15:return dict(t=t,mode='牌库',cards=deck)
  tag=back(im)
  return dict(t=t,mode='对战' if tag or score(g[24:86,275:434],'battle')>.67 else '其他',back=tag)
 items=[]
 for i in range(5):
  x=218+i*209
  top=g[172:252,x:x+88]
  lock=score(top,'lock');free=score(top,'free')
  if max(lock,free)<.66:continue
  name=identify(g[200:344,x+37:x+161],'id',.73)
  if name.endswith(('牌包','变化')):name=identify(g[317:405,x+6:x+131],'word',.79)
  if name=='?':name=shop_icon(im,x)
  price=identify(g[440:519,x+136:x+197],'price',.83)
  items.append([i+1,name,price,lock>free])
 return dict(t=t,mode='商店',owned=owned(im),gold=identify(g[26:48,1179:1208],'gold',.92),slots=identify(g[632:664,195:227],'slot'),extra=extra_count(g[634:664,544:579]),fee=identify(g[99:125,967:990],'fee'),items=items)
