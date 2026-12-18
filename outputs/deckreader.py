from pathlib import Path
import cv2 as cv,numpy as np
R=dict(np.load(Path(__file__).with_name('ranks.npz')))
def match(a,b):
 return cv.minMaxLoc(cv.matchTemplate(a,b,cv.TM_CCOEFF_NORMED))[1]
def readdeck(im):
 g=im[:,:,1]
 if match(g[238:259,864:1124],R['tab'])<.87:return None
 out=[]
 for i,y in enumerate([267,340,413,486]):
  for j in range(13):
   x=round(524.25+j*53.35)
   c=im[y:y+64,x:x+47];a=g[y:y+64,x:x+47]
   if c.max()<119 or c.mean()<57 and c[:,:,2].max()<116:break
   if match(a[17:46,10:38],R['trash'])>.79:continue
   held=match(a[16:48,10:38],R['hand'])>.72
   if c.mean()<68:break
   vals={}
   for k,b in R.items():
    if '_' in k:vals[k[0]]=max(vals.get(k[0],0),match(g[y-2:y+23,x-2:x+23],b))
   n,m=sorted(vals,key=vals.get,reverse=True)[:2]
   if vals[n]<.64 or vals[n]-vals[m]<.035:n='?'
   b,h,r=np.median(c[4:25,21:42],axis=(0,1))
   tag='黄金' if r>b+65 else '王国' if b>r+70 else '多彩' if b>h+17 and b>r+8 else '回溯' if h<226 else ''
   out.append([i,'10' if n=='T' else n,'' if held else tag,held])
 return out

