"""Local browser alternative to pywebview; Python standard library + optional pyserial."""
import argparse, json, queue, re, secrets, threading, webbrowser, traceback, os, sys, subprocess
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from urllib.parse import urlsplit
from app import ExhibitAPI
from hardware_manager import HardwareManager
from result_repository import ASSETS

METHODS = {'initial_birthdays','start','confirm','show_result','touch','hardware_scene','wait_charge','dispense','frenzy_frame','frenzy_end'}

def build_server(hardware=None, birthdays=None, port=0):
    api=ExhibitAPI(birthdays, hardware)
    events=queue.Queue(maxsize=512)
    token=secrets.token_urlsafe(24)
    class Screen:
        def controller_event(self, line):
            try: events.put_nowait(line)
            except queue.Full: print('Input queue full; dropped event', flush=True)
    class Handler(SimpleHTTPRequestHandler):
        def __init__(self,*a,**kw):
            super().__init__(*a,directory=str(ASSETS),**kw)
        def log_message(self, format, *args):
            if args and str(args[1]) not in ('200','206','304'): super().log_message(format,*args)
        def send_json(self,data,status=200):
            b=json.dumps(data,ensure_ascii=False).encode('utf-8')
            self.send_response(status); self.send_header('Content-Type','application/json; charset=utf-8'); self.send_header('Content-Length',str(len(b))); self.send_header('Cache-Control','no-store'); self.end_headers(); self.wfile.write(b)
        def authorized(self):
            return self.headers.get('X-WMM-Token')==token
        def do_GET(self):
            path=urlsplit(self.path).path
            if path=='/hardware-status':
                if not self.authorized(): return self.send_json({'error':'Forbidden'},403)
                if isinstance(hardware, HardwareManager): return self.send_json(hardware.status())
                rows=hardware.status() if hardware is not None else [dict(role=r,port=None,state='unconfigured',error=None,last=None,count=0) for r in ('P1','P2','FX')]
                return self.send_json({'mode':'hardware' if hardware is not None else 'screen', 'boards':rows})
            if path=='/hardware-ports':
                if not self.authorized(): return self.send_json({'error':'Forbidden'},403)
                return self.send_json(hardware.list_ports() if isinstance(hardware, HardwareManager) else {'ports':[]})
            if path=='/events':
                if not self.authorized(): return self.send_json({'error':'Forbidden'},403)
                lines=[]
                while len(lines)<64:
                    try: lines.append(events.get_nowait())
                    except queue.Empty: break
                return self.send_json(lines)
            if path=='/bridge.js':
                b=BRIDGE.replace('__TOKEN__',token).encode('utf-8')
                self.send_response(200); self.send_header('Content-Type','application/javascript; charset=utf-8'); self.send_header('Content-Length',str(len(b))); self.send_header('Cache-Control','no-store'); self.end_headers(); self.wfile.write(b); return
            super().do_GET()
        def do_POST(self):
            if urlsplit(self.path).path not in ('/api','/hardware-configure','/hardware-test') or not self.authorized(): return self.send_json({'error':'Forbidden'},403)
            try:
                n=int(self.headers.get('Content-Length','0'))
                if not 0<n<=8192: raise ValueError('Invalid request size')
                req=json.loads(self.rfile.read(n))
                if urlsplit(self.path).path=='/hardware-test':
                    if not isinstance(hardware, HardwareManager): raise ValueError('Hardware unavailable')
                    return self.send_json({'result':hardware.test_device(req['role'],req['action'],req.get('value'))})
                if urlsplit(self.path).path=='/hardware-configure':
                    if not isinstance(hardware, HardwareManager): raise ValueError('Connection changes unavailable')
                    hardware.configure(req.get('mode'),req.get('ports'))
                    return self.send_json(hardware.status())
                name=req['method']; args=req.get('args',[])
                if name not in METHODS or not isinstance(args,list): raise ValueError('Invalid API method')
                if isinstance(hardware, HardwareManager) and name=='start':
                    result=hardware.start_game(api.start)
                else:
                    result=getattr(api,name)(*args)
                    if isinstance(hardware, HardwareManager) and name=='hardware_scene': hardware.set_scene(args[0])
                return self.send_json({'result':result})
            except Exception as e:
                traceback.print_exc(); return self.send_json({'error':str(e)},500)
        def send_head(self):
            # Chrome/Edge may request byte ranges for MP4/MP3 playback.
            self._range=None
            path=Path(self.translate_path(self.path))
            header=self.headers.get('Range')
            if not header or not path.is_file(): return super().send_head()
            size=path.stat().st_size
            match=re.fullmatch(r'bytes=(\d*)-(\d*)',header)
            if not match: return super().send_head()
            a,b=match.groups()
            if not a and not b: return super().send_head()
            start=int(a) if a else max(0,size-int(b)); end=min(size-1,int(b)) if a and b else size-1
            if start>end or start>=size:
                self.send_response(416); self.send_header('Content-Range',f'bytes */{size}'); self.end_headers(); return None
            f=path.open('rb'); f.seek(start); self._range=end-start+1
            self.send_response(206); self.send_header('Content-Type',self.guess_type(str(path))); self.send_header('Accept-Ranges','bytes'); self.send_header('Content-Range',f'bytes {start}-{end}/{size}'); self.send_header('Content-Length',str(self._range)); self.end_headers(); return f
        def copyfile(self,source,outputfile):
            if self._range is None: return super().copyfile(source,outputfile)
            remaining=self._range
            while remaining:
                chunk=source.read(min(65536,remaining))
                if not chunk: break
                outputfile.write(chunk); remaining-=len(chunk)
    server=ThreadingHTTPServer(('127.0.0.1',port),Handler)
    if hardware is not None: hardware.run(Screen())
    return server

BRIDGE=r"""
(() => {
  if (window.pywebview?.api) return;
  const token = '__TOKEN__';
  const headers = {'Content-Type':'application/json','X-WMM-Token':token};
  window.wmmHardwareStatus=async()=>{ const res=await fetch('/hardware-status',{headers,cache:'no-store'}); if(!res.ok) throw new Error('HTTP '+res.status); return res.json(); };
  window.wmmPorts=async()=>{const res=await fetch('/hardware-ports',{headers,cache:'no-store'});return res.json();};
  window.wmmConfigure=async(mode,ports={})=>{const res=await fetch('/hardware-configure',{method:'POST',headers,body:JSON.stringify({mode,ports})});const data=await res.json();if(!res.ok)throw new Error(data.error);return data;};
  window.wmmTest=async(role,action,value=null)=>{
    const res=await fetch('/hardware-test',{method:'POST',headers,body:JSON.stringify({role,action,value})});
    const data=await res.json();
    if(!res.ok) throw new Error(data.error);
    return data.result;
  };
  if (location.pathname === '/console.html') return;
  const methods=['initial_birthdays','start','confirm','show_result','touch','hardware_scene','wait_charge','dispense','frenzy_frame','frenzy_end'];
  window.pywebview={api:Object.fromEntries(methods.map(method=>[method,async (...args)=>{
    const res=await fetch('/api',{method:'POST',headers,body:JSON.stringify({method,args})});
    const data=await res.json(); if(!res.ok) throw new Error(data.error); return data.result;
  }]))};
  async function poll(){
    try {
      const res=await fetch('/events',{headers,cache:'no-store'});
      if(!res.ok) throw new Error('Hardware connection error');
      for(const line of await res.json()) window.exhibit?.controllerEvent(line);
    } catch(e) { console.error(e); }
    setTimeout(poll,60);
  }
  window.addEventListener('load',poll,{once:true});
})();
"""

def main():
    parser=argparse.ArgumentParser()
    for role in ('p1','p2','fx'): parser.add_argument('--'+role)
    parser.add_argument('--birthdays',nargs=2)
    args=parser.parse_args()
    ports={r.upper():getattr(args,r) for r in ('p1','p2','fx') if getattr(args,r)}
    hardware=HardwareManager(); server=None
    try:
        server=build_server(hardware,args.birthdays)
        if ports: hardware.configure("manual",ports)
        url=f'http://127.0.0.1:{server.server_port}/browser.html'
        print('WMM is running:',url,flush=True)
        print('Keep this console open. Close it to stop the app.',flush=True)
        print('If the browser does not open, paste the URL into Chrome or Edge.',flush=True)
        console_url=url.replace("browser.html", "console.html?browser")
        print("ESP32 console:", console_url, flush=True)
        def open_browser():
            if sys.platform == 'darwin':
                # Chrome matches the previously working Windows browser; fall back to default.
                try:
                    subprocess.run(['/usr/bin/open', '-a', 'Google Chrome', url], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                    subprocess.run(['/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', '--new-window', console_url], check=True)
                    return
                except (OSError, subprocess.CalledProcessError):
                    pass
            webbrowser.open(url)
            webbrowser.open_new(console_url)
        threading.Timer(0.4, open_browser).start()
        server.serve_forever()
    except KeyboardInterrupt: pass
    finally:
        if server: server.server_close()
        if hardware: hardware.close()

if __name__=='__main__': main()
