import queue
import base64,csv,hashlib,http.server,json,re,secrets,socketserver,threading,time,urllib.parse,urllib.request,urllib.error,webbrowser,tkinter as tk
from tkinter import ttk,filedialog,messagebox
CLIENT_ID="f22596f6941746a38264af69faa00359"; REDIRECT_URI="http://127.0.0.1:8888/callback"
API="https://api.spotify.com/v1"; AUTH="https://accounts.spotify.com/authorize"; TOKEN="https://accounts.spotify.com/api/token"
SCOPES="playlist-read-private playlist-read-collaborative playlist-modify-public playlist-modify-private"
def norm(s):
 s=(s or "").casefold().replace("&"," ve ").translate(str.maketrans("çğıöşüâîû","cgiosuaiu")); return re.sub(r"[^a-z0-9]+"," ",s).strip()
def sim(a,b):
 import difflib; return difflib.SequenceMatcher(None,norm(a),norm(b)).ratio()

def title_key(title):
 # Ignore mastering metadata, but retain live/remix/medley/part information.
 title=re.sub(r"\s*[\(\[][^\)\]]*\bremaster(?:ed)?\b[^\)\]]*[\)\]]", "",title or "",flags=re.I)
 title=re.sub(r"\s*[-–—]\s*(?:\d{4}\s+)?remaster(?:ed)?(?:\s+\d{4})?\s*$", "",title,flags=re.I)
 return norm(title)

def match_quality(artist,title,track):
 if not track or track.get("type","track")!="track" or not str(track.get("uri","")).startswith("spotify:track:"):return None
 wanted=norm(artist);target=title_key(title);found=title_key(track.get("name",""))
 if not wanted or not target or not found:return None
 names=[norm(a.get("name","")) for a in track.get("artists",[]) if a]
 artist_score=max((sim(wanted,a) for a in names),default=0)
 # Separate credited artists: extra collaborators do not lower an exact match.
 exact_artist=wanted in names
 if not exact_artist and artist_score<.90:return None
 title_score=sim(target,found)
 if target==found:
  title_score=1
 else:
  left=set(target.split());right=set(found.split());shared=left & right
  # Short unrelated names and medleys with an incidental shared word are rejected.
  prefix=(target.startswith(found+" ") or found.startswith(target+" "))
  coverage=len(shared)/max(len(left),len(right))
  if prefix and min(len(target),len(found))>=6 and title_score>=.55:
   title_score=max(title_score,.80)
  elif title_score<.86 or coverage<.5:return None
 strong=exact_artist and target==found
 return (.65*title_score+.35*artist_score,strong)

def best_match(artist,title,candidates):
 accepted=[]
 for track in candidates:
  quality=match_quality(artist,title,track)
  if quality:accepted.append((track,quality[0],quality[1]))
 return max(accepted,key=lambda x:(x[2],x[1]),default=None)

def search_candidates(artist,title,token,cancel=None):
 # A nonempty response can still contain no acceptable match.
 clean=lambda text:(text or "").replace('"',' ').strip()
 queries=['track:"%s" artist:"%s"'%(clean(title),clean(artist)),title+" "+artist]
 candidates=[];seen=set()
 for query in queries:
  if cancel is not None and cancel.is_set():break
  data=api(API+"/search?"+urllib.parse.urlencode({"q":query,"type":"track","limit":10}),token)
  for track in (data.get("tracks") or {}).get("items",[]):
   if track and track.get("uri") not in seen:
    seen.add(track.get("uri"));candidates.append(track)
  match=best_match(artist,title,candidates)
  if match and match[2]:break
 return candidates

def matching_row(artist,title,candidates,existing):
 result=best_match(artist,title,candidates)
 if not result:return ("",artist,title,"","","0","Bulunamadi","")
 track,score,strong=result
 exists=strong and track["uri"] in existing
 status="Zaten var" if exists else ("Guclu eslesme" if strong else "Kontrol et")
 names=", ".join(a.get("name","") for a in track.get("artists",[]) if a)
 return ("OK" if strong and not exists else "",artist,title,names,track.get("name",""),str(round(score*100)),status,track["uri"])

def api(url,tok,method="GET",data=None):
 h={"Accept":"application/json","Authorization":"Bearer "+tok}; body=None
 if data is not None: body=json.dumps(data).encode(); h["Content-Type"]="application/json"
 try:
  with urllib.request.urlopen(urllib.request.Request(url,data=body,headers=h,method=method),timeout=30) as f:
   x=f.read().decode(); return json.loads(x) if x else {}
 except urllib.error.HTTPError as e: raise RuntimeError("Spotify HTTP %s: %s"%(e.code,e.read().decode(errors="replace")[:500]))
class CB(http.server.BaseHTTPRequestHandler):
 code=None; state=None
 def do_GET(self):
  q=urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
  if q.get("state",[""])[0]!=self.state: self.send_response(400);self.end_headers();return
  CB.code=q.get("code",[None])[0]; self.send_response(200);self.end_headers();self.wfile.write(b"Spotify login OK. You can close this window.")
 def log_message(self,*a): pass
class App:
 def __init__(self,r):
  self.scan_playlist_id=None;self.scan_generation=0;self.scan_cancel=threading.Event();self.scanning=False
  self.r=r;self.ui_queue=queue.Queue();self.busy=False;r.report_callback_exception=lambda kind,error,tb:messagebox.showerror("Hata",str(error));self.tok=None;self.rows=[];self.pl=[];self.last_added=[];self.last_playlist_id=None;self.current_items=[];r.title("Spotify Playlist Manager v3.3");r.geometry("1280x780");r.minsize(1050,650)
  style=ttk.Style()
  try: style.theme_use("vista")
  except: pass
  style.configure("Title.TLabel",font=("Segoe UI",18,"bold"))
  style.configure("Card.TLabel",font=("Segoe UI",12,"bold"),padding=8)
  style.configure("Action.TButton",font=("Segoe UI",10,"bold"),padding=7)
  head=ttk.Frame(r,padding=(14,12));head.pack(fill="x")
  ttk.Label(head,text="Spotify Playlist Manager",style="Title.TLabel").pack(side="left")
  self.st=tk.StringVar(value="Hazir");ttk.Label(head,textvariable=self.st).pack(side="right")
  f=ttk.Frame(r,padding=(14,0,14,8));f.pack(fill="x")
  for txt,fn in [("Spotify'a Baglan",self.login),("Liste Yapistir",self.paste_list),("CSV Ac",self.load),("Karsilastir",self.scan),("Secilenleri Ekle",self.add),("Playlist > CSV",self.export_playlist),("Mukerrer Bul",self.find_duplicates),("Son Eklemeyi Geri Al",self.undo_last)]:
   ttk.Button(f,text=txt,command=fn,style="Action.TButton").pack(side="left",padx=3)
  cards=ttk.Frame(r,padding=(14,0,14,8));cards.pack(fill="x")
  self.card_total=tk.StringVar(value="Liste: 0");self.card_have=tk.StringVar(value="Mevcut: 0");self.card_good=tk.StringVar(value="Guclu: 0");self.card_check=tk.StringVar(value="Kontrol: 0");self.card_missing=tk.StringVar(value="Bulunamadi: 0")
  for var in (self.card_total,self.card_have,self.card_good,self.card_check,self.card_missing):
   ttk.Label(cards,textvariable=var,style="Card.TLabel",relief="groove",anchor="center").pack(side="left",fill="x",expand=True,padx=3)
  m=ttk.Frame(r,padding=(10,0));m.pack(fill="x");ttk.Label(m,text="Playlist:").pack(side="left");self.cb=ttk.Combobox(m,state="readonly",width=55);self.cb.pack(side="left",padx=5)
  ttk.Button(m,text="Alternatifleri Goster",command=self.alternatives).pack(side="left",padx=3)
  ttk.Button(m,text="Spotify'da Ac",command=self.open_spotify).pack(side="left",padx=3)
  self.cancel_button=ttk.Button(m,text="Taramayi Iptal Et",command=self.cancel_scan,state="disabled");self.cancel_button.pack(side="left",padx=3)
  self.cb.bind("<<ComboboxSelected>>",self.playlist_changed)
  filt=ttk.Frame(r,padding=(14,0,14,5));filt.pack(fill="x")
  ttk.Label(filt,text="Filtre:").pack(side="left")
  self.filter_var=tk.StringVar();self.filter_var.trace_add("write",lambda *_:self.apply_filter())
  ttk.Entry(filt,textvariable=self.filter_var,width=38).pack(side="left",padx=5)
  self.status_filter=tk.StringVar(value="Tumu")
  fc=ttk.Combobox(filt,textvariable=self.status_filter,state="readonly",width=18,values=["Tumu","Guclu eslesme","Kontrol et","Bulunamadi","Zaten var","Mukerrer","Manuel secildi"])
  fc.pack(side="left",padx=5);fc.bind("<<ComboboxSelected>>",lambda e:self.apply_filter())
  cs=("x","a","t","sa","st","p","d");ns=("Ekle","CSV Sanatci","CSV Sarki","Spotify Sanatci","Spotify Sarki","Puan","Durum");ws=(45,160,210,160,210,60,130)
  self.tv=ttk.Treeview(r,columns=cs,show="headings");[ (self.tv.heading(c,text=n),self.tv.column(c,width=w,anchor="w")) for c,n,w in zip(cs,ns,ws) ];self.tv.pack(fill="both",expand=True,padx=10,pady=10);self.tv.bind("<Double-1>",self.toggle)
  self.tv.tag_configure("good",background="#dff5e3")
  self.tv.tag_configure("check",background="#fff4cc")
  self.tv.tag_configure("missing",background="#f9dddd")
  self.tv.tag_configure("exists",background="#e8eef7")
  self.tv.tag_configure("manual",background="#e8def8")
  self.all_display_rows=[]
  self.r.after(50,self.drain_ui)
 def post(self,callback):self.ui_queue.put(callback)
 def drain_ui(self):
  try:
   while True:self.ui_queue.get_nowait()()
  except queue.Empty:pass
  finally:self.r.after(50,self.drain_ui)
 def bg(self,f):
  if self.busy:return messagebox.showinfo("Bilgi","Devam eden islemin tamamlanmasini bekle.")
  self.busy=True
  def run():
   try:self.guard(f)
   finally:self.post(lambda:setattr(self,"busy",False))
  threading.Thread(target=run,daemon=True).start()
 def guard(self,f):
  try:f()
  except Exception as e:self.post(lambda error=str(e):messagebox.showerror("Hata",error))
 def login(self):
  if self.busy:return
  self.invalidate_results();self.bg(self._login)
 def invalidate_results(self):
  self.scan_generation+=1;self.scan_playlist_id=None;self.all_display_rows=[]
  self.apply_filter();self.update_cards()
 def playlist_changed(self,event=None):
  self.scan_cancel.set();self.invalidate_results()
  self.st.set("Playlist degisti. Yeniden Karsilastir'a basin.")
 def cancel_scan(self):
  if self.scanning:
   self.scan_cancel.set();self.st.set("Iptal bekleniyor; devam eden istek tamamlanacak...")
 def update_cards(self):
  out=self.all_display_rows
  for var,label,status in ((self.card_have,"Mevcut","Zaten var"),(self.card_good,"Guclu","Guclu eslesme"),(self.card_check,"Kontrol","Kontrol et"),(self.card_missing,"Bulunamadi","Bulunamadi")):
   var.set("%s: %s"%(label,sum(z[6]==status for z in out)))
  self.card_total.set("Liste: %s"%len(out))
 def _login(self):
  v=base64.urlsafe_b64encode(secrets.token_bytes(64)).rstrip(b"=").decode();ch=base64.urlsafe_b64encode(hashlib.sha256(v.encode()).digest()).rstrip(b"=").decode();state=secrets.token_urlsafe(16);CB.code=None;CB.state=state
  srv=socketserver.TCPServer(("127.0.0.1",8888),CB);threading.Thread(target=srv.serve_forever,daemon=True).start()
  webbrowser.open(AUTH+"?"+urllib.parse.urlencode({"client_id":CLIENT_ID,"response_type":"code","redirect_uri":REDIRECT_URI,"scope":SCOPES,"code_challenge_method":"S256","code_challenge":ch,"state":state}))
  for _ in range(300):
   if CB.code:break
   time.sleep(.2)
  srv.shutdown();srv.server_close()
  if not CB.code:raise RuntimeError("Giris zaman asimi.")
  form=urllib.parse.urlencode({"client_id":CLIENT_ID,"grant_type":"authorization_code","code":CB.code,"redirect_uri":REDIRECT_URI,"code_verifier":v}).encode()
  with urllib.request.urlopen(urllib.request.Request(TOKEN,data=form,headers={"Content-Type":"application/x-www-form-urlencoded"}),timeout=30) as f:self.tok=json.loads(f.read())["access_token"]
  self.pl=[];url=API+"/me/playlists?limit=50"
  while url:
   d=api(url,self.tok);self.pl.extend(p for p in d.get("items",[]) if p);url=d.get("next")
  vals=[p["name"]+" ["+p["id"]+"]" for p in self.pl];self.post(lambda:(self.cb.configure(values=vals),self.cb.current(0) if vals else None,self.st.set("Spotify bagli")))
 def paste_list(self):
  w=tk.Toplevel(self.r);w.title("Listeyi Yapistir / CSV Olustur");w.geometry("780x590")
  ttk.Label(w,text="Sarkilari alt alta yapistir. Desteklenen ornekler:  Erkin Koray - Cemalim   |   Erkin Koray — Cemalim   |   Erkin Koray;Cemalim",padding=10).pack(fill="x")
  box=tk.Text(w,wrap="none",height=22);box.pack(fill="both",expand=True,padx=10)
  info=tk.StringVar(value="Hazir")
  ttk.Label(w,textvariable=info,padding=(10,5)).pack(fill="x")
  def parse():
   rows=[]
   for raw in box.get("1.0","end").splitlines():
    s=raw.strip()
    if not s:continue
    s=re.sub(r"^\s*\d+[\.\)\-:]\s*","",s)
    parts=None
    for sep in (" — "," – "," - ",";","\t"," | "):
     if sep in s:
      a,t=s.split(sep,1);parts=(a.strip(),t.strip());break
    if parts and all(parts):rows.append(parts)
   return rows
  def use_now():
   if self.busy:return messagebox.showinfo("Bilgi","Devam eden islemi bekleyin.",parent=w)
   rows=parse()
   if not rows:return messagebox.showwarning("Liste","Sanatci - Sarki biciminde satir bulunamadi.",parent=w)
   self.invalidate_results();self.rows=rows
   self.st.set(str(len(rows))+" satir listeden yuklendi")
   info.set(str(len(rows))+" parca programa aktarildi")
   messagebox.showinfo("Hazir",str(len(rows))+" parca taramaya hazir. Artik Eksikleri Tara'ya basabilirsin.",parent=w)
   w.destroy()
  def save_csv():
   if self.busy:return messagebox.showinfo("Bilgi","Devam eden islemi bekleyin.",parent=w)
   rows=parse()
   if not rows:return messagebox.showwarning("Liste","Sanatci - Sarki biciminde satir bulunamadi.",parent=w)
   p=filedialog.asksaveasfilename(parent=w,defaultextension=".csv",filetypes=[("CSV","*.csv")],initialfile="spotify_import.csv")
   if not p:return
   with open(p,"w",encoding="utf-8-sig",newline="") as f:
    wr=csv.writer(f);wr.writerow(["title","artist"])
    for a,t in rows:wr.writerow([t,a])
   self.invalidate_results();self.rows=rows
   self.st.set(str(len(rows))+" satir listeden yuklendi")
   info.set(str(len(rows))+" parca CSV olarak kaydedildi ve programa yuklendi")
   messagebox.showinfo("Tamam","CSV kaydedildi. Liste ayni zamanda programa yuklendi; CSV Sec yapmana gerek yok.",parent=w)
  bf=ttk.Frame(w,padding=10);bf.pack(fill="x")
  ttk.Button(bf,text="Dogrudan Programa Aktar",command=use_now).pack(side="left",padx=5)
  ttk.Button(bf,text="CSV Kaydet + Programa Aktar",command=save_csv).pack(side="left",padx=5)
  ttk.Button(bf,text="Kapat",command=w.destroy).pack(side="right",padx=5)
 def load(self):
  if self.busy:return
  p=filedialog.askopenfilename(filetypes=[("CSV","*.csv")])
  if not p:return
  rr=None
  for enc in ("utf-8-sig","utf-8","cp1254"):
   try:
    with open(p,encoding=enc,newline="") as f:rr=list(csv.DictReader(f))
    break
   except UnicodeDecodeError:pass
  if not rr:return
  k={x.casefold().strip():x for x in rr[0]};tt=k.get("title") or k.get("track name") or k.get("şarkı");aa=k.get("artist") or k.get("artist name(s)") or k.get("sanatçı")
  if not tt or not aa:return messagebox.showerror("CSV", "title/artist sutunlari bulunamadi.")
  self.invalidate_results()
  self.rows=[((x.get(aa) or "").strip(),(x.get(tt) or "").strip()) for x in rr if (x.get(tt) or "").strip()];self.st.set(str(len(self.rows))+" satir yuklendi")
 def playlist(self):
  i=self.cb.current()
  if i<0 or i>=len(self.pl):raise RuntimeError("Playlist sec.")
  return self.pl[i]
 def scan(self):
  if self.busy:return
  if not self.tok:return messagebox.showwarning("Spotify","Once Spotify'a baglan.")
  if not self.rows:return messagebox.showwarning("Liste","Once bir liste yukle.")
  try:p=self.playlist()
  except RuntimeError as e:return messagebox.showwarning("Playlist",str(e))
  rows=list(self.rows)
  self.invalidate_results();self.scan_cancel.clear();self.scanning=True;self.cancel_button.configure(state="normal")
  generation=self.scan_generation
  self.bg(lambda:self._scan(p,rows,generation))
 def _scan(self,p,rows,generation=None):
  if generation is None:generation=self.scan_generation
  out=[];error=None
  try:
   self._scan_rows(p,rows,out,generation)
  except Exception as exc:error=str(exc)
  cancelled=self.scan_cancel.is_set()
  def show():
   self.scanning=False;self.cancel_button.configure(state="disabled")
   if generation!=self.scan_generation:return
   self.scan_playlist_id=p["id"];self.all_display_rows=list(out);self.apply_filter();self.update_cards()
   self.st.set(("Tarama hatayla durdu" if error else "Tarama iptal edildi" if cancelled else "Tarama tamamlandi")+" | %s/%s"%(len(out),len(rows)))
   if error:messagebox.showerror("Tarama",error+"\nTamamlanan sonuclar korundu.")
  self.post(show)
 def _scan_rows(self,p,rows,out,generation):
  exist=set();url=API+"/playlists/"+p["id"]+"/items?limit=50"
  while url:
   if self.scan_cancel.is_set():return
   d=api(url,self.tok)
   for x in d.get("items",[]):
    y=x.get("item") or x.get("track") or {}
    if y.get("uri"):exist.add(y["uri"])
   url=d.get("next")
  for n,(ar,ti) in enumerate(rows,1):
   if self.scan_cancel.is_set():return
   self.post(lambda n=n:self.st.set("Araniyor %s/%s"%(n,len(rows))) if generation==self.scan_generation and not self.scan_cancel.is_set() else None)
   cand=search_candidates(ar,ti,self.tok,self.scan_cancel)
   out.append(matching_row(ar,ti,cand,exist))
 def toggle(self,e):
  i=self.tv.identify_row(e.y)
  if not i:return
  v=list(self.tv.item(i,"values"))
  if v[6] in ("Zaten var","Bulunamadi","Mukerrer"):return
  v[0]="" if v[0]=="OK" else "OK";self.tv.item(i,values=v)
  self.save_visible_rows()
 def row_color(self,status):
  return {"Guclu eslesme":"good","Kontrol et":"check","Bulunamadi":"missing","Zaten var":"exists","Manuel secildi":"manual","Mukerrer":"check"}.get(status,"")
 def save_visible_rows(self):
  for i in self.tv.get_children():
   idx=int(i);old=self.all_display_rows[idx]
   uri=next((x for x in self.tv.item(i,"tags") if str(x).startswith("spotify:track:")),old[7])
   self.all_display_rows[idx]=tuple(self.tv.item(i,"values"))+(uri,)
 def render_rows(self,rows):
  for i in self.tv.get_children():self.tv.delete(i)
  for idx,z in rows:
   tag_uri=z[7] if len(z)>7 else ""
   color=self.row_color(z[6] if len(z)>6 else "")
   tags=tuple(x for x in (tag_uri,color) if x)
   self.tv.insert("","end",iid=str(idx),values=z[:7],tags=tags)
 def apply_filter(self):
  if not hasattr(self,"all_display_rows"):return
  q=norm(self.filter_var.get());sf=self.status_filter.get()
  rows=[]
  for idx,z in enumerate(self.all_display_rows):
   blob=norm(" ".join(str(x) for x in z[1:5]))
   if q and q not in blob:continue
   if sf!="Tumu" and z[6]!=sf:continue
   rows.append((idx,z))
  self.render_rows(rows)
 def playlist_items(self,p):
  items=[];url=API+"/playlists/"+p["id"]+"/items?limit=50"
  while url:
   d=api(url,self.tok)
   for x in d.get("items",[]):
    y=x.get("item") or x.get("track") or {}
    if y and y.get("type","track")=="track":items.append(y)
   url=d.get("next")
  self.current_items=items
  return items
 def export_playlist(self):
  if not self.tok:return messagebox.showwarning("Spotify","Once baglan.")
  try:playlist=self.playlist()
  except RuntimeError as e:return messagebox.showwarning("Playlist",str(e))
  p=filedialog.asksaveasfilename(defaultextension=".csv",filetypes=[("CSV","*.csv")],initialfile="spotify_playlist_export.csv")
  if not p:return
  def go():
   items=self.playlist_items(playlist)
   with open(p,"w",encoding="utf-8-sig",newline="") as f:
    w=csv.writer(f);w.writerow(["title","artist","spotify_uri","spotify_url"])
    for t in items:
     ar=", ".join(a.get("name","") for a in t.get("artists",[]));w.writerow([t.get("name",""),ar,t.get("uri",""),(t.get("external_urls") or {}).get("spotify","")])
   self.post(lambda:messagebox.showinfo("CSV",str(len(items))+" parca CSV'ye aktarildi."))
  self.bg(go)
 def find_duplicates(self):
  if not self.tok:return messagebox.showwarning("Spotify","Once baglan.")
  try:p=self.playlist()
  except RuntimeError as e:return messagebox.showwarning("Playlist",str(e))
  def go():
   items=self.playlist_items(p);seen={};dups=[]
   for t in items:
    key=t.get("uri") or (norm(t.get("name","")),norm(", ".join(a.get("name","") for a in t.get("artists",[]))))
    if key in seen:dups.append(t)
    else:seen[key]=t
   def show():
    self.invalidate_results()
    self.all_display_rows=[("","","",", ".join(a.get("name","") for a in t.get("artists",[])),t.get("name",""),"100","Mukerrer",t.get("uri","")) for t in dups]
    self.status_filter.set("Tumu");self.filter_var.set("");self.apply_filter()
    self.st.set("Toplam %s | Benzersiz %s | Mukerrer %s"%(len(items),len(seen),len(dups)))
    messagebox.showinfo("Mukerrer tarama",str(len(dups))+" tekrar bulundu. Mukerrer kayitlar bilgi amaciyla listelendi; otomatik silme uygulanmaz.")
   self.post(show)
  self.bg(go)
 def alternatives(self):
  if not self.tok:return messagebox.showwarning("Spotify","Once baglan.")
  sel=self.tv.selection()
  if not sel:return messagebox.showinfo("Alternatif","Once bir satir sec.")
  v=self.tv.item(sel[0],"values")
  ar=v[1];ti=v[2]
  generation=self.scan_generation;original=tuple(self.all_display_rows[int(sel[0])])
  if not ar and not ti:return
  def go():
   d=api(API+"/search?"+urllib.parse.urlencode({"q":ti+" "+ar,"type":"track","limit":10}),self.tok)
   cand=d.get("tracks",{}).get("items",[])
   def show():
    w=tk.Toplevel(self.r);w.title("Spotify Alternatifleri");w.geometry("760x420")
    tv=ttk.Treeview(w,columns=("a","t","u"),show="headings");tv.heading("a",text="Sanatci");tv.heading("t",text="Sarki");tv.heading("u",text="URI");tv.column("a",width=200);tv.column("t",width=300);tv.column("u",width=220);tv.pack(fill="both",expand=True,padx=10,pady=10)
    for t in cand:tv.insert("","end",values=(", ".join(a["name"] for a in t.get("artists",[])),t.get("name",""),t.get("uri","")))
    def choose():
     if self.busy or generation!=self.scan_generation:return messagebox.showwarning("Alternatif","Liste degisti veya islem suruyor; satiri yeniden sec.",parent=w)
     z=tv.selection()
     if not z:return
     a,t,u=tv.item(z[0],"values");
     if not self.tv.exists(sel[0]) or tuple(self.all_display_rows[int(sel[0])])!=original:return messagebox.showwarning("Alternatif","Liste degisti; satiri yeniden sec.",parent=w)
     vals=list(self.tv.item(sel[0],"values"));vals[0]="OK";vals[3]=a;vals[4]=t;vals[5]="Manuel";vals[6]="Manuel secildi";self.tv.item(sel[0],values=vals,tags=(u,"manual"));self.save_visible_rows();w.destroy()
    ttk.Button(w,text="Bu Kaydi Sec",command=choose).pack(pady=(0,10))
   self.post(show)
  self.bg(go)
 def open_spotify(self):
  sel=self.tv.selection()
  if not sel:return
  tags=self.tv.item(sel[0],"tags")
  uri=next((x for x in tags if str(x).startswith("spotify:track:")),None)
  if uri:webbrowser.open("https://open.spotify.com/track/"+uri.split(":")[-1])
 def undo_last(self):
  if self.busy:return
  if not self.last_added:return messagebox.showinfo("Geri Al","Bu oturumda geri alinacak ekleme yok.")
  pid=self.last_playlist_id;uris=list(self.last_added)
  if not messagebox.askyesno("Geri Al",str(len(self.last_added))+" son eklenen parca playlistten cikarilsin mi?"):return
  def go():
   for i in range(0,len(uris),100):
    api(API+"/playlists/"+pid+"/items",self.tok,"DELETE",{"items":[{"uri":u} for u in uris[i:i+100]]})
   n=len(self.last_added);self.last_added=[]
   def show():
    if self.scan_playlist_id==pid:self.invalidate_results();self.st.set("Geri alindi. Yeniden Karsilastir'a basin.")
    messagebox.showinfo("Geri Al",str(n)+" parca geri alindi.")
   self.post(show)
  self.bg(go)
 def remove_duplicates(self):
  pass
 def add(self):
  if self.busy:return
  if not self.tok:return messagebox.showwarning("Spotify","Once baglan.")
  try:p=self.playlist()
  except RuntimeError as e:return messagebox.showwarning("Playlist",str(e))
  if self.scan_playlist_id!=p["id"]:return messagebox.showwarning("Playlist","Bu playlist icin yeniden Karsilastir'a basin.")
  u=[]
  for i in self.tv.get_children():
   v=self.tv.item(i,"values");tag=self.tv.item(i,"tags")
   uri=next((x for x in tag if str(x).startswith("spotify:track:")),None)
   if v and v[0]=="OK" and v[6]!="Mukerrer" and uri:u.append(uri) if uri not in u else None
  if not u:return messagebox.showinfo("Bilgi","Eklenecek parca secilmedi.")
  if not messagebox.askyesno("Onay",p["name"]+" listesine gorunen secimlerden "+str(len(u))+" parca eklensin mi?"):return
  self.bg(lambda:self._add(p["id"],u))
 def _add(self,pid,u):
  existing={t.get("uri") for t in self.playlist_items({"id":pid})}
  pending=list(dict.fromkeys(uri for uri in u if uri not in existing))
  self.post(lambda:self.mark_existing(pid,existing))
  if not pending:
   self.post(lambda:messagebox.showinfo("Bilgi","Secilen parcalar zaten playlist'te. Yeni ekleme yapilmadi."));return
  self.last_added=[];self.last_playlist_id=pid
  for i in range(0,len(pending),100):
   batch=pending[i:i+100];api(API+"/playlists/"+pid+"/items",self.tok,"POST",{"uris":batch});self.last_added.extend(batch)
   self.post(lambda batch=tuple(batch):self.mark_existing(pid,set(batch)))
  self.post(lambda:messagebox.showinfo("Tamam","%s parca eklendi, %s mevcut parca atlandi."%(len(pending),len(u)-len(pending))))
 def mark_existing(self,pid,uris):
  if self.scan_playlist_id!=pid:return
  self.all_display_rows=[("",)+z[1:6]+("Zaten var",z[7]) if z[7] in uris else z for z in self.all_display_rows]
  self.apply_filter();self.update_cards()
if __name__ == "__main__":
 r=tk.Tk();App(r);r.mainloop()
