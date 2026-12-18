import json,os,threading,unittest
from unittest.mock import patch
from http.server import BaseHTTPRequestHandler,HTTPServer
import planner
class Handler(BaseHTTPRequestHandler):
 def do_POST(self):
  data=json.loads(self.rfile.read(int(self.headers['Content-Length'])))
  self.server.calls.append((self.path,self.headers.get('Authorization'),data))
  if self.path=='/redirect/chat/completions':
   self.send_response(302);self.send_header('Location','/unexpected');self.end_headers();return
  m=dict(content=json.dumps(dict(pick=self.server.pick)))
  self.send_response(200);self.end_headers()
  self.wfile.write(json.dumps(dict(message=m) if self.path=='/api/chat' else dict(choices=[dict(message=m)])).encode())
 def log_message(self,*args):pass
class ProviderTests(unittest.TestCase):
 def setUp(self):
  self.server=HTTPServer(('127.0.0.1',0),Handler)
  self.server.calls=[];self.server.pick=2
  self.url='http://127.0.0.1:'+str(self.server.server_port)
  self.thread=threading.Thread(target=self.server.serve_forever,args=(.01,),daemon=True)
  self.thread.start()
 def tearDown(self):
  self.server.shutdown();self.thread.join();self.server.server_close()
 def run_pick(self,mode,path):
  with patch.object(planner,'PROVIDER',mode),patch.dict(os.environ,ORACLE_TOKEN='dummy-for-local-test',ORACLE_MODEL='mock',ORACLE_URL=self.url+path):
   return planner.request('候选', [1,2],2)
 def test_modes(self):
  self.assertEqual(self.run_pick('api','/v1/'),2)
  self.assertEqual(self.run_pick('api','/v1/chat/completions'),2)
  self.assertEqual(self.run_pick('local',''),2)
  self.assertEqual([x[0] for x in self.server.calls],['/v1/chat/completions']*2+['/api/chat'])
  self.assertEqual(self.server.calls[0][1],'Bearer dummy-for-local-test')
  self.assertIsNone(self.server.calls[2][1])
 def test_unsafe(self):
  self.server.pick=9
  with self.assertRaises(ValueError):self.run_pick('api','/v1')
  with self.assertRaises(planner.urllib.error.HTTPError):self.run_pick('api','/redirect')
  with patch.dict(os.environ,ORACLE_URL='http://invalid.example/v1'):
   with self.assertRaises(ValueError):planner.request('test',[2],1)
  self.assertEqual(len(self.server.calls),2)
 def test_rules_only(self):
  with patch.object(planner,'request') as request:
   self.assertFalse(planner.Advisor(False).enabled)
   request.assert_not_called()
