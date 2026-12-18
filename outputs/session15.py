"""Only small structured results leave the live process. No screenshot files."""
import json
from rules import ROOT, RULES, PROTECT, SUIT, CHOICE

def save(path,data):
 temp=path.with_suffix('.tmp')
 temp.write_text(json.dumps(data,ensure_ascii=False),'utf8')
 temp.replace(path)
def load(path):
 try:return json.loads(path.read_text('utf8'))
 except (OSError,ValueError):return {}
class Session:
 def __init__(self,args):
  self.enabled='--session' in args
  if self.enabled:
   key=args[args.index('--session')+1]
   assert key.isalnum()
   root=ROOT.parent/'work'
   self.config=root/('edit-'+key+'.json')
   self.status=root/('status-'+key+'.json')
  self.revision=None
  self.previous=None
 def sync(self,c):
  if not self.enabled:return
  d=load(self.config)
  if d.get('revision')==self.revision:return
  self.revision=d.get('revision')
  if d.get('epoch')!=c.epoch:return
  c.manual=set(d.get('on',[]))&RULES.keys()
  c.excluded=set(d.get('off',[]))&RULES.keys()
  c.choice={k:v for k,v in d.get('choice',{}).items() if k in CHOICE and v in list(SUIT)}
  c.ready=set(d.get('ready',[]))&PROTECT
 def publish(self,c,tracker):
  if not self.enabled:return
  data=dict(owned=sorted(c.owned),manual=sorted(c.manual),excluded=sorted(c.excluded),epoch=c.epoch,choice=c.choice,ready=sorted(c.ready),
            rivals=[dict(owned=sorted(a['owned']),deck=a['deck']) for a in tracker.archive],deck=c.deck)
  if data!=self.previous:
   try:save(self.status,data);self.previous=data
   except OSError:pass
