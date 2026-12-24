import sys,os,webbrowser,secrets,time
from pathlib import Path
here=Path(__file__).resolve().parent
os.chdir(here)
data_dir=here/'曲库'
data_dir.mkdir(exist_ok=True)
sys.stdout=sys.stderr=open(data_dir/'studio.log','a',encoding='utf8',buffering=1)
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
import engine as e
from engine import DB,AS,VIDEOS,uid,safe,json,threading,traceback
from urllib.parse import unquote
token='/'+secrets.token_urlsafe(24)+'/'
lock=threading.Lock()
def load(k):return json.loads((DB/(safe(k)+'.json')).read_text('utf8'))
def library():
    return [dict(id=p['id'],name=p['name'],bpm=p['bpm']) for p in [load(f.stem) for f in sorted(DB.glob('*.json'),key=lambda f:-f.stat().st_mtime)]]
class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def send(self,data,mime='application/json',status=200):
        if not isinstance(data,bytes):data=json.dumps(data,ensure_ascii=False).encode()
        self.send_response(status);self.send_header('Content-Type',mime)
        self.send_header('Content-Length',str(len(data)))
        self.send_header('Referrer-Policy','no-referrer')
        self.send_header('X-Frame-Options','DENY')
        self.end_headers();self.wfile.write(data)
    def do_GET(self):
        if not self.path.startswith(token):return self.send({},status=404)
        k=self.path[len(token):]
        try:
            if not k:return self.send((here/'index.html').read_bytes(),'text/html; charset=utf-8')
            if k.startswith('img/'):return self.send((AS/(safe(k[4:])+'.png')).read_bytes(),'image/png')
            if k=='icon.ico':return self.send((here/'icon.ico').read_bytes(),'image/x-icon')
            if k=='list':return self.send(library())
            if k=='job':return self.send(e.job)
            if k.startswith('get/'):return self.send(load(k[4:]))
            self.send({},status=404)
        except Exception as ex:self.send(str(ex),status=400)
    def do_POST(self):
        if not self.path.startswith(token) or self.headers.get('X-Studio')!='1':return self.send({},status=403)
        k=self.path[len(token):]
        try:
            n=int(self.headers.get('Content-Length',0))
            if n>40000000:raise ValueError('单张图片最大 40 MB')
            data=self.rfile.read(n)
            if k=='row':return self.send(e.importpic(data,True))
            if k=='scan':
                return self.send(dict(rows=e.importpic(data),ref=None))
            p=json.loads(data)
            with lock:
                if k=='folder':os.startfile(VIDEOS)
                elif k=='save':e.save(p)
                elif k=='cancel':e.job['cancel']=True
                elif k=='export':
                    if e.job['state']=='busy':raise ValueError('请等待上次导出完成')
                    e.save(p);e.job={'state':'busy','percent':0}
                    threading.Thread(target=e.encode,args=(p,),daemon=True).start()
                else:raise ValueError('未知请求')
            self.send(True)
        except Exception as ex:
            traceback.print_exc();self.send(str(ex),status=400)
if __name__=='__main__':
    server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
    url=f'http://127.0.0.1:{server.server_port}'+token
    print(url, file=sys.__stdout__, flush=True)
    if '--test' not in sys.argv:webbrowser.open(url)

    server.timeout=3
    last=time.time()
    class Live(Handler):
        def handle(self):
            global last
            last=time.time();super().handle()
    server.RequestHandlerClass=Live
    while time.time()-last<360 or e.job['state']=='busy':server.handle_request()


