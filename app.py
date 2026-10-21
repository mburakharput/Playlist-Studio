"""Spotify Playlist Manager 4.0 — desktop workspace."""
import base64
import json
import os
import queue
import threading
import uuid
import webbrowser
from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, simpledialog

from storage import Store, TokenVault
from spotify import Spotify, Control, Cancelled, DEFAULT_CLIENT
from library import Library, CATEGORIES, artists, unique, compare, duplicate_report, filter_rule, parse_text, read_table, table_rows, write_table
from ui import theme, Actions, Hero, Collection, BG, SURFACE, CARD, TEXT, MUTED, ACCENT

VERSION='4.1.0'


class App:
    def __init__(self, root, data_dir=None):
        self.root=root
        self.data_dir=Path(data_dir or Path(os.environ.get('LOCALAPPDATA',str(Path.home())))/'SpotifyPlaylistManager')
        self.data_dir.mkdir(parents=True,exist_ok=True)
        self.settings_path=self.data_dir/'settings.json'
        try:self.settings=json.loads(self.settings_path.read_text(encoding='utf-8'))
        except (OSError,ValueError):self.settings={}
        self.store=Store(self.data_dir/'library.sqlite3')
        self.store.account=self.settings.get('last_account','offline')
        self.api=Spotify(TokenVault(self.data_dir/'session.dpapi'),self.settings.get('client_id',DEFAULT_CLIENT))
        self.lib=Library(self.api,self.store)
        self.events=queue.Queue();self.jobs=queue.Queue();self.active=False;self.closed=False
        self.playlists=[];self.loaded_tracks=[];self.loaded_pid=None;self.results=[];self.workspace=None
        self.catalog={};self.visible_results=[];self.track_view=[];self.history_ids=[];self.backup_ids=[]
        root.title('Playlist Studio · Spotify Manager 4.1');root.geometry('1440x900');root.minsize(1280,780)
        root.report_callback_exception=lambda kind,error,tb:messagebox.showerror('Hata',str(error))
        self.style=theme(root)
        shell=ttk.Frame(root,style='Shell.TFrame');shell.pack(fill='both',expand=True)
        sidebar=tk.Frame(shell,bg=BG,width=218);sidebar.pack(side='left',fill='y');sidebar.pack_propagate(False)
        tk.Label(sidebar,text='◉  playlist',bg=BG,fg=TEXT,font=('Segoe UI',23,'bold'),anchor='w').pack(fill='x',padx=21,pady=(27,0))
        tk.Label(sidebar,text='S T U D I O',bg=BG,fg=ACCENT,font=('Segoe UI',9,'bold'),anchor='w').pack(fill='x',padx=55,pady=(0,28))
        tk.Label(sidebar,text='ÇALIŞMA ALANI',bg=BG,fg=MUTED,font=('Segoe UI',8,'bold'),anchor='w').pack(fill='x',padx=24,pady=(0,8))
        self.navigation={}
        content=ttk.Frame(shell);content.pack(side='left',fill='both',expand=True,padx=(0,12),pady=12)
        top=ttk.Frame(content,padding=(24,16));top.pack(fill='x')
        self.page_title=tk.StringVar(value='Ana Sayfa');ttk.Label(top,textvariable=self.page_title,style='Title.TLabel').pack(side='left')
        self.account_text=tk.StringVar(value='●  Çevrimdışı çalışma')
        ttk.Label(top,textvariable=self.account_text,style='Muted.TLabel').pack(side='right',padx=15)
        self.connect_button=ttk.Button(top,text='Spotify’a bağlan',style='Primary.TButton',command=lambda:self.safe(self.connect));self.connect_button.pack(side='right')
        self.status=tk.StringVar(value='Hazır · Kayıtlı çalışmaların seni bekliyor.')
        bottom=ttk.Frame(root,style='Shell.TFrame',padding=(22,9));bottom.pack(fill='x',side='bottom',before=shell)
        self.status_label=ttk.Label(bottom,textvariable=self.status,style='Muted.TLabel');self.status_label.pack(side='left',fill='x',expand=True)
        self.buttons(bottom,[('↻  Yenile',self.refresh),('Ⅱ / ▶',self.pause),('İptal',self.cancel)])
        self.notebook=ttk.Notebook(content);self.notebook.pack(fill='both',expand=True,padx=20,pady=(0,14))
        self.tabs={}
        for title in ('Ana Sayfa','Playlist’ler','İçe Aktar','Karşılaştır','Hareketli / Slow','Geçmiş ve Yedek','Kurallar','Ayarlar'):
            frame=ttk.Frame(self.notebook,padding=12);self.notebook.add(frame,text=title);self.tabs[title]=frame
        icons=['⌂','≡','↓','⇄','♫','◷','⚙','⋯']
        for icon,title in zip(icons,self.tabs):
            button=ttk.Button(sidebar,text=icon+'   '+title,style='Nav.TButton',command=lambda title=title:self.notebook.select(self.tabs[title]))
            button.pack(fill='x',padx=10,pady=2);self.navigation[title]=button
        tk.Label(sidebar,text='KENDİ RİTMİNİ BUL',bg=BG,fg=MUTED,font=('Segoe UI',8,'bold'),anchor='w').pack(side='bottom',fill='x',padx=24,pady=(0,8))
        tk.Label(sidebar,text='Playlist Studio  /  4.1',bg=BG,fg='#51645c',font=('Segoe UI',9),anchor='w').pack(side='bottom',fill='x',padx=24,pady=(0,12))
        self.notebook.bind('<<NotebookTabChanged>>',self.navigation_changed)
        self.build_home();self.build_playlists();self.build_import();self.build_compare();self.build_categories();self.build_history();self.build_rules();self.build_settings()
        self.set_playlists(self.store.get('catalog','playlists',[]));self.refresh_local()
        root.bind('<Control-s>',lambda e:self.safe(self.save_workspace))
        root.bind('<Control-o>',lambda e:self.safe(self.import_file))
        root.protocol('WM_DELETE_WINDOW',self.close)
        self.worker_thread=threading.Thread(target=self.worker,daemon=True);self.worker_thread.start();self.drain_after=root.after(80,self.drain)

    def safe(self, function):
        try:return function()
        except Exception as exc:messagebox.showerror('İşlem',str(exc))

    def buttons(self, parent, items):
        flow=Actions(parent,items,self.safe);flow.pack(side='left',fill='x',expand=True,pady=4,padx=(0,5))
        return flow

    def navigation_changed(self,event=None):
        current=self.notebook.select()
        for title,frame in self.tabs.items():
            selected=str(frame)==current
            self.navigation[title].configure(style='Active.Nav.TButton' if selected else 'Nav.TButton')
            if selected:self.page_title.set(title)

    def tree(self,parent,columns):
        frame=ttk.Frame(parent);frame.pack(fill='both',expand=True,pady=6)
        tree=ttk.Treeview(frame,columns=[c[0] for c in columns],show='headings',selectmode='extended',height=4)
        tree.tag_configure('even',background='#13181c');tree.tag_configure('odd',background='#171e22')
        tree.tag_configure('slow',foreground='#cdb9ef');tree.tag_configure('moving',foreground=ACCENT)
        tree.tag_configure('missing',foreground='#efb7a1')
        for name,title,width in columns:tree.heading(name,text=title);tree.column(name,width=width,minwidth=70)
        vs=ttk.Scrollbar(frame,orient='vertical',command=tree.yview);hs=ttk.Scrollbar(frame,orient='horizontal',command=tree.xview)
        tree.configure(yscrollcommand=vs.set,xscrollcommand=hs.set)
        tree.grid(row=0,column=0,sticky='nsew');vs.grid(row=0,column=1,sticky='ns');hs.grid(row=1,column=0,sticky='ew')
        frame.rowconfigure(0,weight=1);frame.columnconfigure(0,weight=1)
        tree.bind('<Control-a>',lambda e:(tree.selection_set(tree.get_children()),'break')[-1])
        return tree

    def fill(self, tree, rows):
        tree.delete(*tree.get_children())
        for i,row in enumerate(rows):
            tags=['odd' if i%2 else 'even']
            if 'Slow' in row:tags.append('slow')
            elif 'Hareketli' in row:tags.append('moving')
            if 'Bulunamadı' in row:tags.append('missing')
            tree.insert('','end',iid=str(i),values=row,tags=tags)

    def post(self, fn):self.events.put(fn)

    def drain(self):
        if self.closed:return
        try:
            while True:self.safe(self.events.get_nowait())
        except queue.Empty:pass
        self.drain_after=self.root.after(80,self.drain)

    def submit(self, title, fn, done=lambda result:None, connected=True):
        if connected and not self.api.user_id:raise ValueError('Önce Spotify’a bağlanın veya Ayarlar’dan kayıtlı oturumu açın.')
        self.jobs.put((title,fn,done,self.store.account))
        self.status.set('%s · Kuyruktaki iş: %s'%(title,self.jobs.qsize()))

    def worker(self):
        while True:
            job=self.jobs.get()
            if job is None:self.jobs.task_done();return
            title,fn,done,account=job
            if self.closed:return
            self.active=True;self.api.control=Control()
            self.post(lambda title=title:self.status.set('Çalışıyor: '+title))
            try:
                if account!=self.store.account:raise ValueError('Hesap değişti. İşi yeni hesapta yeniden başlatın.')
                value=fn()
                self.post(lambda value=value,done=done:done(value))
                self.post(lambda title=title:self.status.set('Tamamlandı: '+title))
            except Cancelled:
                self.post(lambda:self.status.set('İptal edildi. Tamamlanan adımlar kaydedildi.'))
            except Exception as exc:
                self.post(lambda error=str(exc):messagebox.showerror('İşlem durdu',error))
                self.post(lambda:self.status.set('İşlem durdu. Çalışmalar ve geçmiş korundu.'))
            finally:
                self.active=False;self.jobs.task_done();self.post(self.refresh_local)

    def pause(self):
        if self.active:
            paused=self.api.control.paused
            if paused.is_set():paused.clear();self.status.set('Devam ediyor…')
            else:paused.set();self.status.set('Duraklatıldı. Devam eden istek tamamlanınca bekleyecek.')

    def cancel(self):
        self.api.control.cancelled.set();self.api.control.paused.clear()
        while True:
            try:self.jobs.get_nowait();self.jobs.task_done()
            except queue.Empty:break
        self.status.set('İptal istendi; devam eden istek tamamlanacak. Bekleyen işler kaldırıldı.')

    def write_settings(self):
        p=self.settings_path.with_suffix('.tmp');p.write_text(json.dumps(self.settings,ensure_ascii=False),encoding='utf-8');p.replace(self.settings_path)

    def connect(self, saved=False):
        if self.active or not self.jobs.empty():raise ValueError('Hesap değiştirmeden önce işlemleri tamamlayın.')
        def done(profile):
            self.store.account=profile['id'];self.settings['last_account']=profile['id'];self.write_settings()
            self.account_text.set('Bağlı: '+profile.get('display_name',profile['id']))
            self.connect_button.configure(text='✓ Bağlı',state='disabled')
            self.playlists=[];self.loaded_tracks=[];self.loaded_pid=None;self.workspace=None;self.results=[];self.render_tracks();self.render_results()
            self.refresh_local();self.refresh()
        self.submit('Spotify bağlantısı',self.api.profile if saved else self.api.login,done,False)

    def refresh(self):
        self.submit('Playlist’ler okunuyor',self.api.playlists,self.set_playlists)

    def set_playlists(self, playlists):
        self.playlists=playlists
        self.store.put('catalog','playlists',playlists)
        self.render_playlists()
        values=[p['name']+' ['+p['id']+']' for p in playlists]
        for box in (self.import_target,self.transfer_target):box.configure(values=values)
        for box in (self.compare_sources,self.rule_sources):
            box.delete(0,'end')
            for text in values:box.insert('end',text)

    def selected_playlist(self):
        selected=self.playlist_tree.selection()
        if not selected:raise ValueError('Önce bir playlist seçin.')
        return self.playlist_view[int(selected[0])]

    def combo_playlist(self, box):
        i=box.current()
        if i<0 or i>=len(self.playlists):raise ValueError('Hedef playlist seçin.')
        return self.playlists[i]

    def build_home(self):
        f=self.tabs['Ana Sayfa']
        Hero(f,lambda:self.notebook.select(self.tabs['Playlist’ler'])).pack(fill='x',pady=(0,20))
        stats=ttk.Frame(f);stats.pack(fill='x',pady=(0,18));self.stat_vars={}
        for title,key in [('Playlist','playlists'),('Kayıtlı çalışma','workspace'),('Etiketli parça','label'),('Güvenli yedek','backup')]:
            card=ttk.Frame(stats,style='Card.TFrame',padding=16);card.pack(side='left',fill='x',expand=True,padx=(0,9))
            var=tk.StringVar(value='0');self.stat_vars[key]=var
            ttk.Label(card,textvariable=var,style='Number.TLabel').pack(anchor='w')
            ttk.Label(card,text=title,style='Card.TLabel').pack(anchor='w',pady=(3,0))
        ttk.Label(f,text='Sana ait bir düzen',font=('Segoe UI',17,'bold')).pack(anchor='w',pady=(0,10))
        collections=ttk.Frame(f);collections.pack(fill='x');self.collection_cards=[]
        for title,subtitle,color,kind,target in [('Hareketli / Slow','Her parça doğru listede.','#315c42','wave','Hareketli / Slow'),('Listelerini birleştir','Tekrarsız, sana özel akış.','#483956','moon','Karşılaştır'),('Yeni bir başlangıç','Bir liste yükle, keşfet.','#2d4b5c','list','İçe Aktar')]:
            card=Collection(collections,title,subtitle,color,kind,lambda target=target:self.notebook.select(self.tabs[target]));card.pack(side='left',fill='x',expand=True,padx=(0,9));self.collection_cards.append(card)
        self.summary=tk.StringVar();ttk.Label(f,textvariable=self.summary,style='Muted.TLabel',wraplength=900).pack(anchor='w',pady=(20,4))
        ttk.Label(f,text='Değişikliklerden önce yedeklenir. Müziğin ve kararların sende kalır.',style='Muted.TLabel').pack(anchor='w',pady=4)

    def build_playlists(self):
        f=self.tabs['Playlist’ler'];bar=ttk.Frame(f);bar.pack(fill='x')
        self.playlist_filter=tk.StringVar();ttk.Entry(bar,textvariable=self.playlist_filter,width=28).pack(side='left',padx=4)
        self.playlist_filter.trace_add('write',lambda *a:self.render_playlists())
        self.buttons(bar,[('Yeni liste',self.create_playlist),('Ad / Açıklama',self.edit_playlist),('Kapak yükle',self.cover),('Kopyala',self.copy_playlist),('Yedekle',self.backup_selected)])
        self.playlist_tree=self.tree(f,[('name','Playlist',330),('category','Beklenen kategori',130),('folder','Klasör',150),('note','Not',300)])
        self.playlist_tree.bind('<Double-1>',lambda e:self.safe(self.load_selected))
        bar=ttk.Frame(f);bar.pack(fill='x')
        self.buttons(bar,[('Parçaları aç',self.load_selected),('Yerel not / klasör',self.playlist_note),('Dışa aktar',lambda:self.export_tracks(self.loaded_tracks)),('Spotify’da aç',self.open_playlist)])
        self.track_filter=tk.StringVar();ttk.Entry(bar,textvariable=self.track_filter,width=28).pack(side='left',padx=5)
        self.track_filter.trace_add('write',lambda *a:self.render_tracks())
        self.track_tree=self.tree(f,[('name','Şarkı',280),('artist','Sanatçı',230),('album','Albüm',220),('duration','Süre',90),('category','Kategori',110),('tags','Etiketler',180),('availability','Erişim',130)])
        self.track_tree.bind('<Double-1>',lambda e:self.safe(self.open_track))

    def render_playlists(self):
        if not hasattr(self,'playlist_tree'):return
        q=self.playlist_filter.get().casefold()
        self.playlist_view=[];rows=[]
        for p in self.playlists:
            meta=self.store.get('playlist-meta',p['id'],{})
            values=(p['name'],meta.get('category','Belirsiz'),meta.get('folder',''),meta.get('note',''))
            if q and q not in ' '.join(values).casefold():continue
            self.playlist_view.append(p);rows.append(values)
        self.fill(self.playlist_tree,rows)

    def load_selected(self):
        p=self.selected_playlist()
        def done(tracks):
            self.loaded_tracks=tracks;self.loaded_pid=p['id'];self.catalog.update({t['uri']:t for t in unique(tracks)})
            self.store.put('tracks',p['id'],tracks);self.render_tracks();self.render_categories()
            self.status.set('%s · %s parça'%(p['name'],len(tracks)))
        def run():
            from library import track_from_entry
            return [t if t else {'name':'Erişilemeyen kayıt','uri':'','unavailable':True} for e in self.api.entries(p['id']) if (t:=track_from_entry(e)).get('type','track')=='track']
        self.submit(p['name']+' okunuyor',run,done)

    def render_tracks(self):
        q=self.track_filter.get().casefold();self.track_view=[];rows=[]
        for t in self.loaded_tracks:
            label=self.lib.label(t.get('uri',''))
            availability='Yerel kayıt' if t.get('is_local') else 'Erişilemiyor' if t.get('unavailable') or t.get('is_playable') is False else 'Spotify kaydı'
            values=(t.get('name',''),artists(t),(t.get('album') or {}).get('name',''),self.duration(t),label['category'],label.get('tags',''),availability)
            if q and q not in ' '.join(values).casefold():continue
            self.track_view.append(t);rows.append(values)
        self.fill(self.track_tree,rows)

    @staticmethod
    def duration(t):
        seconds=(t.get('duration_ms') or 0)//1000
        return '%s:%02d'%(seconds//60,seconds%60)

    def open_track(self):
        selection=self.track_tree.selection()
        if selection:webbrowser.open('https://open.spotify.com/track/'+self.track_view[int(selection[0])]['uri'].split(':')[-1])

    def open_playlist(self):webbrowser.open('https://open.spotify.com/playlist/'+self.selected_playlist()['id'])

    def create_playlist(self):
        name=simpledialog.askstring('Yeni playlist','Playlist adı:')
        if name:self.submit('Yeni özel playlist',lambda:self.api.create(name),lambda p:self.refresh())

    def edit_playlist(self):
        p=self.selected_playlist();name=simpledialog.askstring('Playlist','Yeni ad:',initialvalue=p['name'])
        if name is None:return
        description=simpledialog.askstring('Açıklama','Açıklama:',initialvalue=p.get('description',''))
        if description is None:return
        self.submit('Playlist düzenle',lambda:self.api.request('/playlists/'+p['id'],'PUT',{'name':name,'description':description}),lambda _:self.refresh())

    def cover(self):
        p=self.selected_playlist();path=filedialog.askopenfilename(filetypes=[('JPEG','*.jpg *.jpeg')])
        if not path:return
        content=base64.b64encode(Path(path).read_bytes())
        if len(content)>256*1024:raise ValueError('Kapak base64 biçiminde 256 KB altında olmalı.')
        if not messagebox.askyesno('Kapak',p['name']+' kapağı değiştirilsin mi?'):return
        self.submit('Kapak yükle',lambda:self.api.request('/playlists/'+p['id']+'/images','PUT',content,raw=True))

    def copy_playlist(self):
        p=self.selected_playlist();name=simpledialog.askstring('Kopya','Yeni liste adı:',initialvalue=p['name']+' — Kopya')
        if not name:return
        def run():
            backup=self.lib.snapshot(p['id']);return self.lib.restore(backup['id'],name)
        self.submit('Playlist kopyala',run,lambda _:self.refresh())

    def playlist_note(self):
        p=self.selected_playlist();meta=self.store.get('playlist-meta',p['id'],{})
        w=tk.Toplevel(self.root);w.title('Yerel playlist tercihleri')
        vars={}
        for key,title in [('folder','Klasör'),('note','Not'),('category','Beklenen kategori')]:
            ttk.Label(w,text=title).pack(anchor='w',padx=12,pady=4);v=tk.StringVar(value=meta.get(key,'Belirsiz' if key=='category' else ''));vars[key]=v
            widget=ttk.Combobox(w,textvariable=v,values=CATEGORIES,state='readonly') if key=='category' else ttk.Entry(w,textvariable=v,width=60)
            widget.pack(fill='x',padx=12)
        def save():
            self.store.put('playlist-meta',p['id'],{k:v.get() for k,v in vars.items()});self.render_playlists();self.render_categories();w.destroy()
        ttk.Button(w,text='Kaydet',command=lambda:self.safe(save)).pack(pady=12)

    def build_import(self):
        f=self.tabs['İçe Aktar'];bar=ttk.Frame(f);bar.pack(fill='x')
        self.buttons(bar,[('Dosya aç',self.import_file),('Metin yapıştır',self.paste_text),('Çalışmayı kaydet',self.save_workspace),('Kayıtlı çalışmayı aç',self.open_workspace)])
        self.import_target=ttk.Combobox(f,state='readonly',width=85);self.import_target.pack(anchor='w',pady=6)
        bar=ttk.Frame(f);bar.pack(fill='x')
        self.buttons(bar,[('Karşılaştır / Devam et',self.scan_workspace),('Görünenleri seç',lambda:self.select_results(True)),('Seçimleri kaldır',lambda:self.select_results(False)),('Alternatifler',self.alternatives),('Seçilenleri ekle',self.add_results),('Sonuçları aktar',self.export_results)])
        filters=ttk.Frame(f);filters.pack(fill='x',pady=5);ttk.Label(filters,text='Sonuç filtresi:').pack(side='left')
        self.result_query=tk.StringVar();self.result_status=tk.StringVar(value='Tümü')
        ttk.Entry(filters,textvariable=self.result_query,width=28).pack(side='left',padx=5)
        combo=ttk.Combobox(filters,textvariable=self.result_status,state='readonly',width=18,values=['Tümü','Güçlü eşleşme','Kontrol et','Bulunamadı','Zaten var','Manuel seçildi']);combo.pack(side='left',padx=4)
        combo.bind('<<ComboboxSelected>>',lambda e:self.render_results());self.result_query.trace_add('write',lambda *a:self.render_results())
        self.result_summary=tk.StringVar(value='Bir dosya veya metin yükleyin.');ttk.Label(f,textvariable=self.result_summary).pack(anchor='w')
        self.result_tree=self.tree(f,[('selected','Ekle',70),('source','Aranan',210),('artist','Spotify sanatçı',180),('name','Spotify şarkı',220),('album','Albüm / süre',220),('status','Durum',140),('reason','Açıklama',350)])
        self.result_tree.bind('<Double-1>',lambda e:self.safe(self.toggle_result))

    def new_workspace(self, inputs):
        if self.active or not self.jobs.empty():raise ValueError('Yeni liste açmadan önce işlemleri tamamlayın.')
        self.workspace={'id':uuid.uuid4().hex,'name':'Yeni çalışma','inputs':inputs,'results':[],'playlist_id':None}
        self.results=self.workspace['results'];self.store.put('workspace',self.workspace['id'],self.workspace);self.render_results()
        self.notebook.select(self.tabs['İçe Aktar'])

    def import_file(self):
        path=filedialog.askopenfilename(filetypes=[('Liste','*.csv *.tsv *.txt *.xlsx')])
        if not path:return
        if Path(path).suffix.lower()=='.txt':
            inputs,bad=parse_text(Path(path).read_text(encoding='utf-8-sig'));self.accept_import(inputs,bad);return
        table=read_table(path)
        if not table:raise ValueError('Dosya boş.')
        w=tk.Toplevel(self.root);w.title('Sütun eşleme ve önizleme');w.geometry('720x450')
        headers=[str(v) or 'Sütun %s'%(i+1) for i,v in enumerate(table[0])];choices=['%s · %s'%(i+1,h) for i,h in enumerate(headers)]
        boxes=[]
        for title,aliases in [('Sanatçı',('artist','sanat','artist name')),('Şarkı',('title','track','sarki','şarkı')),('Spotify URI (isteğe bağlı)',('uri','spotify_uri'))]:
            ttk.Label(w,text=title).pack(anchor='w',padx=12);cb=ttk.Combobox(w,values=['Yok']+choices,state='readonly',width=60);cb.current(0)
            for i,h in enumerate(headers):
                if any(a in h.casefold() for a in aliases):cb.current(i+1);break
            cb.pack(padx=12,pady=5);boxes.append(cb)
        preview=tk.Text(w,height=8);preview.pack(fill='both',expand=True,padx=12);preview.insert('1.0','\n'.join(' | '.join(map(str,r)) for r in table[:6]));preview.configure(state='disabled')
        def use():
            columns=[b.current()-1 if b.current()>0 else None for b in boxes]
            inputs,bad=table_rows(table,*columns);self.accept_import(inputs,bad);w.destroy()
        ttk.Button(w,text='İçe aktar',command=lambda:self.safe(use)).pack(pady=10)

    def accept_import(self, inputs, bad):
        if not inputs:raise ValueError('Geçerli sanatçı/şarkı veya Spotify URI satırı yok.')
        if bad and not messagebox.askyesno('Hatalı satırlar','%s geçerli kayıt. Atlanacak satırlar: %s. Devam edilsin mi?'%(len(inputs),', '.join(map(str,bad[:30])))):return
        self.new_workspace(inputs)

    def paste_text(self):
        w=tk.Toplevel(self.root);w.title('Liste yapıştır');w.geometry('760x500')
        ttk.Label(w,text='Sanatçı - Şarkı satırları veya Spotify şarkı bağlantıları').pack(pady=8)
        text=tk.Text(w);text.pack(fill='both',expand=True,padx=10)
        def use():
            self.accept_import(*parse_text(text.get('1.0','end')));w.destroy()
        ttk.Button(w,text='Listeyi al',command=lambda:self.safe(use)).pack(pady=10)

    def save_workspace(self):
        if self.active:raise ValueError('İşlem tamamlanınca çalışmayı adlandırabilirsiniz; tarama otomatik kaydediliyor.')
        if not self.workspace:raise ValueError('Önce bir çalışma açın.')
        name=simpledialog.askstring('Çalışma','Çalışmanın adı:',initialvalue=self.workspace['name'])
        if name:self.workspace['name']=name;self.store.put('workspace',self.workspace['id'],self.workspace);self.refresh_local()

    def choose_record(self, kind, title, callback):
        records=self.store.list(kind)
        if not records:raise ValueError('Kayıt yok.')
        w=tk.Toplevel(self.root);w.title(title);w.geometry('700x380')
        tree=self.tree(w,[('name','Kayıt',420),('date','Tarih (UTC)',220)])
        self.fill(tree,[(v.get('name') or v.get('playlist',{}).get('name') or k,d[:19]) for k,v,d in records])
        def choose():
            s=tree.selection()
            if s:callback(records[int(s[0])][1]);w.destroy()
        ttk.Button(w,text='Aç',command=lambda:self.safe(choose)).pack(pady=10)

    def open_workspace(self):
        if self.active:raise ValueError('Önce devam eden işi tamamlayın.')
        def load(value):
            self.workspace=value;self.results=value['results'];self.render_results()
            i=next((i for i,p in enumerate(self.playlists) if p['id']==value.get('playlist_id')),None)
            if i is not None:self.import_target.current(i)
            else:self.import_target.set('')
        self.choose_record('workspace','Kayıtlı çalışmalar',load)

    def scan_workspace(self):
        if self.active or not self.jobs.empty():raise ValueError('Tarama öncesi devam eden işi tamamlayın.')
        if not self.workspace:raise ValueError('Liste yükleyin.')
        p=self.combo_playlist(self.import_target)
        if self.workspace.get('playlist_id')!=p['id']:
            self.workspace['results']=[];self.results=self.workspace['results'];self.workspace['playlist_id']=p['id']
        work=self.workspace
        def progress(n,total):self.post(lambda:self.status.set('Eşleştiriliyor: %s/%s'%(n,total)))
        self.submit('Eşleştirme',lambda:self.lib.scan(work,progress),lambda value:self.reload_current_workspace())

    def reload_current_workspace(self):
        if self.workspace:
            self.workspace=self.store.get('workspace',self.workspace['id'],self.workspace);self.results=self.workspace['results'];self.render_results()

    def render_results(self):
        q=self.result_query.get().casefold();status=self.result_status.get();self.visible_results=[];rows=[]
        for i,r in enumerate(self.results):
            t=r['track'];s=r['source'];text=s.get('artist','')+' — '+s.get('title','')
            values=('✓' if r.get('selected') else '',text,artists(t),t.get('name',''),(t.get('album') or {}).get('name','')+' '+self.duration(t),r['status'],r['reason'])
            if status!='Tümü' and status!=r['status']:continue
            if q and q not in ' '.join(values).casefold():continue
            self.visible_results.append(i);rows.append(values)
        self.fill(self.result_tree,rows)
        self.result_summary.set('Sonuç: %s · Seçili: %s · Görünen: %s'%(len(self.results),sum(bool(r.get('selected')) for r in self.results),len(rows)))

    def persist_results(self):
        if self.workspace:self.store.put('workspace',self.workspace['id'],self.workspace)
        self.render_results()

    def select_results(self, selected):
        if self.active:raise ValueError('İşlem tamamlanınca seçim yapın.')
        for i in self.visible_results:
            if self.results[i]['track'].get('uri') and self.results[i]['status']!='Zaten var':self.results[i]['selected']=selected
        self.persist_results()

    def toggle_result(self):
        if self.active:return
        selected=self.result_tree.selection()
        if not selected:return
        r=self.results[self.visible_results[int(selected[0])]]
        if r['track'].get('uri') and r['status']!='Zaten var':r['selected']=not r.get('selected');self.persist_results()

    def alternatives(self):
        if self.active:raise ValueError('Önce devam eden işi tamamlayın.')
        selection=self.result_tree.selection()
        if not selection:raise ValueError('Bir sonuç seçin.')
        index=self.visible_results[int(selection[0])];work_id=self.workspace['id'];source=dict(self.results[index]['source'])
        def show(candidates):
            w=tk.Toplevel(self.root);w.title('Alternatif kayıtlar');w.geometry('1000x460')
            tree=self.tree(w,[('name','Şarkı',260),('artist','Sanatçı',220),('album','Albüm',250),('duration','Süre',80)])
            self.fill(tree,[(t.get('name',''),artists(t),(t.get('album') or {}).get('name',''),self.duration(t)) for t in candidates])
            def choose():
                if self.active or not self.workspace or self.workspace['id']!=work_id:raise ValueError('Çalışma değişti veya işlem sürüyor.')
                s=tree.selection()
                if not s:return
                track=candidates[int(s[0])];r=self.results[index]
                if r['source']!=source:raise ValueError('Satır değişti.')
                r.update(track=track,score=100,status='Manuel seçildi',selected=True,reason='Sizin seçiminiz; sonraki taramalarda hatırlanır')
                self.lib.remember(source,track);self.persist_results();w.destroy()
            ttk.Button(w,text='Bu kaydı seç ve hatırla',command=lambda:self.safe(choose)).pack(pady=10)
        self.submit('Alternatifler',lambda:self.api.search(source['artist'],source['title']),show)

    def add_results(self):
        if not self.workspace:raise ValueError('Çalışma açın.')
        p=self.combo_playlist(self.import_target)
        if p['id']!=self.workspace.get('playlist_id'):raise ValueError('Hedef değişti. Önce yeniden karşılaştırın.')
        tracks=[r['track'] for r in self.results if r.get('selected')]
        if not tracks:raise ValueError('Seçili parça yok.')
        if not self.confirm_transfer(p,tracks):return
        work_id=self.workspace['id']
        def run():
            result=self.lib.add(p['id'],tracks)
            work=self.store.get('workspace',work_id);present={t['uri'] for t in tracks}
            for r in work['results']:
                if r['track'].get('uri') in present:r.update(status='Zaten var',selected=False)
            self.store.put('workspace',work_id,work);return result
        self.submit('Seçilenleri ekle',run,lambda _:self.reload_current_workspace())

    def export_tracks(self, tracks):
        if not tracks:raise ValueError('Dışa aktarılacak parça yok.')
        path=filedialog.asksaveasfilename(defaultextension='.csv',filetypes=[('CSV','*.csv'),('Excel','*.xlsx'),('TSV','*.tsv')])
        if path:write_table(path,['title','artist','album','duration_ms','spotify_uri','category','tags','note'],[(t.get('name',''),artists(t),(t.get('album') or {}).get('name',''),t.get('duration_ms',0),t.get('uri',''),self.lib.label(t.get('uri',''))['category'],self.lib.label(t.get('uri','')).get('tags',''),self.lib.label(t.get('uri','')).get('note','')) for t in tracks])

    def export_results(self):
        path=filedialog.asksaveasfilename(defaultextension='.csv',filetypes=[('CSV','*.csv'),('Excel','*.xlsx')])
        if path:write_table(path,['artist','title','spotify_artist','spotify_title','status','reason','spotify_uri'],[(r['source'].get('artist',''),r['source'].get('title',''),artists(r['track']),r['track'].get('name',''),r['status'],r['reason'],r['track'].get('uri','')) for r in self.results])

    def build_compare(self):
        f=self.tabs['Karşılaştır'];ttk.Label(f,text='En az iki kaynak liste seçin. Fark: ilk seçilen listede olup diğerlerinde olmayan parçalar.').pack(anchor='w')
        self.compare_sources=tk.Listbox(f,selectmode='extended',height=7,exportselection=False);self.compare_sources.pack(fill='x',pady=8)
        bar=ttk.Frame(f);bar.pack(fill='x');self.compare_mode=tk.StringVar(value='Birleşim')
        ttk.Combobox(bar,textvariable=self.compare_mode,values=['Birleşim','Ortak','Fark'],state='readonly',width=16).pack(side='left')
        self.buttons(bar,[('Hesapla',self.compare_lists),('Sonucu yeni liste yap',lambda:self.new_result_playlist(self.comparison_tracks)),('Dışa aktar',lambda:self.export_tracks(self.comparison_tracks))])
        self.comparison_tracks=[];self.comparison_tree=self.tree(f,[('name','Şarkı',350),('artist','Sanatçı',260),('album','Albüm',300)])

    def compare_lists(self):
        indices=self.compare_sources.curselection()
        if len(indices)<2:raise ValueError('En az iki liste seçin (Ctrl ile çoklu seçim).')
        ids=[self.playlists[i]['id'] for i in indices];mode=self.compare_mode.get()
        def done(tracks):
            self.comparison_tracks=tracks;self.fill(self.comparison_tree,[(t.get('name',''),artists(t),(t.get('album') or {}).get('name','')) for t in tracks])
        self.submit('Listeleri karşılaştır',lambda:compare([self.api.tracks(pid) for pid in ids],mode),done)

    def new_result_playlist(self, tracks):
        tracks=list(tracks)
        if not tracks:raise ValueError('Önce sonuç oluşturun.')
        name=simpledialog.askstring('Yeni playlist','%s benzersiz parça için yeni liste adı:'%len(unique(tracks)))
        if not name:return
        def run():
            target=self.api.create(name);self.lib.add(target['id'],tracks);return target
        self.submit('Sonuçtan playlist oluştur',run,lambda _:self.refresh())

    def build_categories(self):
        f=self.tabs['Hareketli / Slow'];ttk.Label(f,text='Playlist’ler sekmesinden parçaları açın. Etiketler sizin tercihinizdir; otomatik tempo tahmini yapılmaz.').pack(anchor='w')
        bar=ttk.Frame(f);bar.pack(fill='x');self.category=tk.StringVar(value='Hareketli')
        ttk.Combobox(bar,textvariable=self.category,values=CATEGORIES,state='readonly',width=15).pack(side='left')
        self.buttons(bar,[('Seçilenleri etiketle',self.label_selected),('Etiket / not',self.track_note),('Uyumsuzları göster',lambda:self.render_categories(True)),('Tümünü göster',self.render_categories),('Tekrarları incele',self.show_duplicates),('Etiketleri aktar',self.export_labels),('Etiket dosyası aç',self.import_labels)])
        self.category_summary=tk.StringVar();ttk.Label(f,textvariable=self.category_summary).pack(anchor='w',pady=6)
        self.category_tree=self.tree(f,[('name','Şarkı',300),('artist','Sanatçı',230),('category','Kategori',130),('tags','Etiketler',180),('note','Not',250)])
        bar=ttk.Frame(f);bar.pack(fill='x');self.transfer_target=ttk.Combobox(bar,state='readonly',width=58);self.transfer_target.pack(side='left',padx=4)
        self.buttons(bar,[('Seçilenleri kopyala',lambda:self.transfer(False)),('Seçilenleri taşı',lambda:self.transfer(True)),('Tekrarsız yeni liste',lambda:self.new_result_playlist(unique(self.loaded_tracks)))])

    def render_categories(self, conflicts=False):
        tracks=self.lib.conflicts(self.loaded_pid,self.loaded_tracks) if conflicts and self.loaded_pid else self.loaded_tracks
        self.category_view=list(tracks)
        self.fill(self.category_tree,[(t.get('name',''),artists(t),self.lib.label(t.get('uri',''))['category'],self.lib.label(t.get('uri','')).get('tags',''),self.lib.label(t.get('uri','')).get('note','')) for t in tracks])
        expected=self.lib.expected(self.loaded_pid) if self.loaded_pid else 'Belirsiz'
        name=next((p['name'] for p in self.playlists if p['id']==self.loaded_pid),'Seçilmedi')
        self.category_summary.set('Açık liste: %s · Beklenen: %s · Görünen parça: %s'%(name,expected,len(tracks)))

    def selected_category_tracks(self):
        tracks=[self.category_view[int(i)] for i in self.category_tree.selection()]
        if not tracks:raise ValueError('Önce parça seçin (Ctrl+A tümünü seçer).')
        return tracks

    def label_selected(self):
        for t in self.selected_category_tracks():
            uri=t.get('uri')
            if not uri:continue
            label=self.lib.label(uri);label['category']=self.category.get();self.store.put('label',uri,label)
        self.render_categories();self.render_tracks();self.refresh_local()

    def track_note(self):
        tracks=self.selected_category_tracks();label=self.lib.label(tracks[0]['uri'])
        tags=simpledialog.askstring('Etiketler','Virgülle ayırın:',initialvalue=label.get('tags',''))
        if tags is None:return
        note=simpledialog.askstring('Not','Seçili parçalara uygulanacak not:',initialvalue=label.get('note',''))
        if note is None:return
        for t in tracks:
            label=self.lib.label(t['uri']);label.update(tags=tags,note=note);self.store.put('label',t['uri'],label)
        self.render_categories();self.render_tracks()

    def export_labels(self):
        path=filedialog.asksaveasfilename(defaultextension='.json',filetypes=[('Etiket arşivi','*.json')])
        if path:Path(path).write_text(json.dumps({'schema':1,'labels':{key:value for key,value,date in self.store.list('label')}},ensure_ascii=False,indent=2),encoding='utf-8')

    def import_labels(self):
        from library import valid_uri
        path=filedialog.askopenfilename(filetypes=[('Etiket arşivi','*.json')])
        if not path:return
        value=json.loads(Path(path).read_text(encoding='utf-8'))
        if value.get('schema')!=1 or not isinstance(value.get('labels'),dict):raise ValueError('Geçersiz etiket arşivi.')
        labels=value['labels']
        if any(not valid_uri(uri) or not isinstance(v,dict) or v.get('category') not in CATEGORIES for uri,v in labels.items()):raise ValueError('Geçersiz kategori veya URI.')
        if not messagebox.askyesno('Etiketleri al','%s parça etiketi bu hesaba alınsın mı? Aynı URI için önceki etiket değişir.'%len(labels)):return
        for uri,v in labels.items():self.store.put('label',uri,{'category':v['category'],'tags':str(v.get('tags','')),'note':str(v.get('note',''))})
        self.render_categories();self.render_tracks();self.refresh_local()

    def confirm_transfer(self, target, tracks, move=False):
        conflicts=self.lib.conflicts(target['id'],tracks)
        if conflicts:raise ValueError('%s parça hedef kategorisiyle çelişiyor. Önce kategori seçimini düzeltin.'%len(conflicts))
        names='\n'.join(artists(t)+' — '+t.get('name','') for t in unique(tracks)[:10])
        warning='\nKaynak listedeki bu URI’lerin tüm kopyaları çıkarılacak; önce hedefe ekleme tamamlanır.' if move else ''
        unknown=sum(self.lib.label(t['uri'])['category']=='Belirsiz' for t in unique(tracks))
        return messagebox.askyesno('Değişiklik önizlemesi','Hedef: %s\n%s benzersiz parça · %s etiketsiz\n%s%s'%(target['name'],len(unique(tracks)),unknown,names,warning))

    def transfer(self, move):
        tracks=self.selected_category_tracks();target=self.combo_playlist(self.transfer_target);source=self.loaded_pid
        if not source:raise ValueError('Kaynak playlist açın.')
        if not self.confirm_transfer(target,tracks,move):return
        def done(result):
            if move:
                removed=set(result.get('removed',[]));self.loaded_tracks=[t for t in self.loaded_tracks if t.get('uri') not in removed]
                self.render_tracks();self.render_categories()
        self.submit('Parçaları taşı' if move else 'Parçaları kopyala',lambda:self.lib.transfer(source,target['id'],tracks,move),done)

    def show_duplicates(self):
        counts,versions=duplicate_report(self.loaded_tracks)
        repeat=sum(n-1 for n in counts.values() if n>1)
        lines=['%s aynı URI tekrarı; %s olası farklı baskı grubu.'%(repeat,len(versions))]
        for t in unique(self.loaded_tracks):
            if counts[t['uri']]>1:lines.append('%s × %s — %s'%(counts[t['uri']],artists(t),t.get('name','')))
        for group in versions.values():lines.append('Olası farklı baskı: '+' / '.join(t.get('name','') for t in group))
        w=tk.Toplevel(self.root);w.title('Temizlik önizlemesi');w.geometry('850x500');text=tk.Text(w,wrap='word');text.pack(fill='both',expand=True);text.insert('1.0','\n'.join(lines));text.configure(state='disabled')
        ttk.Button(w,text='Aynı URI tekrarları olmadan yeni liste oluştur',command=lambda:self.safe(lambda:self.new_result_playlist(unique(self.loaded_tracks)))).pack(pady=10)
        def clean():
            pid=self.loaded_pid
            if not pid:raise ValueError('Önce kaynak playlist açın.')
            if not messagebox.askyesno('Orijinal listede temizlik','Aynı Spotify kaydının ilk kopyası tutulacak, diğer kopyaları çıkarılacak. Önce yedek alınır. Liste yeniden yazılır; bağlantı kesilirse yedekten yeni liste oluşturmanız gerekebilir. Devam edilsin mi?',parent=w):return
            self.submit('Orijinal listede tekrarları temizle',lambda:self.lib.clean_duplicates(pid),lambda _:self.invalidate_loaded());w.destroy()
        ttk.Button(w,text='Orijinal listede aynı URI tekrarlarını temizle',command=lambda:self.safe(clean)).pack(pady=5)

    def build_history(self):
        f=self.tabs['Geçmiş ve Yedek'];bar=ttk.Frame(f);bar.pack(fill='x')
        self.buttons(bar,[('Yenile',self.refresh_local),('Seçili eklemeyi geri al',self.undo_operation),('Yedekten yeni liste oluştur',self.restore_backup),('Veri dosyası konumu',lambda:messagebox.showinfo('Veri dosyası',str(self.data_dir)))])
        ttk.Label(f,text='İşlem geçmişi — başarısız veya iptal edilmiş işlemlerde tamamlanan gruplar kaydedilir.').pack(anchor='w')
        self.history_tree=self.tree(f,[('action','İşlem',210),('status','Durum',290),('added','Eklenen',90),('removed','Çıkarılan',90),('date','Tarih (UTC)',200)])
        ttk.Label(f,text='Playlist yedekleri — yerel ses dosyası içermez. Erişilemeyen veya yerel kayıtlar geri yüklenemez.').pack(anchor='w')
        self.backup_tree=self.tree(f,[('name','Playlist',340),('count','Kayıt',100),('date','Tarih (UTC)',200)])

    def backup_selected(self):
        p=self.selected_playlist();self.submit('Playlist yedekle',lambda:self.lib.snapshot(p['id']))

    def restore_backup(self):
        selected=self.backup_tree.selection()
        if not selected:raise ValueError('Yedek seçin.')
        key=self.backup_ids[int(selected[0])];backup=self.store.get('backup',key)
        name=simpledialog.askstring('Geri yükle','Yeni playlist adı:',initialvalue=backup['playlist']['name']+' — Geri yüklenen')
        if name:self.submit('Yedeği geri yükle',lambda:self.lib.restore(key,name),lambda _:self.refresh())

    def undo_operation(self):
        selected=self.history_tree.selection()
        if not selected:raise ValueError('Geri alınacak ekleme işlemini seçin.')
        key=self.history_ids[int(selected[0])];op=self.store.get('operation',key)
        if op['action']!='Ekle':raise ValueError('Bu işlem için yedekten yeni liste oluşturun.')
        if messagebox.askyesno('Geri al','Bu işlemde eklenen %s URI hedef listeden çıkarılsın mı? Sonradan eklenen aynı URI kopyaları da etkilenebilir.'%len(op['added'])):
            self.submit('Eklemeyi geri al',lambda:self.lib.undo_add(key),lambda _:self.invalidate_loaded())

    def invalidate_loaded(self):
        self.loaded_tracks=[];self.loaded_pid=None;self.render_tracks();self.render_categories()
        if self.workspace:
            self.workspace['results']=[];self.results=self.workspace['results'];self.persist_results()

    def refresh_local(self):
        if self.closed:return
        self.reload_current_workspace()
        ops=self.store.list('operation');self.history_ids=[k for k,v,d in ops]
        self.fill(self.history_tree,[(v['action'],v['status'],len(v.get('added',[])),len(v.get('removed',[])),d[:19]) for k,v,d in ops])
        backups=self.store.list('backup');self.backup_ids=[k for k,v,d in backups]
        self.fill(self.backup_tree,[(v['playlist'].get('name',''),len(v['entries']),d[:19]) for k,v,d in backups])
        rules=self.store.list('rule');self.rule_records=rules;self.fill(self.rule_tree,[(v['name'],v.get('category','Tümü'),v.get('artist',''),v.get('tag',''),v.get('limit',0)) for k,v,d in rules])
        self.summary.set('Hesap: %s\nKayıtlı çalışma: %s · Etiketli parça: %s · Yedek: %s · İşlem: %s'%(self.store.account,len(self.store.list('workspace')),len(self.store.list('label')),len(backups),len(ops)))
        for key,var in self.stat_vars.items():var.set(str(len(self.playlists) if key=='playlists' else len(self.store.list(key))))

    def build_rules(self):
        f=self.tabs['Kurallar'];ttk.Label(f,text='Kaynak listeleri seçin. Kurallar yalnızca kendi etiketlerinizi ve erişilebilir parça bilgilerini kullanır.').pack(anchor='w')
        self.rule_sources=tk.Listbox(f,selectmode='extended',height=6,exportselection=False);self.rule_sources.pack(fill='x',pady=5)
        fields=ttk.Frame(f);fields.pack(fill='x');self.rule_vars={}
        for key,title,default,width in [('name','Kural adı','Yeni kural',20),('category','Kategori','Tümü',13),('artist','Sanatçı içerir','',20),('tag','Etiket','',17),('max_seconds','Azami saniye','0',12),('limit','Parça sınırı','50',10)]:
            group=ttk.Frame(fields);group.pack(side='left',padx=5);ttk.Label(group,text=title).pack(anchor='w');v=tk.StringVar(value=default);self.rule_vars[key]=v
            widget=ttk.Combobox(group,textvariable=v,values=['Tümü']+list(CATEGORIES),state='readonly',width=width) if key=='category' else ttk.Entry(group,textvariable=v,width=width)
            widget.pack()
        bar=ttk.Frame(f);bar.pack(fill='x');self.buttons(bar,[('Kuralı kaydet',self.save_rule),('Seçili kuralı aç',self.load_rule),('Önizlemeyi oluştur',self.run_rule),('Sonuçtan yeni liste',lambda:self.new_result_playlist(self.rule_tracks))])
        self.rule_tree=self.tree(f,[('name','Kural',220),('category','Kategori',130),('artist','Sanatçı',180),('tag','Etiket',180),('limit','Sınır',80)])
        self.rule_tracks=[];self.rule_result=self.tree(f,[('name','Sonuç şarkı',360),('artist','Sanatçı',300)])

    def get_rule(self):
        value={k:v.get().strip() for k,v in self.rule_vars.items()}
        value['category']='' if value['category']=='Tümü' else value['category']
        for key in ('max_seconds','limit'):
            value[key]=int(value[key] or 0)
            if value[key]<0:raise ValueError('Sınırlar negatif olamaz.')
        return value

    def save_rule(self):
        value=self.get_rule();self.store.put('rule',value['name'],value);self.refresh_local()

    def load_rule(self):
        selected=self.rule_tree.selection()
        if selected:
            value=self.rule_records[int(selected[0])][1]
            for k,v in self.rule_vars.items():v.set(value.get(k,'') or ('Tümü' if k=='category' else ''))

    def run_rule(self):
        ids=[self.playlists[i]['id'] for i in self.rule_sources.curselection()]
        if not ids:raise ValueError('En az bir kaynak playlist seçin.')
        rule=self.get_rule()
        def run():return filter_rule([t for pid in ids for t in self.api.tracks(pid)],rule,self.lib.label)
        def done(tracks):self.rule_tracks=tracks;self.fill(self.rule_result,[(t.get('name',''),artists(t)) for t in tracks])
        self.submit('Kural önizlemesi',run,done)

    def build_settings(self):
        f=self.tabs['Ayarlar'];ttk.Label(f,text='Bağlantı ve uygulama',style='Title.TLabel').pack(anchor='w',pady=10)
        ttk.Label(f,text='Spotify Client ID · değiştirince yeniden giriş gerekir. Client Secret kullanılmaz.').pack(anchor='w')
        self.client_id=tk.StringVar(value=self.api.client_id);ttk.Entry(f,textvariable=self.client_id,width=70).pack(anchor='w',pady=8)
        bar=ttk.Frame(f);bar.pack(fill='x');self.buttons(bar,[('Client ID’yi kaydet',self.save_client),('Kayıtlı oturumu aç',lambda:self.connect(True)),('Oturumu kapat',self.logout),('Güncel sürümü kontrol et',self.check_version)])
        ttk.Label(f,text='Oturum Windows kullanıcı hesabınıza bağlı olarak şifrelenir. Çalışmalar ve etiketler hesaplara göre ayrılır.\n\nAudio Features erişimine bağlı otomatik Hareketli/Slow sınıflandırması etkin değildir.\nKişisel etiketleriniz liste düzenlemeyi yönetir; Spotify’ın liste dışı önerilerini değiştirmez.\n\nBu sürüm: '+VERSION+'\nYönlendirme adresi: http://127.0.0.1:8888/callback',wraplength=1050).pack(anchor='w',pady=20)

    def save_client(self):
        if self.active or not self.jobs.empty():raise ValueError('Önce işlemleri tamamlayın.')
        value=self.client_id.get().strip()
        if not value or not value.isalnum():raise ValueError('Geçerli Client ID girin.')
        self.settings['client_id']=value;self.write_settings();self.api.client_id=value;self.logout()

    def logout(self):
        if self.active or not self.jobs.empty():raise ValueError('Önce işlemleri tamamlayın.')
        self.api.vault.clear();self.api.session={};self.api.user_id=None;self.account_text.set('Bağlantı kapalı · Yerel hesap: '+self.store.account)
        self.connect_button.configure(text='Spotify’a bağlan',state='normal')

    def check_version(self):
        # The repository is private; use the authenticated browser instead of
        # asking for another credential or persisting a GitHub token.
        webbrowser.open('https://github.com/mburakharput/spotify-playlist-manager/releases')
        messagebox.showinfo('Sürüm kontrolü','Kurulu sürüm: '+VERSION+'\nGitHub sürümleri tarayıcıda açıldı. Otomatik kurulum yapılmaz.')

    def close(self):
        if self.active or not self.jobs.empty():
            self.cancel();messagebox.showinfo('Kapatma','İptal istendi. Devam eden istek bittikten sonra pencereyi tekrar kapatın.');return
        self.closed=True;self.root.after_cancel(self.drain_after);self.jobs.put(None);self.worker_thread.join(timeout=.5);self.store.close();self.root.destroy()


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('--data-dir')
    parser.add_argument('--smoke-test',help='Write a local startup-check result and exit without Spotify access')
    parser.add_argument('--demo',action='store_true')
    args=parser.parse_args()
    root=tk.Tk()
    if args.smoke_test:root.withdraw()
    application=App(root,args.data_dir)
    if args.demo:
        root.title('Playlist Studio · Spotify Manager 4.1 · Örnek veri')
        application.set_playlists([{'id':'demoMoving','name':'Hareketli — Örnek'},{'id':'demoSlow','name':'Slow — Örnek'}])
        application.store.put('playlist-meta','demoMoving',{'category':'Hareketli','folder':'Günlük','note':'Örnek çalışma; Spotify’a bağlı değil'})
        application.store.put('playlist-meta','demoSlow',{'category':'Slow','folder':'Akşam','note':''})
        application.loaded_pid='demoMoving'
        application.loaded_tracks=[{'uri':'spotify:track:demo%s'%i,'name':name,'type':'track','artists':[{'name':artist}],'album':{'name':'Örnek albüm'},'duration_ms':duration} for i,(name,artist,duration) in enumerate([('Örnek Hareketli Parça','Sanatçı A',185000),('Örnek Slow Parça','Sanatçı B',240000),('İncelenecek Parça','Sanatçı C',210000)])]
        for i,category in enumerate(['Hareketli','Slow','Belirsiz']):application.store.put('label','spotify:track:demo%s'%i,{'category':category,'tags':'örnek','note':'Sınıflandırma örneği'})
        application.render_playlists();application.render_tracks();application.render_categories();application.refresh_local()
        application.notebook.select(application.tabs['Ana Sayfa'])
    if args.smoke_test:
        root.update_idletasks()
        Path(args.smoke_test).write_text(json.dumps({'version':VERSION,'tabs':len(application.notebook.tabs()),'status':'ok'}),encoding='utf-8')
        application.close()
    else:root.mainloop()
