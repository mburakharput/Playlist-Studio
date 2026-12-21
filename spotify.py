"""Spotify transport and PKCE. Mutations are never blindly retried."""
import base64
import hashlib
import http.server
import json
import math
import secrets
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import webbrowser

API = 'https://api.spotify.com/v1'
TOKEN = 'https://accounts.spotify.com/api/token'
REDIRECT = 'http://127.0.0.1:8888/callback'
DEFAULT_CLIENT = 'f22596f6941746a38264af69faa00359'
SCOPES = 'playlist-read-private playlist-read-collaborative playlist-modify-public playlist-modify-private ugc-image-upload'


class Cancelled(Exception): pass


class SpotifyError(RuntimeError):
    def __init__(self,message,status):
        super().__init__(message);self.status=status


class Control:
    def __init__(self):
        self.cancelled = threading.Event()
        self.paused = threading.Event()

    def check(self):
        while self.paused.is_set():
            if self.cancelled.wait(.1): raise Cancelled('İşlem iptal edildi.')
        if self.cancelled.is_set(): raise Cancelled('İşlem iptal edildi.')

    def wait(self, seconds):
        end = time.monotonic()+seconds
        while time.monotonic()<end:
            self.check()
            self.cancelled.wait(min(.1,max(0,end-time.monotonic())))


def retry_after_seconds(value):
    """Return a bounded delay for an HTTP Retry-After seconds value.

    Unsupported or malformed values never block the worker or cause a crash.
    """
    try:
        delay = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    if not math.isfinite(delay) or delay < 0 or delay > 30:
        return None
    return delay


class Spotify:
    def __init__(self, vault, client_id=DEFAULT_CLIENT):
        self.vault = vault
        self.client_id = client_id
        self.session = vault.load()
        if self.session.get('client_id') != client_id: self.session = {}
        self.control = Control()
        self.user_id = None

    def set_session(self, value):
        self.session = {**self.session, **value, 'expires_at':time.time()+value.get('expires_in',3600)-45,'client_id':self.client_id}
        self.vault.save(self.session)

    def token_request(self, fields):
        req = urllib.request.Request(TOKEN, data=urllib.parse.urlencode(fields).encode(),headers={'Content-Type':'application/x-www-form-urlencoded'})
        try:
            with urllib.request.urlopen(req,timeout=30) as f: value=json.load(f)
        except urllib.error.HTTPError:
            raise RuntimeError('Spotify oturumu yenilenemedi. Yeniden bağlanın.') from None
        self.set_session(value)

    def refresh(self):
        if not self.session.get('refresh_token'): raise RuntimeError("Önce Spotify'a bağlanın.")
        self.token_request({'grant_type':'refresh_token','refresh_token':self.session['refresh_token'],'client_id':self.client_id})

    def login(self):
        verifier = secrets.token_urlsafe(64)
        challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip('=')
        state = secrets.token_urlsafe(32)
        result = {}
        class Handler(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                q=urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
                valid=urllib.parse.urlparse(self.path).path=='/callback' and secrets.compare_digest(q.get('state',[''])[0],state)
                self.send_response(200 if valid else 400);self.end_headers()
                if valid:
                    result.update({k:v[0] for k,v in q.items()})
                    self.wfile.write(b'Spotify login received. You can close this window.')
            def log_message(self,*args): pass
        class Server(http.server.HTTPServer): allow_reuse_address=True
        with Server(('127.0.0.1',8888),Handler) as server:
            server.timeout=.2
            params={'client_id':self.client_id,'response_type':'code','redirect_uri':REDIRECT,'scope':SCOPES,'code_challenge_method':'S256','code_challenge':challenge,'state':state}
            webbrowser.open('https://accounts.spotify.com/authorize?'+urllib.parse.urlencode(params))
            deadline=time.monotonic()+120
            while not result and time.monotonic()<deadline:
                self.control.check();server.handle_request()
        if result.get('error'): raise RuntimeError('Spotify izni verilmedi.')
        if not result.get('code'): raise RuntimeError('Giriş zaman aşımı.')
        self.session={}
        self.token_request({'client_id':self.client_id,'grant_type':'authorization_code','code':result['code'],'redirect_uri':REDIRECT,'code_verifier':verifier})
        return self.profile()

    def profile(self):
        p=self.request('/me');self.user_id=p['id'];return p

    def request(self, path, method='GET', data=None, raw=False):
        url=path if path.startswith(API+'/') else API+path if path.startswith('/') else ''
        if not url or not url.startswith(API+'/'): raise ValueError('Geçersiz Spotify adresi.')
        attempts=0;refreshed=False
        while True:
            self.control.check()
            if self.session.get('expires_at',0)<time.time(): self.refresh()
            headers={'Authorization':'Bearer '+self.session['access_token'],'Accept':'application/json'}
            body=data if raw else json.dumps(data).encode() if data is not None else None
            if body is not None: headers['Content-Type']='image/jpeg' if raw else 'application/json'
            req=urllib.request.Request(url,data=body,headers=headers,method=method)
            try:
                with urllib.request.urlopen(req,timeout=30) as f:
                    content=f.read();return json.loads(content) if content else {}
            except urllib.error.HTTPError as exc:
                payload=exc.read().decode(errors='replace')
                if exc.code==401 and not refreshed:
                    self.refresh();refreshed=True;continue
                if exc.code==429:
                    if 'QUOTA_EXCEEDED' in payload: raise RuntimeError('Spotify günlük/hesap kotası doldu. Çalışma kaydedildi; daha sonra devam edin.') from None
                    wait=retry_after_seconds(exc.headers.get('Retry-After','2'))
                    if method=='GET' and attempts<3 and wait is not None:
                        attempts+=1;self.control.wait(wait);continue
                if method=='GET' and exc.code in (500,502,503,504) and attempts<2:
                    attempts+=1;self.control.wait(attempts);continue
                messages={403:'Bu işlem için Spotify izni veya uygulama erişimi yok.',404:'Spotify kaydı bulunamadı.',429:'Spotify istek sınırı. Bir süre sonra tekrar deneyin.'}
                raise SpotifyError(messages.get(exc.code,'Spotify HTTP %s. İşlemin sonucunu playlist üzerinden kontrol edin.'%exc.code),exc.code) from None
            except (urllib.error.URLError,TimeoutError) as exc:
                if method=='GET' and attempts<2:
                    attempts+=1;self.control.wait(attempts);continue
                raise RuntimeError('Bağlantı kesildi. Yazma işlemleri otomatik tekrarlanmadı; Spotify listesini kontrol edin.') from exc

    def pages(self, path):
        out=[]
        while path:
            d=self.request(path);out.extend(x for x in d.get('items',[]) if x);path=d.get('next')
        return out

    def playlists(self): return self.pages('/me/playlists?limit=50')

    def playlist(self, pid): return self.request('/playlists/'+pid)

    def entries(self, pid):
        # Preserve every position, including unavailable and local entries.
        return self.pages('/playlists/'+pid+'/items?limit=50')

    def tracks(self, pid):
        return [t for x in self.entries(pid) if (t:=x.get('item') or x.get('track')) and t.get('type','track')=='track']

    def create(self, name, description=''):
        return self.request('/me/playlists','POST',{'name':name,'description':description,'public':False})

    def search(self, artist, title):
        from matching import best_match
        result={}
        for query in ('track:"%s" artist:"%s"'%(title.replace('"',' '),artist.replace('"',' ')),title+' '+artist):
            self.control.check()
            d=self.request('/search?'+urllib.parse.urlencode({'q':query,'type':'track','limit':10}))
            for t in (d.get('tracks') or {}).get('items',[]):
                if t and t.get('uri'): result[t['uri']]=t
            match=best_match(artist,title,list(result.values()))
            if match and match[2]: break
        return list(result.values())
