import os, json, sqlite3, secrets, hashlib, hmac, time
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path
ROOT=Path(__file__).parent
DB=os.environ.get('DATABASE_PATH',str(ROOT/'data'/'carerelay.db'))
Path(DB).parent.mkdir(parents=True,exist_ok=True)
def connection():
 c=sqlite3.connect(DB); c.row_factory=sqlite3.Row; return c
def password(p,s): return hashlib.scrypt(p.encode(),salt=bytes.fromhex(s),n=16384,r=8,p=1).hex()
def init():
 with connection() as c:
  c.executescript('CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY,email TEXT UNIQUE,password TEXT,salt TEXT,role TEXT); CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY,user_id INTEGER,expires REAL); CREATE TABLE IF NOT EXISTS records(id INTEGER PRIMARY KEY,kind TEXT,body TEXT); CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY,at TEXT DEFAULT CURRENT_TIMESTAMP,user_id INTEGER,action TEXT);')
  if not c.execute('SELECT 1 FROM users').fetchone():
   p=os.environ.get('ADMIN_PASSWORD',''); email=os.environ.get('ADMIN_EMAIL','')
   if len(p)<14 or not email: raise RuntimeError('Set ADMIN_EMAIL and ADMIN_PASSWORD (at least 14 characters) before first startup.')
   salt=secrets.token_hex(16); c.execute('INSERT INTO users(email,password,salt,role) VALUES(?,?,?,?)',(email,password(p,salt),salt,'Administrator'))
class Handler(BaseHTTPRequestHandler):
 def log_message(self,*args): pass
 def send(self,status,obj):
  data=json.dumps(obj).encode(); self.send_response(status); self.send_header('Content-Type','application/json'); self.send_header('Cache-Control','no-store'); self.send_header('X-Content-Type-Options','nosniff'); self.end_headers(); self.wfile.write(data)
 def do_GET(self):
  if self.path=='/health': return self.send(200,{'status':'ok'})
  if self.path.startswith('/api/') : return self.api()
  if self.path!='/': return self.send(404,{'error':'Not found'})
  data=(ROOT/'public/index.html').read_bytes(); self.send_response(200); self.send_header('Content-Type','text/html; charset=utf-8'); self.send_header('X-Frame-Options','DENY'); self.end_headers(); self.wfile.write(data)
 def do_POST(self): self.api()
 def api(self):
  try:
   size=int(self.headers.get('Content-Length','0'))
   if size>65536:return self.send(413,{'error':'Request too large'})
   body=json.loads(self.rfile.read(size) or b'{}') if self.command=='POST' else {}
   with connection() as c:
    if self.path=='/api/login' and self.command=='POST':
     u=c.execute('SELECT * FROM users WHERE email=?',(body.get('email',''),)).fetchone()
     if not u or not hmac.compare_digest(u['password'],password(str(body.get('password','')),u['salt'])):
      time.sleep(1);return self.send(401,{'error':'Invalid credentials'})
     token=secrets.token_urlsafe(32); c.execute('INSERT INTO sessions VALUES(?,?,?)',(hashlib.sha256(token.encode()).hexdigest(),u['id'],time.time()+28800)); return self.send(200,{'token':token,'role':u['role']})
    token=self.headers.get('Authorization','').removeprefix('Bearer ')
    u=c.execute('SELECT users.* FROM sessions JOIN users ON users.id=sessions.user_id WHERE token=? AND expires>?',(hashlib.sha256(token.encode()).hexdigest(),time.time())).fetchone()
    if not u:return self.send(401,{'error':'Sign in required'})
    if self.path=='/api/logout':
     c.execute('DELETE FROM sessions WHERE token=?',(hashlib.sha256(token.encode()).hexdigest(),));return self.send(200,{'ok':True})
    if self.path=='/api/users' and self.command=='POST':
     if u['role']!='Administrator':return self.send(403,{'error':'Administrator required'})
     if body.get('role') not in ['Administrator','Doctor','Nurse','Ward & Cleaning','Ambulance','Emergency Trolley']:return self.send(400,{'error':'Invalid role'})
     if len(body.get('password',''))<14:return self.send(400,{'error':'Password must contain at least 14 characters'})
     salt=secrets.token_hex(16); c.execute('INSERT INTO users(email,password,salt,role) VALUES(?,?,?,?)',(body['email'],password(body['password'],salt),salt,body['role']));c.execute('INSERT INTO audit(user_id,action) VALUES(?,?)',(u['id'],'User created'));return self.send(201,{'ok':True})
    if self.path=='/api/patients':
     if u['role'] not in ['Administrator','Doctor','Nurse']:return self.send(403,{'error':'Access denied'})
     if self.command=='GET':return self.send(200,[dict(id=r['id'],**json.loads(r['body'])) for r in c.execute("SELECT * FROM records WHERE kind='patient'")])
     if u['role']!='Administrator':return self.send(403,{'error':'Administrator required'})
     if not body.get('name') or not str(body.get('age','')).isdigit() or not 0<=int(body['age'])<=120:return self.send(400,{'error':'Valid name and age required'})
     clean={k:str(body.get(k,''))[:500] for k in ['name','age','gender','complaint','ward']};c.execute('INSERT INTO records(kind,body) VALUES(?,?)',('patient',json.dumps(clean)));c.execute('INSERT INTO audit(user_id,action) VALUES(?,?)',(u['id'],'Patient registered'));return self.send(201,{'ok':True})
    if self.path=='/api/audit' and self.command=='GET':
     if u['role']!='Administrator':return self.send(403,{'error':'Administrator required'})
     return self.send(200,[dict(r) for r in c.execute('SELECT * FROM audit ORDER BY id DESC LIMIT 500')])
    return self.send(404,{'error':'Not implemented'})
  except (ValueError,KeyError,sqlite3.IntegrityError):self.send(400,{'error':'Invalid or duplicate data'})
if __name__=='__main__':
 init();ThreadingHTTPServer(('0.0.0.0',int(os.environ.get('PORT','8080'))),Handler).serve_forever()
