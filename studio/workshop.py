"""Loopback-only UI. The browser cannot supply paths, native bytes or launch flags."""
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
import secrets,threading,subprocess,os,sys,json,re,traceback
from portable import RT,APP,insist as need
import draft as rt, vehicle, garage_runner
HERE=APP/'workshop'
files={'index.html','style.css','data.js','app.js','components.js','builder.js','builder.css','injector.js'}
recipes=APP/'WorkshopData/recipes'
need(recipes.resolve()==recipes,'Recipe directory alias')
nonce=secrets.token_hex(32)
lock=threading.Lock()
state=dict(busy=False,message='')
def decode(raw):
    def unique(pairs):
        obj=dict(pairs)
        need(len(obj)==len(pairs),'Duplicate recipe key')
        return obj
    return json.loads(raw,object_pairs_hook=unique,parse_constant=lambda v:need(False,'Invalid number'))
def load(f):
    need(f.resolve()==f and f.stat().st_size<=32768 and f.stat().st_nlink==1,'Invalid recipe file')
    r=decode(f.read_bytes())
    return vehicle.upgrade(r)
def library():
    items=[]
    for f in sorted(recipes.glob('*.json'),key=lambda f:-f.stat().st_mtime_ns):
        if not re.fullmatch('[0-9a-f]{32}',f.stem):continue
        try:items.append([f.stem,load(f)['name']])
        except (OSError,ValueError,TypeError,KeyError):continue
    return items
def session(key):
    try:message=garage_runner.play(key)
    except Exception as exc:message='Launch stopped. '+str(exc)
    with lock:state.update(busy=False,message=message)
def api(action,obj):
    with lock:
        if action=='session':return dict(library=library())
        if action=='load':
            need(type(obj)==str and re.fullmatch('[0-9a-f]{32}',obj),'Invalid recipe ID')
            return load(recipes/(obj+'.json'))
        if action=='import':
            need(type(obj)==str,'Invalid JSON')
            need(len(obj.encode())<=32768,'Recipe is too large.')
            return vehicle.upgrade(decode(obj))
        if action=='plan':return vehicle.calculate(obj,False)[0]
        if action=='status':return state.copy()
        if action in ('preview','commit','play'):
            need(not state['busy'],'A Workshop session is already running.')
            if action=='play':
                vehicle.folder(obj)
                state.update(busy=True,message='Preparing private content and launching the copy. Keep the console open.')
                threading.Thread(target=session,args=(obj,)).start()
                return state.copy()
            return vehicle.inspect(obj,action=='commit')
        vehicle.calculate(obj)
        if action=='save':
            rt.write(recipes/(secrets.token_hex(16)+'.json'),json.dumps(obj,indent=2).encode())
            return library()
        raise ValueError('Unknown action')
class Server(BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def send(self,payload,mime='application/json',code=200):
        if mime=='application/json':payload=json.dumps(payload).encode()
        self.send_response(code)
        self.send_header('Content-Type',mime+'; charset=utf-8')
        self.send_header('Content-Length',str(len(payload)))
        if self.path=='/data.js':self.send_header('Content-Encoding','gzip')
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Frame-Options','DENY')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Cross-Origin-Resource-Policy','same-origin')
        self.end_headers()
        self.wfile.write(payload)
    def do_GET(self):
        key=self.path[1:] or 'index.html'
        if self.headers.get('Host')!=host or key not in files:return self.send({},code=404)
        data=((RT/'workshop.js.gz') if key=='data.js' else (HERE/key)).read_bytes()
        if key=='index.html':
            data=data.replace(b'WORKSHOP_TOKEN',nonce.encode())
            if not all(rt.cars.get(k,{}).get('native') for k in (rt.NSX,rt.PEU,rt.CAST)):
                data=re.sub(b'<select id="pair">.*?</select>',b'<select id="pair"><option value="local">Installed pair</option><option value="custom" disabled>Custom comparison</option></select>',data,flags=re.S)
                data=data.replace(b'Load 905 example',b'Load local example')
        self.send(data,{'js':'text/javascript','html':'text/html','css':'text/css'}[key.split('.')[-1]])
    def do_POST(self):
        if self.headers.get('Host')!=host or self.headers.get('Origin')!=url or self.headers.get('X-Workshop')!=nonce or self.headers.get('Content-Type')!='application/json':
            return self.send({},code=403)
        try:
            n=int(self.headers.get('Content-Length','0'))
            need(0<n<=(2800000 if self.path in ('/preview','/commit') else 65536),'Invalid length')
            self.send(api(self.path[1:],decode(self.rfile.read(n))))
        except Exception as exc:
            self.send(dict(error=str(exc) or 'Request rejected'),code=400)
def main():
    global host,url
    with ThreadingHTTPServer(('127.0.0.1',0),Server) as http:
        host='127.0.0.1:'+str(http.server_port)
        url='http://'+host
        print('GT99LAB Hybrid Workshop | Copy-only tests | '+url,flush=True)
        print('Keep this window open. Ctrl+C stops Workshop.',flush=True)
        if '--no-browser' not in sys.argv:os.startfile(url)
        try:http.serve_forever()
        except KeyboardInterrupt:pass
