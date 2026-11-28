from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
import json, secrets, threading, time, os
rooms={}; lock=threading.Lock()
class Handler(SimpleHTTPRequestHandler):
 def reply(self,data,status=200):
  raw=json.dumps(data).encode();self.send_response(status);self.send_header('Content-Type','application/json');self.send_header('Content-Length',str(len(raw)));self.end_headers();self.wfile.write(raw)
 def do_POST(self):
  if self.path not in ('/api/room','/api/state'):return self.reply({'error':'Not found'},404)
  try:
   n=int(self.headers.get('Content-Length',0))
   if n<1 or n>2048:return self.reply({'error':'Invalid request'},400)
   d=json.loads(self.rfile.read(n))
   with lock:
    if self.path=='/api/room':
     code=str(d.get('code','')).strip().upper()
     if not code:
      code=secrets.token_hex(3).upper()
      while code in rooms:code=secrets.token_hex(3).upper()
      rooms[code]={}
     if code not in rooms:return self.reply({'error':'Комната не найдена'},404)
     room=rooms[code];now=time.monotonic()
     for k,v in list(room.items()):
      if now-v['seen']>30:del room[k]
     if len(room)>=2:return self.reply({'error':'Комната заполнена'},409)
     token=secrets.token_urlsafe(24);room[token]={'x':0,'z':1,'yaw':0,'seen':now}
     return self.reply({'code':code,'token':token})
    code=str(d.get('code','')).upper();token=str(d.get('token',''));room=rooms.get(code)
    if not room or token not in room:return self.reply({'error':'Сессия не найдена'},403)
    now=time.monotonic()
    for k,v in list(room.items()):
     if now-v['seen']>30:del room[k]
    if token not in room:return self.reply({'error':'Сессия истекла'},403)
    p=room[token]
    for field in ('x','z','yaw'):
     val=float(d.get(field,0))
     if not -1000<val<1000:return self.reply({'error':'Invalid position'},400)
     p[field]=val
    p['seen']=now
    other=next(({'x':v['x'],'z':v['z'],'yaw':v['yaw']} for k,v in room.items() if k!=token),None)
    return self.reply({'count':len(room),'other':other})
  except (ValueError,TypeError,json.JSONDecodeError):return self.reply({'error':'Invalid data'},400)
if __name__=='__main__':ThreadingHTTPServer(('0.0.0.0',int(os.environ.get('PORT',8000))),Handler).serve_forever()
