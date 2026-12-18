import json,time,threading,secrets,os,socket,webbrowser,string
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
os.chdir(Path(__file__).parent)
port=int(os.getenv('PORT','8732'))
rooms={}
lock=threading.Lock()
file=Path("records.json")
scores=json.loads(file.read_text()) if file.exists() else {}
ips=[]
for host in [socket.gethostname(),'localhost']:
 try: ips.extend(socket.gethostbyname_ex(host)[2])
 except OSError: pass
try:
 import subprocess
 for i in ['en0','en1','en2']:
  ips.append(subprocess.check_output(['ipconfig','getifaddr',i],stderr=subprocess.DEVNULL).decode().strip())
except OSError: pass
except subprocess.CalledProcessError: pass
urls=['http://%s:%s'%(a,port) for a in dict.fromkeys(ips) if a and not a.startswith('127.')]
def api(d):
 now=time.monotonic()
 a=d['a']; k=str(max(0,min(11,int(d.get('k',0)))))
 if a=='rank': return dict(rows=scores.get(k,[]))
 if a=='info':return dict(urls=urls)
 for c,r in list(rooms.items()):
  for t,p in list(r['p'].items()):
   if now-p['seen']>18:del r['p'][t]
  if not r['p']:del rooms[c]
 c=d.get('c','')
 if a=='new':
  while True:
   c=''.join(secrets.choice('ABCDEFGHJKLMNPQRSTUVWXYZ23456789') for _ in range(5))
   if c not in rooms:break
  rooms[c]=dict(k=k,p={},start=0)
 if c not in rooms:return dict(err='房间不存在或已关闭')
 r=rooms[c]; ps=r['p']; t=d.get('t')
 if a in ('new','join'):
  if r['start']:return dict(err='比赛中，请等房主返回房间')
  if len(ps)>=4:return dict(err='房间已满')
  t=secrets.token_hex(16)
  ps[t]=dict(id=next(i for i in range(4) if all(p['id']!=i for p in ps.values())),name=str(d['name']).strip()[:10] or '小飞行员',x=90,y=390,f=1,time=0,n=0,seen=now)
 if t not in ps:return dict(err='已离开房间')
 p=ps[t];p['seen']=now
 if a=='leave':
  del ps[t];return {}
 if t==next(iter(ps)):
  if a=='reset':r['start']=0
  if a=='start' and not r['start'] and len(ps)>1:
   r['start']=now+3
   for q in ps.values():q.update(x=90,y=390,time=0,n=0)
 elapsed=round((now-r['start'])*1000) if r['start'] else None
 if a=='sync' and elapsed!=None and elapsed>0 and not p['time']:
  x=max(0,min(9000,int(d['x'])))
  p.update(x=x,y=max(-200,min(700,int(d['y']))),f=1 if d['f']>0 else -1,n=max(0,min(200,int(d['n']))))
  if d.get('win') and x>= (12+int(r['k'])//3)*360+180 and elapsed>=x*2.3:
   p['time']=elapsed
   rows=scores.setdefault(r['k'],[])
   rows.append([p['name'],elapsed,p['n']])
   rows.sort(key=lambda v:(v[1],-v[2]))
   del rows[50:]
   tmp=file.with_suffix('.tmp');tmp.write_text(json.dumps(scores));tmp.replace(file)
 return dict(c=c,t=t,id=p['id'],k=int(r['k']),players=list(ps.values()),elapsed=elapsed)
class Handler(BaseHTTPRequestHandler):
 def log_message(self,*a):pass
 def reply(self,data,mime):
  self.send_response(200);self.send_header('Content-Type',mime);self.send_header('Content-Length',str(len(data)));self.send_header('Cache-Control','no-store');self.end_headers();self.wfile.write(data)
 def do_GET(self):
  if self.path.split('?')[0]!='/':return self.send_error(404)
  self.reply(Path('index.html').read_bytes(),'text/html; charset=utf-8')
 def do_POST(self):
  if self.path!='/api' or self.headers.get('Content-Type')!='application/json':return self.send_error(400)
  try:
   d=json.loads(self.rfile.read(min(2048,int(self.headers['Content-Length']))))
   with lock:res=api(d)
  except Exception:res=dict(err='请求失败')
  self.reply(json.dumps(res).encode(),'application/json')
if __name__=='__main__':
 s=ThreadingHTTPServer(('',port),Handler)
 print('好友地址',*urls,flush=True)
 if not os.getenv('NOOPEN'):webbrowser.open('http://localhost:'+str(port))
 s.serve_forever()
