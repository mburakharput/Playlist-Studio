"""Playlist Studio 4.3 — desktop workspace."""
import base64
import json
import os
import queue
import sys
import threading
import time
import uuid
from pathlib import Path
import tkinter as tk
from tkinter import ttk
from embedded_dialogs import messagebox, simpledialog, filedialog, bind_app, unbind_app

from storage import Store, TokenVault
from spotify import Spotify, Control, Cancelled, DEFAULT_CLIENT
from library import Library, CATEGORIES, artists, unique, compare, duplicate_report, filter_rule, parse_text, read_table, table_rows, write_table, valid_uri
from ui import theme, Actions, Hero, Collection, BG, SURFACE, CARD, TEXT, MUTED, ACCENT, section, labeled_control, scrollable_page
from organizer import Organizer, PRESETS
from queue_controller import QueueController
from inline_panel import InlinePanel
from playlist_view_controller import PlaylistViewController
from edit_preview import removal_preview, move_preview

from update_config import CONFIG
VERSION=CONFIG['version']
ASSETS=Path(getattr(sys,'_MEIPASS',Path(__file__).resolve().parent))/'assets'


class App(QueueController, PlaylistViewController):
    def __init__(self, root, data_dir=None):
        self.root=root
        bind_app(self)
        self.data_dir=Path(data_dir or Path(os.environ.get('LOCALAPPDATA',str(Path.home())))/'SpotifyPlaylistManager')
        self.data_dir.mkdir(parents=True,exist_ok=True)
        self.settings_path=self.data_dir/'settings.json'
        try:self.settings=json.loads(self.settings_path.read_text(encoding='utf-8'))
        except (OSError,ValueError):self.settings={}
        self.store=Store(self.data_dir/'library.sqlite3')
        self.store.account=self.settings.get('last_account','offline')
        self.api=Spotify(TokenVault(self.data_dir/'session.dpapi'),self.settings.get('client_id',DEFAULT_CLIENT))
        self.lib=Library(self.api,self.store)
        self.organizer=Organizer(self.lib)
        self.events=queue.Queue();self.jobs=queue.Queue();self.active=False;self.active_title='';self.closed=False;self.closing=False
        self.playlists=[];self.loaded_tracks=[];self.loaded_pid=None;self.results=[];self.workspace=None
        self.catalog={};self.visible_results=[];self.track_view=[];self.history_ids=[];self.backup_ids=[]
        root.title('Playlist Studio '+VERSION)
        screen_width=root.winfo_screenwidth();screen_height=root.winfo_screenheight()
        min_width=min(900,max(520,screen_width-40));min_height=min(620,max(420,screen_height-80))
        width=min(1440,max(min_width,screen_width-80));height=min(900,max(min_height,screen_height-80))
        root.geometry('%sx%s'%(width,height));root.minsize(min_width,min_height)
        self.brand_icon=tk.PhotoImage(master=root,file=str(ASSETS/'playlist-studio-128.png'))
        self.brand_mark=tk.PhotoImage(master=root,file=str(ASSETS/'playlist-studio-64.png'))
        root.iconphoto(True,self.brand_icon)
        root.report_callback_exception=lambda kind,error,tb:messagebox.showerror('Hata',str(error))
        self.style=theme(root)
        shell=ttk.Frame(root,style='Shell.TFrame');shell.pack(fill='both',expand=True)
        sidebar=tk.Frame(shell,bg=BG,width=218);sidebar.pack(side='left',fill='y');sidebar.pack_propagate(False)
        brand=tk.Frame(sidebar,bg=BG);brand.pack(fill='x',padx=18,pady=(24,25))
        tk.Label(brand,image=self.brand_mark,bg=BG).pack(side='left')
        wordmark=tk.Frame(brand,bg=BG);wordmark.pack(side='left',padx=(6,0))
        tk.Label(wordmark,text='Playlist',bg=BG,fg=TEXT,font=('Segoe UI',18,'bold'),anchor='w').pack(fill='x')
        tk.Label(wordmark,text='S T U D I O',bg=BG,fg=ACCENT,font=('Segoe UI',9,'bold'),anchor='w').pack(fill='x')
        tk.Label(sidebar,text='ÇALIŞMA ALANI',bg=BG,fg=MUTED,font=('Segoe UI',8,'bold'),anchor='w').pack(fill='x',padx=24,pady=(0,8))
        self.navigation={}
        content=ttk.Frame(shell);content.pack(side='left',fill='both',expand=True,padx=(0,12),pady=12)
        top=ttk.Frame(content,padding=(24,16));top.pack(fill='x')
        self.page_title=tk.StringVar(value='Ana Sayfa');ttk.Label(top,textvariable=self.page_title,style='Title.TLabel').pack(side='left')
        self.account_text=tk.StringVar(value='●  Çevrimdışı çalışma')
        ttk.Label(top,textvariable=self.account_text,style='Muted.TLabel').pack(side='right',padx=15)
        self.connect_button=ttk.Button(top,text='Spotify’a bağlan',style='Primary.TButton',command=lambda:self.safe(self.connect));self.connect_button.pack(side='right')
        self.status=tk.StringVar(value='Hazır · Kayıtlı çalışmaların seni bekliyor.')
        bottom=ttk.Frame(root,style='Shell.TFrame',padding=(18,7));bottom.pack(fill='x',side='bottom',before=shell)
        controls=ttk.Frame(bottom,style='Shell.TFrame')
        controls.pack(side='right')
        for label,callback in [('İşlem Merkezi',self.show_queue),('↻ Yenile',self.refresh),
                               ('Ⅱ / ▶',self.pause),('İptal',self.cancel)]:
            ttk.Button(controls,text=label,style='Footer.TButton',
                       command=lambda fn=callback:self.safe(fn)).pack(side='left',padx=(4,0))
        self.status_label=ttk.Label(bottom,textvariable=self.status,style='FooterStatus.TLabel')
        self.status_label.pack(side='left',fill='x',expand=True,padx=(0,12))
        self.notebook=ttk.Notebook(content);self.notebook.pack(fill='both',expand=True,padx=20,pady=(0,14))
        self.tabs={}
        for title in ('Ana Sayfa','Playlist’ler','İçe Aktar','Karşılaştır','Hareketli / Slow','Geçmiş ve Yedek','Kurallar','Ayarlar'):
            frame=ttk.Frame(self.notebook,padding=12);self.notebook.add(frame,text=title);self.tabs[title]=frame
        icons=['⌂','≡','↓','⇄','♫','◷','⚙','⋯']
        for icon,title in zip(icons,self.tabs):
            button=ttk.Button(sidebar,text=icon+'   '+title,style='Nav.TButton',command=lambda title=title:self.notebook.select(self.tabs[title]))
            button.pack(fill='x',padx=10,pady=2);self.navigation[title]=button
        tk.Label(sidebar,text='KENDİ RİTMİNİ BUL',bg=BG,fg=MUTED,font=('Segoe UI',8,'bold'),anchor='w').pack(side='bottom',fill='x',padx=24,pady=(0,8))
        tk.Label(sidebar,text='Playlist Studio  /  '+VERSION,bg=BG,fg='#51645c',font=('Segoe UI',9),anchor='w').pack(side='bottom',fill='x',padx=24,pady=(0,12))
        self.notebook.bind('<<NotebookTabChanged>>',self.navigation_changed)
        self.build_home();self.build_playlists();self.build_import();self.build_compare();self.build_categories();self.build_history();self.build_rules();self.build_settings()
        self.set_playlists(self.store.get('catalog','playlists',[]));self.refresh_local()
        root.bind('<Control-s>',lambda e:self.safe(self.save_workspace))
        root.bind('<Control-o>',lambda e:self.safe(self.import_file))
        root.bind('<Control-f>',lambda e:self.focus_track_search())
        root.bind('<Escape>',lambda e:self.close_inline_panel())
        root.protocol('WM_DELETE_WINDOW',self.close)
        from update_ui import install_tk
        from update_config import CONFIG
        import release_updater
        self.update_button=install_tk(root,CONFIG,release_updater,close_for_update=self.close_for_update,auto_check=getattr(sys,'frozen',False),button_parent=self.update_actions_frame)
        self.update_button.pack(side='left',pady=(2,0))
        self.worker_thread=threading.Thread(target=self.worker,daemon=True);self.worker_thread.start();self.drain_after=root.after(80,self.drain)

    def close_inline_panel(self):
        panel=getattr(self,'_inline_panel',None)
        if panel is not None and panel.winfo_exists():
            if self.notebook.select()==str(panel):
                panel.destroy()

    def open_inline_panel(self, title):
        """Replace temporary content without losing the user's current base tab."""
        existing=getattr(self,'_inline_panel',None)
        if existing is not None and existing.winfo_exists():
            selected=self.notebook.select()
            on_existing=selected==str(existing)
            existing.destroy()
            if not on_existing and selected in self.notebook.tabs():
                self.notebook.select(selected)
        panel=InlinePanel(self.notebook,title)
        self._inline_panel=panel
        return panel

    def safe(self, function):
        try:return function()
        except Exception as exc:
            self.status.set('İşlem yapılamadı · '+str(exc))
            messagebox.showerror('İşlem',str(exc))

    def buttons(self, parent, items):
        flow=Actions(parent,items,self.safe);flow.pack(side='left',fill='x',expand=True,pady=4,padx=(0,5))
        return flow

    def navigation_changed(self,event=None):
        current=self.notebook.select()
        if not current or current not in self.notebook.tabs():
            return
        for title,frame in self.tabs.items():
            selected=str(frame)==current
            self.navigation[title].configure(style='Active.Nav.TButton' if selected else 'Nav.TButton')
            if selected:self.page_title.set(title)
        if current and current not in (str(frame) for frame in self.tabs.values()):
            self.page_title.set(self.notebook.tab(current,'text'))

    def tree(self,parent,columns):
        frame=ttk.Frame(parent);frame.pack(fill='both',expand=True,pady=6)
        tree=ttk.Treeview(frame,columns=[c[0] for c in columns],show='headings',selectmode='extended',height=4)
        tree.tag_configure('even',background='#13181c');tree.tag_configure('odd',background='#171e22')
        tree.tag_configure('slow',foreground='#cdb9ef');tree.tag_configure('moving',foreground=ACCENT)
        tree.tag_configure('missing',foreground='#efb7a1')
        for name,title,width in columns:tree.heading(name,text=title);tree.column(name,width=width,minwidth=70)
        vs=ttk.Scrollbar(frame,orient='vertical',command=tree.yview)
        hs=ttk.Scrollbar(frame,orient='horizontal',command=tree.xview)
        tree.grid(row=0,column=0,sticky='nsew')
        vs.grid(row=0,column=1,sticky='ns')
        hs.grid(row=1,column=0,sticky='ew')
        def update_scrollbar(bar, first, last):
            bar.set(first,last)
            # Keep the data area clean when all rows/columns already fit.
            if float(first)<=0.0 and float(last)>=1.0:
                if bar.winfo_manager():bar.grid_remove()
            elif not bar.winfo_manager():
                bar.grid()
        tree.configure(yscrollcommand=lambda first,last:update_scrollbar(vs,first,last),
                       xscrollcommand=lambda first,last:update_scrollbar(hs,first,last))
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

    def write_settings(self):
        p=self.settings_path.with_suffix('.tmp');p.write_text(json.dumps(self.settings,ensure_ascii=False),encoding='utf-8');p.replace(self.settings_path)

    def connect(self, saved=False):
        if self.active or not self.jobs.empty():raise ValueError('Hesap değiştirmeden önce işlemleri tamamlayın.')
        def done(profile):
            self.store.account=profile['id'];self.settings['last_account']=profile['id'];self.write_settings()
            self.account_text.set('Bağlı: '+profile.get('display_name',profile['id']))
            self.connect_button.configure(text='✓ Bağlı',state='disabled')
            self.onboarding_text.set('Spotify bağlı. Playlist’ler sekmesinden listeni açıp parçaları seçerek düzenleyebilirsin.')
            self.onboarding_button.configure(text='Spotify bağlı',state='disabled')
            self.onboarding_button.pack_forget()
            self.playlists=[];self.loaded_tracks=[];self.loaded_pid=None;self.workspace=None;self.results=[];self.render_tracks();self.render_results()
            self.refresh_local();self.refresh()
        self.submit('Spotify bağlantısı',self.api.profile if saved else self.api.login,done,False)

    def refresh(self):
        self.submit('Playlist’ler okunuyor',self.api.playlists,self.set_playlists)

    @staticmethod
    def validate_playlist_catalog(playlists):
        """Reject malformed or ambiguous catalogs before storing or displaying."""
        if not isinstance(playlists,list):
            raise ValueError('Playlist kataloğu geçerli bir liste değil.')
        ids=set()
        for playlist in playlists:
            if not isinstance(playlist,dict):
                raise ValueError('Playlist kataloğunda geçersiz kayıt var.')
            pid=playlist.get('id')
            name=playlist.get('name')
            if not isinstance(pid,str) or not pid.strip() or not isinstance(name,str):
                raise ValueError('Playlist kataloğunda kimlik veya ad eksik.')
            if pid in ids:
                raise ValueError('Playlist kataloğunda yinelenen kimlik var: '+pid)
            ids.add(pid)
        return playlists

    def set_playlists(self, playlists):
        playlists=self.validate_playlist_catalog(playlists)
        # Save stable Spotify IDs before the widgets are repopulated. Indexes
        # cannot be reused because Spotify may return a different ordering.
        old_playlists=getattr(self,'playlists',[])
        combo_boxes=(self.import_target,self.transfer_target,self.playlist_action_target)
        list_boxes=(self.compare_sources,self.rule_sources)
        combo_ids=[]
        for box in combo_boxes:
            index=box.current()
            combo_ids.append(old_playlists[index]['id'] if 0<=index<len(old_playlists) else None)
        list_ids=[]
        for box in list_boxes:
            list_ids.append({old_playlists[int(i)]['id'] for i in box.curselection()
                             if 0<=int(i)<len(old_playlists)})
        self.playlists=playlists
        self.store.put('catalog','playlists',playlists)
        self.render_playlists()
        values=[p['name']+' ['+p['id']+']' for p in playlists]
        indexes={p['id']:i for i,p in enumerate(playlists)}
        for box,selected_id in zip(combo_boxes,combo_ids):
            box.configure(values=values)
            if selected_id in indexes:box.current(indexes[selected_id])
            else:box.set('')
        for box,selected_ids in zip(list_boxes,list_ids):
            box.delete(0,'end')
            for text in values:box.insert('end',text)
            for selected_id in selected_ids:
                if selected_id in indexes:box.selection_set(indexes[selected_id])
        self.update_compare_selection_text()

    def selected_playlist(self):
        selected=self.playlist_tree.selection()
        if not selected:raise ValueError('Önce bir playlist seçin.')
        if len(selected)!=1:
            raise ValueError('Bu işlem için yalnızca bir playlist seçin.')
        try:
            index=int(selected[0])
            if index<0 or index>=len(self.playlist_view):raise ValueError
            return self.playlist_view[index]
        except (ValueError,TypeError):
            raise ValueError('Playlist seçimi güncel değil. Listeyi yenileyip yeniden seçin.') from None

    def combo_playlist(self, box):
        i=box.current()
        if i<0 or i>=len(self.playlists):
            raise ValueError('Hedef playlist seçin.')
        # A stale or typed label must not silently resolve to another playlist.
        playlist=self.playlists[i]
        expected=playlist['name']+' ['+playlist['id']+']'
        if box.get()!=expected:
            raise ValueError('Hedef playlist seçimi güncel değil. Listeyi yenileyip yeniden seçin.')
        return playlist

    def build_home(self):
        f=self.tabs['Ana Sayfa']
        Hero(f,lambda:self.notebook.select(self.tabs['Playlist’ler'])).pack(fill='x',pady=(0,13))
        self.onboarding_text=tk.StringVar(value='Spotify’a bağlanarak listelerini yükle; istersen bağlantı olmadan yerel çalışmalarını sürdür.')
        onboarding=ttk.Frame(f,style='Card.TFrame',padding=(17,12));onboarding.pack(fill='x',pady=(0,13))
        ttk.Label(onboarding,textvariable=self.onboarding_text,style='Card.TLabel').pack(side='left',fill='x',expand=True)
        self.onboarding_button=ttk.Button(onboarding,text='Spotify’a bağlan',style='Primary.TButton',command=lambda:self.safe(self.connect));self.onboarding_button.pack(side='right',padx=(12,0))
        section(f,'Kütüphanen bir bakışta','Listeler, çalışmalar ve güvenli yedeklerin tek yerde.',pady=(0,7))
        stats=ttk.Frame(f);stats.pack(fill='x',pady=(0,12));self.stat_vars={}
        for title,key in [('Playlist','playlists'),('Kayıtlı çalışma','workspace'),('Etiketli parça','label'),('Güvenli yedek','backup')]:
            card=ttk.Frame(stats,style='Card.TFrame',padding=(17,14));card.pack(side='left',fill='x',expand=True,padx=(0,9))
            var=tk.StringVar(value='0');self.stat_vars[key]=var
            ttk.Label(card,textvariable=var,style='Number.TLabel').pack(anchor='w')
            ttk.Label(card,text=title,style='Card.TLabel').pack(anchor='w',pady=(3,0))
        section(f,'Sana ait bir düzen','Hızlı başlangıç için çalışma alanını seç.',pady=(3,9))
        collections=ttk.Frame(f);collections.pack(fill='x');self.collection_cards=[]
        for title,subtitle,color,kind,target in [('Hareketli / Slow','Her parça doğru listede.','#315c42','wave','Hareketli / Slow'),('Listelerini birleştir','Tekrarsız, sana özel akış.','#483956','moon','Karşılaştır'),('Yeni bir başlangıç','Bir liste yükle, keşfet.','#2d4b5c','list','İçe Aktar')]:
            card=Collection(collections,title,subtitle,color,kind,lambda target=target:self.notebook.select(self.tabs[target]));card.pack(side='left',fill='x',expand=True,padx=(0,9));self.collection_cards.append(card)
        ttk.Button(f,text='Akıllı koleksiyonları yönet',command=lambda:self.notebook.select(self.tabs['Kurallar'])).pack(anchor='w',pady=(10,0))
        self.summary=tk.StringVar();ttk.Label(f,textvariable=self.summary,style='Muted.TLabel',wraplength=900).pack(anchor='w',pady=(20,4))
        ttk.Label(f,text='Değişikliklerden önce yedeklenir. Müziğin ve kararların sende kalır.',style='Muted.TLabel').pack(anchor='w',pady=4)

    def build_playlists(self):
        f=scrollable_page(self.tabs['Playlist’ler'])
        section(f,'Kütüphane','Playlistlerini bul, filtrele ve tek yerden yönet.',pady=(0,5))
        filters=ttk.Frame(f,style='TFrame',padding=(10,8));filters.pack(fill='x',pady=(0,5))
        fields=ttk.Frame(filters);fields.pack(fill='x')
        self.playlist_filter=tk.StringVar()
        self.playlist_filter_entry=labeled_control(
            fields,'PLAYLIST ARA',lambda parent:ttk.Entry(parent,textvariable=self.playlist_filter,width=29),
            expand=True)
        self.playlist_filter_entry.bind('<Escape>',lambda event:self.playlist_filter.set(''))
        self.playlist_filter_entry.bind('<Control-a>',lambda event:(self.playlist_filter_entry.select_range(0,'end'),'break')[-1])
        self.playlist_sort=tk.StringVar(value='Spotify sırası')
        sort=labeled_control(fields,'SIRALAMA',lambda parent:ttk.Combobox(
            parent,textvariable=self.playlist_sort,state='readonly',width=18,
            values=['Spotify sırası','Ad (A-Z)','Parça sayısı','Son açılan','Sabitleme']))
        sort.bind('<<ComboboxSelected>>',lambda e:self.render_playlists())
        self.favorites_only=tk.BooleanVar(value=False)
        ttk.Checkbutton(fields,text='Yalnız sabitlediklerim',variable=self.favorites_only,
                        command=self.render_playlists).pack(side='left',padx=(0,12),pady=(18,0))
        self.playlist_filter.trace_add('write',lambda *a:self.render_playlists())
        more=ttk.Frame(filters);more.pack(fill='x',pady=(4,0))
        self.playlist_scope=tk.StringVar(value='Tüm listeler')
        scope=labeled_control(more,'KAPSAM',lambda parent:ttk.Combobox(
            parent,textvariable=self.playlist_scope,state='readonly',width=20,
            values=['Tüm listeler','Sahip olduklarım','Ortak çalışılan']))
        scope.bind('<<ComboboxSelected>>',lambda e:self.render_playlists())
        self.playlist_category_filter=tk.StringVar(value='Tüm kategoriler')
        category=labeled_control(more,'KATEGORİ',lambda parent:ttk.Combobox(
            parent,textvariable=self.playlist_category_filter,state='readonly',width=21,
            values=['Tüm kategoriler']+list(CATEGORIES)))
        category.bind('<<ComboboxSelected>>',lambda e:self.render_playlists())
        ttk.Button(more,text='Filtreleri sıfırla',style='Quiet.TButton',
                   command=lambda:self.safe(self.reset_playlist_filters)).pack(
                       side='left',padx=5,pady=(17,0))
        actions=ttk.Frame(f);actions.pack(fill='x',pady=(0,3))
        self.buttons(actions,[('Yeni liste',self.create_playlist),('Ad / Açıklama',self.edit_playlist),
                              ('Kapak yükle',self.cover),('Sabitle',self.toggle_favorite),
                              ('Kopyala',self.copy_playlist),('Yedekle',self.backup_selected)])
        self.playlist_summary=tk.StringVar(value='Playlist seçin veya Spotify’a bağlanın.')
        ttk.Label(f,textvariable=self.playlist_summary,style='Muted.TLabel').pack(anchor='w',padx=5,pady=(1,3))
        self.playlist_tree=self.tree(f,[('name','Playlist',245),('count','Parça',65),
            ('owner','Sahip',130),('category','Beklenen kategori',120),('folder','Klasör',120),('note','Not',220)])
        self.playlist_tree.bind('<Double-1>',lambda e:self.safe(self.load_selected))
        self.playlist_tree.bind('<Control-f>',lambda e:(self.playlist_filter_entry.focus_set(),'break')[-1])
        section(f,'Parçalar','Seçili playlistin parçaları ve güvenli düzenleme araçları.',pady=(7,2))
        row=ttk.Frame(f);row.pack(fill='x')
        self.buttons(row,[('Parçaları aç',self.load_selected),('Yerel not / klasör',self.playlist_note),
                          ('Dışa aktar',lambda:self.export_tracks(self.loaded_tracks)),
                          ('Spotify’da aç',self.open_playlist)])
        selector=ttk.Frame(f);selector.pack(fill='x',pady=(4,2))
        self.track_filter=tk.StringVar()
        self.track_filter_entry=labeled_control(selector,'PARÇA ARA',lambda parent:ttk.Entry(
            parent,textvariable=self.track_filter,width=28),expand=True)
        self.track_filter_entry.bind('<Escape>',lambda event:self.track_filter.set(''))
        self.track_filter_entry.bind('<Control-a>',lambda event:(self.track_filter_entry.select_range(0,'end'),'break')[-1])
        self.track_filter.trace_add('write',lambda *a:self.render_tracks())
        self.playlist_action_target=labeled_control(selector,'HEDEF PLAYLIST',lambda parent:ttk.Combobox(
            parent,state='readonly',width=28))
        transfer=ttk.Frame(f);transfer.pack(fill='x',pady=(0,2))
        self.buttons(transfer,[('Seçileni kopyala',lambda:self.transfer_selected(False)),
                               ('Seçileni taşı',lambda:self.transfer_selected(True))])
        editbar=ttk.Frame(f);editbar.pack(fill='x')
        self.track_selection_status=tk.StringVar(value='Parça seçilmedi')
        ttk.Label(editbar,textvariable=self.track_selection_status,style='Muted.TLabel').pack(
            anchor='w',padx=4,pady=(2,0))
        self.buttons(editbar,[('Tümünü seç',lambda:self.track_tree.selection_set(self.track_tree.get_children())),
                              ('Seçimi tersine çevir',self.invert_track_selection),
                              ('Seçimi kaldır',lambda:self.track_tree.selection_remove(self.track_tree.selection())),
                              ('Seçimi çıkar',self.remove_selected_tracks),
                              ('Yukarı taşı',lambda:self.move_selected_tracks(-1)),
                              ('Aşağı taşı',lambda:self.move_selected_tracks(1)),
                              ('Seçimi dışa aktar',self.export_selected_tracks)])
        self.track_tree=self.tree(f,[('position','#',55),('name','Şarkı',250),
            ('artist','Sanatçı',200),('album','Albüm',180),('duration','Süre',75),
            ('category','Kategori',100),('tags','Etiketler',150),('availability','Erişim',115)])
        self.track_tree.bind('<<TreeviewSelect>>',lambda e:self.update_track_selection())
        self.track_tree.bind('<Double-1>',lambda e:self.safe(self.open_track))
        self.track_tree.bind('<Control-f>',lambda e:(self.track_filter_entry.focus_set(),'break')[-1])
        self.track_tree.bind('<Delete>',lambda e:self.safe(self.remove_selected_tracks))
        self.track_tree.bind('<Alt-Up>',lambda e:self.safe(lambda:self.move_selected_tracks(-1)))
        self.track_tree.bind('<Alt-Down>',lambda e:self.safe(lambda:self.move_selected_tracks(1)))

    def load_selected(self):
        p=self.selected_playlist()
        def done(result):
            entries,tracks=result
            self.loaded_tracks=tracks;self.loaded_pid=p['id'];self.catalog.update({t['uri']:t for t in unique(tracks)})
            self.loaded_entry_count=len(entries)
            meta=self.store.get('playlist-meta',p['id'],{});meta['last_opened']=time.time();self.store.put('playlist-meta',p['id'],meta)
            self.render_playlists();self.store.put('tracks',p['id'],tracks);self.render_tracks();self.render_categories()
            self.status.set('%s · %s parça'%(p['name'],len(tracks)))
        def run():
            from library import track_from_entry
            entries=self.api.entries(p['id'])
            tracks=[dict(t,**{'_playlist_position':index}) for index,e in enumerate(entries) if (t:=track_from_entry(e)).get('type','track')=='track']
            return entries,tracks
        self.submit(p['name']+' okunuyor',run,done)

    def remove_selected_tracks(self):
        tracks=self.selected_track_rows()
        if not self.loaded_pid:raise ValueError('Önce bir playlist açın.')
        preview=removal_preview(tracks)
        if not messagebox.askyesno('Çıkarma önizlemesi',preview):return
        pid=self.loaded_pid;positions=[track['_playlist_position'] for track in tracks]
        expected={track['_playlist_position']:track.get('uri') for track in tracks}
        self.submit('Seçili parçaları çıkar',lambda:self.lib.remove_positions(pid,positions,expected),lambda _:self.reload_loaded_playlist())

    def move_selected_tracks(self,direction):
        tracks=self.selected_track_rows()
        if not self.loaded_pid:raise ValueError('Önce bir playlist açın.')
        if len(self.loaded_tracks)!=getattr(self,'loaded_entry_count',0) or any(not valid_uri(track.get('uri')) for track in self.loaded_tracks):
            raise ValueError('Yerel, erişilemeyen veya şarkı dışı kayıt içeren listede sıra değiştirilemiyor.')
        start,length,insert_before,preview=move_preview(
            self.loaded_tracks,tracks,direction,self.loaded_entry_count)
        if not messagebox.askyesno('Sıralama önizlemesi',preview):return
        pid=self.loaded_pid
        expected=[track.get('uri') for track in sorted(self.loaded_tracks,key=lambda row:row['_playlist_position'])]
        self.submit('Playlist sırası düzenle',lambda:self.lib.move_range(pid,start,length,insert_before,expected),lambda _:self.reload_loaded_playlist())

    def transfer_selected(self,move):
        tracks=self.selected_track_rows()
        if not tracks:raise ValueError('Kopyalayacağınız veya taşıyacağınız parçaları seçin.')
        if not self.loaded_pid:raise ValueError('Önce bir kaynak playlist açın.')
        target=self.combo_playlist(self.playlist_action_target);source=self.loaded_pid
        if not self.confirm_transfer(target,tracks,move):return
        done=(lambda _:self.reload_loaded_playlist()) if move else (lambda _:self.status.set('Seçili parçalar hedef listeye eklendi.'))
        self.submit('Seçili parçaları taşı' if move else 'Seçili parçaları kopyala',lambda:self.lib.transfer(source,target['id'],tracks,move),done)

    def export_selected_tracks(self):
        tracks=self.selected_track_rows()
        if not tracks:raise ValueError('Dışa aktarılacak parçaları seçin.')
        self.export_tracks(tracks)

    def reload_loaded_playlist(self):
        if self.loaded_pid:
            for index,playlist in enumerate(self.playlist_view):
                if playlist['id']==self.loaded_pid:
                    self.playlist_tree.selection_set(str(index));self.load_selected();return
        self.invalidate_loaded()

    @staticmethod
    def duration(t):
        seconds=(t.get('duration_ms') or 0)//1000
        return '%s:%02d'%(seconds//60,seconds%60)

    def show_spotify_link(self, title, url):
        panel=self.open_inline_panel(title)
        ttk.Label(panel,text='Spotify bağlantısı',style='Muted.TLabel').pack(anchor='w')
        # A local StringVar can be garbage-collected after this method exits,
        # clearing a readonly Entry. Store the URL directly in the widget.
        entry=ttk.Entry(panel,width=90)
        entry.insert(0,url)
        entry.configure(state='readonly')
        entry.pack(fill='x',padx=8,pady=12)
        def copy():
            self.root.clipboard_clear()
            self.root.clipboard_append(url)
            self.status.set('Spotify bağlantısı panoya kopyalandı.')
        ttk.Button(panel,text='Bağlantıyı kopyala',command=copy).pack(anchor='e',padx=8)

    def open_track(self):
        selection=self.track_tree.selection()
        if not selection:return
        try:track=self.track_view[int(selection[0])]
        except (ValueError,IndexError):raise ValueError('Parça seçimi güncel değil.') from None
        uri=track.get('uri')
        if not valid_uri(uri):raise ValueError('Seçilen parçanın geçerli Spotify bağlantısı yok.')
        self.show_spotify_link('Şarkı bağlantısı','https://open.spotify.com/track/'+uri.split(':')[-1])

    def open_playlist(self):
        self.show_spotify_link('Playlist bağlantısı',
                              'https://open.spotify.com/playlist/'+self.selected_playlist()['id'])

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
        w=self.open_inline_panel('Yerel playlist tercihleri')
        vars={}
        for key,title in [('folder','Klasör'),('note','Not'),('category','Beklenen kategori')]:
            ttk.Label(w,text=title).pack(anchor='w',padx=12,pady=4);v=tk.StringVar(value=meta.get(key,'Belirsiz' if key=='category' else ''));vars[key]=v
            widget=ttk.Combobox(w,textvariable=v,values=CATEGORIES,state='readonly') if key=='category' else ttk.Entry(w,textvariable=v,width=60)
            widget.pack(fill='x',padx=12)
        def save():
            self.store.put('playlist-meta',p['id'],{k:v.get() for k,v in vars.items()});self.render_playlists();self.render_categories();w.destroy()
        ttk.Button(w,text='Kaydet',command=lambda:self.safe(save)).pack(pady=12)

    def build_import(self):
        f=self.tabs['İçe Aktar']
        section(f,'Listeyi içe aktar',
                'CSV, TSV, Excel, şarkı bağlantıları veya sanatçı - şarkı satırlarıyla başla.',
                pady=(0,5))
        bar=ttk.Frame(f);bar.pack(fill='x',pady=(0,7))
        self.buttons(bar,[('Dosya aç',self.import_file),('Metin yapıştır',self.paste_text),
                          ('Çalışmayı kaydet',self.save_workspace),
                          ('Kayıtlı çalışmayı aç',self.open_workspace)])
        target=ttk.Frame(f);target.pack(fill='x',pady=(0,4))
        self.import_target=labeled_control(target,'HEDEF PLAYLIST',
            lambda parent:ttk.Combobox(parent,state='readonly',width=80),expand=True)
        section(f,'Eşleştirme ve sonuçlar',
                'Önce karşılaştırmayı çalıştır; sonuçları inceleyip istediğin parçaları ekle.',
                pady=(4,3))
        bar=ttk.Frame(f);bar.pack(fill='x',pady=(0,3))
        self.buttons(bar,[('Karşılaştır / Devam et',self.scan_workspace),
                          ('Görünenleri seç',lambda:self.select_results(True)),
                          ('Seçimleri kaldır',lambda:self.select_results(False)),
                          ('Alternatifler',self.alternatives),
                          ('Seçilenleri ekle',self.add_results),
                          ('Sonuçları aktar',self.export_results)])
        filters=ttk.Frame(f);filters.pack(fill='x',pady=(0,4))
        self.result_query=tk.StringVar();self.result_status=tk.StringVar(value='Tümü')
        labeled_control(filters,'SONUÇLARDA ARA',
            lambda parent:ttk.Entry(parent,textvariable=self.result_query,width=28),expand=True)
        combo=labeled_control(filters,'DURUM FİLTRESİ',
            lambda parent:ttk.Combobox(parent,textvariable=self.result_status,state='readonly',
                width=20,values=['Tümü','Güçlü eşleşme','Kontrol et','Bulunamadı',
                                 'Zaten var','Manuel seçildi']))
        combo.bind('<<ComboboxSelected>>',lambda e:self.render_results())
        self.result_query.trace_add('write',lambda *a:self.render_results())
        self.result_summary=tk.StringVar(value='Bir dosya veya metin yükleyin.')
        ttk.Label(f,textvariable=self.result_summary,style='Muted.TLabel').pack(anchor='w',pady=(0,4))
        self.result_tree=self.tree(f,[('selected','Ekle',70),('source','Aranan',210),
            ('artist','Spotify sanatçı',180),('name','Spotify şarkı',220),
            ('album','Albüm / süre',220),('status','Durum',140),('reason','Açıklama',350)])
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
        w=self.open_inline_panel('Sütun eşleme ve önizleme')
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
            inputs,bad=table_rows(table,*columns)
            if self.accept_import(inputs,bad) and w.winfo_exists():
                w.destroy()
        ttk.Button(w,text='İçe aktar',command=lambda:self.safe(use)).pack(pady=10)

    def accept_import(self, inputs, bad):
        if not inputs:raise ValueError('Geçerli sanatçı/şarkı veya Spotify URI satırı yok.')
        if bad and not messagebox.askyesno('Hatalı satırlar','%s geçerli kayıt. Atlanacak satırlar: %s. Devam edilsin mi?'%(len(inputs),', '.join(map(str,bad[:30])))):
            return False
        self.new_workspace(inputs)
        return True

    def paste_text(self):
        w=self.open_inline_panel('Liste yapıştır')
        ttk.Label(w,text='Sanatçı - Şarkı satırları veya Spotify şarkı bağlantıları').pack(pady=8)
        text=tk.Text(w);text.pack(fill='both',expand=True,padx=10)
        def use():
            if self.accept_import(*parse_text(text.get('1.0','end'))) and w.winfo_exists():
                w.destroy()
        ttk.Button(w,text='Listeyi al',command=lambda:self.safe(use)).pack(pady=10)

    def save_workspace(self):
        if self.active:raise ValueError('İşlem tamamlanınca çalışmayı adlandırabilirsiniz; tarama otomatik kaydediliyor.')
        if not self.workspace:raise ValueError('Önce bir çalışma açın.')
        name=simpledialog.askstring('Çalışma','Çalışmanın adı:',initialvalue=self.workspace['name'])
        if name:self.workspace['name']=name;self.store.put('workspace',self.workspace['id'],self.workspace);self.refresh_local()

    def choose_record(self, kind, title, callback):
        records=self.store.list(kind)
        if not records:raise ValueError('Kayıt yok.')
        w=self.open_inline_panel(title)
        ttk.Label(w,text='%s kayıt bulundu. Açmak için seçip Enter veya çift tıklayın.'%len(records),
                  style='Muted.TLabel').pack(anchor='w',pady=(0,5))
        tree=self.tree(w,[('name','Kayıt',420),('date','Tarih (UTC)',220)])
        tree.configure(selectmode='browse')
        self.fill(tree,[(v.get('name') or v.get('playlist',{}).get('name') or k,d[:19]) for k,v,d in records])
        def choose():
            selected=tree.selection()
            if len(selected)!=1:
                raise ValueError('Açmak için yalnızca bir kayıt seçin.')
            try:
                index=int(selected[0])
                if not 0<=index<len(records):
                    raise ValueError
            except (ValueError,TypeError):
                raise ValueError('Kayıt seçimi güncel değil. Listeyi yeniden açın.') from None
            callback(records[index][1])
            if w.winfo_exists():
                w.destroy()
        tree.bind('<Double-1>',lambda event:self.safe(choose))
        tree.bind('<Return>',lambda event:self.safe(choose))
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
            w=self.open_inline_panel('Alternatif kayıtlar')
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
        f=self.tabs['Karşılaştır']
        section(f,'Kaynak listeler','En az iki playlist seç. Ctrl veya Shift ile çoklu seçim yapabilirsin.',
                pady=(0,7))
        sources=ttk.Frame(f,style='Card.TFrame',padding=(13,10))
        sources.pack(fill='x',pady=(0,9))
        ttk.Label(sources,text='KARŞILAŞTIRILACAK PLAYLISTLER',
                  style='CardTitle.TLabel').pack(anchor='w',pady=(0,7))
        self.compare_sources=tk.Listbox(sources,selectmode='extended',height=7,
                                        exportselection=False)
        self.compare_sources.pack(fill='x',pady=(0,5))
        self.compare_selection_text=tk.StringVar(value='Kaynak seçilmedi · En az 2 playlist gerekli')
        ttk.Label(sources,textvariable=self.compare_selection_text,
                  style='Card.TLabel').pack(anchor='w')
        self.compare_sources.bind('<<ListboxSelect>>',lambda e:self.update_compare_selection_text())
        toolbar=ttk.Frame(f);toolbar.pack(fill='x',pady=(1,8))
        self.compare_mode=tk.StringVar(value='Birleşim')
        labeled_control(toolbar,'İŞLEM TÜRÜ',lambda parent:ttk.Combobox(
            parent,textvariable=self.compare_mode,values=['Birleşim','Ortak','Fark'],
            state='readonly',width=19))
        actions=ttk.Frame(f);actions.pack(fill='x',pady=(0,6))
        self.buttons(actions,[('Hesapla',self.compare_lists),
                              ('Sonucu yeni liste yap',lambda:self.new_result_playlist(self.comparison_tracks)),
                              ('Dışa aktar',lambda:self.export_tracks(self.comparison_tracks))])
        section(f,'Karşılaştırma sonucu',
                'Birleşim: tüm benzersiz parçalar · Ortak: her listede olanlar · Fark: ilk listenin diğerlerinden farkı.',
                pady=(2,4))
        self.comparison_tracks=[]
        self.comparison_tree=self.tree(f,[('name','Şarkı',350),
                                          ('artist','Sanatçı',260),('album','Albüm',300)])

    def update_compare_selection_text(self):
        count=len(self.compare_sources.curselection())
        self.compare_selection_text.set(
            '%s kaynak seçildi · %s'%(count,'Karşılaştırmaya hazır' if count>=2
                                      else 'En az 2 playlist seçin'))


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
        f=self.tabs['Hareketli / Slow']
        section(f,'Akıllı müzik ayrımı',
                'Otomatik öneriler erişilebilir ses verilerini kullanır; bilinmeyen parçalar Belirsiz kalır.',
                pady=(0,4))
        auto=ttk.Frame(f);auto.pack(fill='x',pady=(0,5))
        self.automatic_preset=tk.StringVar(value='Dengeli')
        labeled_control(auto,'TARAMA PROFİLİ',
            lambda parent:ttk.Combobox(parent,textvariable=self.automatic_preset,
                                        values=list(PRESETS),state='readonly',width=19))
        scan=ttk.Frame(f);scan.pack(fill='x',pady=(0,5))
        self.buttons(scan,[('Listeyi otomatik tara',self.automatic_scan),
                           ('Son taramayı aç',self.open_automatic_report)])
        section(f,'Kişisel etiketler',
                'Parçaları sınıflandır, uyumsuzlukları ve tekrarları incele.',pady=(3,3))
        bar=ttk.Frame(f);bar.pack(fill='x')
        self.category=tk.StringVar(value='Hareketli')
        labeled_control(bar,'SEÇİLİ KATEGORİ',
            lambda parent:ttk.Combobox(parent,textvariable=self.category,values=CATEGORIES,
                                        state='readonly',width=17))
        actions=ttk.Frame(f);actions.pack(fill='x',pady=(0,3))
        self.buttons(actions,[('Seçilenleri etiketle',self.label_selected),
                              ('Etiket / not',self.track_note),
                              ('Uyumsuzları göster',lambda:self.render_categories(True)),
                              ('Tümünü göster',self.render_categories),
                              ('Tekrarları incele',self.show_duplicates),
                              ('Etiketleri aktar',self.export_labels),
                              ('Etiket dosyası aç',self.import_labels)])
        self.category_summary=tk.StringVar()
        ttk.Label(f,textvariable=self.category_summary,style='Muted.TLabel').pack(
            anchor='w',pady=(2,3))
        self.category_tree=self.tree(f,[('name','Şarkı',300),('artist','Sanatçı',230),
            ('category','Kategori',130),('tags','Etiketler',180),('note','Not',250)])
        section(f,'Listelere aktar','Seçili parçaları hedef playlistte kopyala veya taşı.',
                pady=(5,2))
        target=ttk.Frame(f);target.pack(fill='x')
        self.transfer_target=labeled_control(target,'HEDEF PLAYLIST',
            lambda parent:ttk.Combobox(parent,state='readonly',width=58),expand=True)
        operations=ttk.Frame(f);operations.pack(fill='x')
        self.buttons(operations,[('Seçilenleri kopyala',lambda:self.transfer(False)),
                                 ('Seçilenleri taşı',lambda:self.transfer(True)),
                                 ('Tekrarsız yeni liste',
                                  lambda:self.new_result_playlist(unique(self.loaded_tracks)))])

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
            label=self.lib.label(uri);label['category']=self.category.get();label['source']='manual';self.store.put('label',uri,label)
        self.render_categories();self.render_tracks();self.refresh_local()

    def automatic_scan(self):
        if self.active or not self.jobs.empty():raise ValueError('Önce devam eden işi tamamlayın.')
        selection=self.playlist_tree.selection()
        pid=self.selected_playlist()['id'] if selection else self.loaded_pid
        if not pid:raise ValueError('Playlist’ler bölümünden taranacak listeyi seçin veya parçalarını açın.')
        preset=self.automatic_preset.get()
        def progress(n,total):self.post(lambda:self.status.set('Otomatik ayrım: %s/%s'%(n,total)))
        self.submit('Hareketli / Slow otomatik tarama',lambda:self.organizer.scan(pid,preset,progress),self.show_automatic_report)

    def open_automatic_report(self):
        self.choose_record('organizer-report','Kayıtlı otomatik taramalar',self.show_automatic_report)

    def show_automatic_report(self,report):
        if report.get('account')!=self.store.account:raise ValueError('Bu rapor başka hesaba ait.')
        w=self.open_inline_panel('Otomatik ayrım · İncele ve hedef seç')
        canvas=tk.Canvas(w,highlightthickness=0,bg=SURFACE)
        scroll=ttk.Scrollbar(w,orient='vertical',command=canvas.yview)
        canvas.configure(yscrollcommand=scroll.set)
        canvas.pack(side='left',fill='both',expand=True)
        scroll.pack(side='right',fill='y')
        content=ttk.Frame(canvas,padding=16)
        content_window=canvas.create_window((0,0),window=content,anchor='nw')
        content.bind('<Configure>',lambda event:canvas.configure(scrollregion=canvas.bbox('all')))
        canvas.bind('<Configure>',lambda event:canvas.itemconfigure(content_window,width=event.width))
        name=next((p['name'] for p in self.playlists if p['id']==report['source']),'Kaynak playlist')
        ttk.Label(content,text=name,font=('Segoe UI',18,'bold')).pack(anchor='w')
        counts={c:sum(r['category']==c for r in report['rows']) for c in CATEGORIES}
        ttk.Label(content,text=' · '.join('%s: %s'%(c,counts[c]) for c in CATEGORIES)+' · '+report['status'],style='Muted.TLabel').pack(anchor='w',pady=6)
        notice=report.get('notice') or 'Tempo, enerji ve dans edilebilirliğe dayanan öneriler. Kişisel etiketleriniz önceliklidir; sonuçları kontrol edin.'
        ttk.Label(content,text=notice,wraplength=1050).pack(anchor='w',pady=5)
        table=self.tree(content,[('name','Şarkı',230),('artist','Sanatçı',180),('category','Önerilen grup',120),('strength','Dayanak',130),('reason','Açıklama',420)])
        def render():self.fill(table,[(r['track'].get('name',''),artists(r['track']),r['category'],r['strength'],r['reason']) for r in report['rows']])
        render()
        controls=ttk.Frame(content);controls.pack(fill='x');manual=tk.StringVar(value='Slow')
        ttk.Combobox(controls,textvariable=manual,values=CATEGORIES,state='readonly',width=14).pack(side='left')
        def correct():
            if self.active:raise ValueError('Devam eden işi bekleyin.')
            if report.get('account')!=self.store.account:raise ValueError('Tarama hesabı değişti.')
            for i in table.selection():report['rows'][int(i)].update(category=manual.get(),manual=True,strength='Sizin seçiminiz',reason='Bu taramada düzelttiğiniz tercih')
            self.store.put('organizer-report',report['id'],report);render();refresh_targets()
        def save():
            if self.active:raise ValueError('Devam eden işi bekleyin.')
            rows=[report['rows'][int(i)] for i in table.selection()]
            if not rows:raise ValueError('Kaydedilecek satırları seçin. Ctrl+A tümünü seçer.')
            self.organizer.save_labels(report,rows);self.render_categories();self.render_tracks();self.refresh_local()
            messagebox.showinfo('Etiketler','Seçilen, sınıflandırılmış parçaların etiketleri kaydedildi.',parent=w)
        self.buttons(controls,[('Seçilenleri düzelt',correct),('Seçilen etiketleri kaydet',save)])
        ttk.Separator(content).pack(fill='x',pady=12)
        ttk.Label(content,text='Grubu uygun listeye aktar',font=('Segoe UI',14,'bold')).pack(anchor='w')
        targetbar=ttk.Frame(content);targetbar.pack(fill='x',pady=7)
        group=tk.StringVar(value='Hareketli');groupbox=ttk.Combobox(targetbar,textvariable=group,values=['Hareketli','Slow','Arada'],state='readonly',width=15);groupbox.pack(side='left',padx=(0,8))
        targetbox=ttk.Combobox(targetbar,state='readonly',width=60);targetbox.pack(side='left',fill='x',expand=True)
        reason=tk.StringVar();ttk.Label(content,textvariable=reason,style='Muted.TLabel',wraplength=1060).pack(anchor='w',pady=4)
        new_name=tk.StringVar(value=name+' · Hareketli');namebar=ttk.Frame(content);namebar.pack(fill='x',pady=4)
        ttk.Label(namebar,text='Yeni liste adı:').pack(side='left',padx=(0,8));nameentry=ttk.Entry(namebar,textvariable=new_name,width=65);nameentry.pack(side='left',fill='x',expand=True)
        move=tk.BooleanVar(value=False);ttk.Checkbutton(content,text='Kaynak listeden de çıkar (taşı). Kapalıysa yalnızca kopyalar.',variable=move).pack(anchor='w',pady=8)
        targets=[]
        def target_changed(event=None):
            i=targetbox.current();existing=0<=i<len(targets)
            nameentry.configure(state='disabled' if existing else 'normal')
            reason.set(targets[i]['reason'] if existing else 'Uygun bir mevcut liste seçilmedi. Yeni özel playlist yalnızca Uygula ve onay adımından sonra oluşturulur.')
        def refresh_targets(event=None):
            nonlocal targets
            targets=self.organizer.recommendations(report,group.get(),self.playlists)
            targetbox.configure(values=[r['playlist']['name']+' · önerilen' for r in targets]+['+ Yeni özel playlist oluştur'])
            targetbox.current(0);new_name.set(name+' · '+group.get());target_changed()
        groupbox.bind('<<ComboboxSelected>>',refresh_targets);targetbox.bind('<<ComboboxSelected>>',target_changed)
        refresh_targets()
        def apply():
            if self.active or not self.jobs.empty():raise ValueError('Önce devam eden işi tamamlayın.')
            category=group.get();rows=[r for r in report['rows'] if r['category']==category]
            if not rows:raise ValueError('Bu grupta sınıflandırılmış parça yok. Belirsiz parçalar otomatik aktarılmaz.')
            index=targetbox.current();target=targets[index]['playlist']['id'] if 0<=index<len(targets) else None
            title=targets[index]['playlist']['name'] if target else new_name.get().strip()
            if not title:raise ValueError('Yeni liste adını girin.')
            moving=move.get()
            description=('Mevcut liste: ' if target else 'Yeni özel liste: ')+title+'\n%s grubundan %s parça.\n'%(category,len(rows))
            description+='Önce hedefe eklenecek, sonra kaynak URI’lerinin tüm kopyaları çıkarılacak.' if moving else 'Kaynak listedeki parçalar korunacak.'
            if not messagebox.askyesno('Aktarım önizlemesi',description,parent=w):return
            apply_button.configure(state='disabled')
            def run():
                try:return self.organizer.accept_group(report,category,target,title if not target else None,moving)
                finally:self.post(lambda:apply_button.configure(state='normal') if w.winfo_exists() else None)
            def done(result):
                if moving and self.loaded_pid==report['source']:self.invalidate_loaded()
                self.refresh();self.render_categories();self.render_tracks()
                messagebox.showinfo('Tamamlandı','Grup hedef listeye aktarıldı. İşlem ve yedekler kaydedildi.',parent=w if w.winfo_exists() else self.root)
            self.submit('Otomatik ayrım sonucunu uygula',run,done)
        apply_button=ttk.Button(content,text='Grubu hedefe ekle · Uygula',style='Primary.TButton',command=lambda:self.safe(apply));apply_button.pack(anchor='e',pady=8)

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
        if self.loaded_pid==target['id']:
            raise ValueError('Kaynak ve hedef playlist aynı olamaz.')
        if not unique(tracks):
            raise ValueError('Kopyalanacak veya taşınacak geçerli Spotify parçası bulunamadı.')
        conflicts=self.lib.conflicts(target['id'],tracks)
        if conflicts:raise ValueError('%s parça hedef kategorisiyle çelişiyor. Önce kategori seçimini düzeltin.'%len(conflicts))
        names='\n'.join(artists(t)+' — '+t.get('name','') for t in unique(tracks)[:10])
        warning='\nKaynak listedeki bu URI’lerin tüm kopyaları çıkarılacak; önce hedefe ekleme tamamlanır.' if move else ''
        unknown=sum(not valid_uri(t.get('uri')) or self.lib.label(t['uri'])['category']=='Belirsiz' for t in tracks)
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
        w=self.open_inline_panel('Temizlik önizlemesi');text=tk.Text(w,wrap='word');text.pack(fill='both',expand=True);text.insert('1.0','\n'.join(lines));text.configure(state='disabled')
        ttk.Button(w,text='Aynı URI tekrarları olmadan yeni liste oluştur',command=lambda:self.safe(lambda:self.new_result_playlist(unique(self.loaded_tracks)))).pack(pady=10)
        def clean():
            pid=self.loaded_pid
            if not pid:raise ValueError('Önce kaynak playlist açın.')
            if not messagebox.askyesno('Orijinal listede temizlik','Aynı Spotify kaydının ilk kopyası tutulacak, diğer kopyaları çıkarılacak. Önce yedek alınır. Liste yeniden yazılır; bağlantı kesilirse yedekten yeni liste oluşturmanız gerekebilir. Devam edilsin mi?',parent=w):return
            self.submit('Orijinal listede tekrarları temizle',lambda:self.lib.clean_duplicates(pid),lambda _:self.invalidate_loaded());w.destroy()
        ttk.Button(w,text='Orijinal listede aynı URI tekrarlarını temizle',command=lambda:self.safe(clean)).pack(pady=5)

    def build_history(self):
        f=self.tabs['Geçmiş ve Yedek']
        section(f,'İşlem geçmişi',
                'Ekleme, çıkarma ve sıra değişikliklerini incele; geri alma işlemleri kontrol edilir.',
                pady=(0,4))
        actions=ttk.Frame(f);actions.pack(fill='x',pady=(0,4))
        self.buttons(actions,[('Yenile',self.refresh_local),
                              ('İşlem ayrıntısı',self.show_operation_details),
                              ('Seçili işlemi geri al',self.undo_operation),
                              ('Yedekten yeni liste oluştur',self.restore_backup),
                              ('Veritabanını yedekle',self.backup_database),
                              ('Veri dosyası konumu',
                               lambda:messagebox.showinfo('Veri dosyası',str(self.data_dir)))])
        self.history_tree=self.tree(f,[('action','İşlem',210),('status','Durum',290),
            ('added','Eklenen',90),('removed','Çıkarılan',90),('date','Tarih (UTC)',200)])
        ttk.Button(f,text='Seçili işlemin kurtarma yedeğini listede bul',
                   style='Quiet.TButton',
                   command=lambda:self.safe(self.select_operation_backup)).pack(
                       anchor='w',padx=4,pady=(3,3))
        section(f,'Kurtarma yedekleri',
                'Yedeklerde ses dosyası bulunmaz; erişilemeyen veya yerel kayıtlar geri yüklenemez.',
                pady=(4,2))
        self.backup_tree=self.tree(f,[('name','Playlist',340),('count','Kayıt',100),
            ('date','Tarih (UTC)',200)])

    def show_operation_details(self):
        """Display whitelisted local journal fields without starting a write."""
        selection=self.history_tree.selection()
        if not selection:raise ValueError('Ayrıntıları görmek için işlem seçin.')
        key=self.history_ids[int(selection[0])]
        operation=self.store.get('operation',key)
        if not operation:raise ValueError('İşlem kaydı bulunamadı.')
        lines=[
            'İşlem: '+str(operation.get('action','Bilinmiyor')),
            'Durum: '+str(operation.get('status','Bilinmiyor')),
            'Eklenen: '+str(len(operation.get('added',[]))),
            'Çıkarılan: '+str(len(operation.get('removed',[]))),
        ]
        if 'written' in operation:lines.append('Yazılan: '+str(operation['written']))
        if 'removed_count' in operation:lines.append('Tekrar sayısı: '+str(operation['removed_count']))
        backup_id=operation.get('backup')
        if backup_id:
            backup=self.store.get('backup',backup_id)
            if backup and isinstance(backup.get('playlist'),dict) and isinstance(backup.get('entries'),list):
                lines.append('İşlem öncesi yedek: Kayıtlı ('+str(len(backup['entries']))+' kayıt)')
            elif backup:
                lines.append('İşlem öncesi yedek: Geçersiz kayıt')
            else:
                lines.append('İşlem öncesi yedek: Bulunamadı')
        else:lines.append('İşlem öncesi yedek: Bağlantılı kayıt yok')
        if operation.get('status')!='Tamamlandı':
            lines.append('Not: Canlı playlist durumunu kontrol edin. İşlem otomatik tekrar edilmez.')
        if backup_id and backup and isinstance(backup.get('playlist'),dict) and isinstance(backup.get('entries'),list):
            lines.append('Kurtarma: Geçmiş ve Yedek sekmesinde ilgili yedeği seçerek yeni playlist oluşturabilirsiniz.')
        messagebox.showinfo('İşlem ayrıntısı','\n'.join(lines),parent=self.root)

    def select_operation_backup(self):
        """Locate the linked local backup; never restore or modify Spotify data."""
        selected=self.history_tree.selection()
        if not selected:raise ValueError('Önce işlem geçmişinden bir kayıt seçin.')
        try:
            key=self.history_ids[int(selected[0])]
        except (IndexError,ValueError):
            raise ValueError('İşlem seçimi güncel değil. Geçmişi yenileyin.') from None
        operation=self.store.get('operation',key)
        if not operation:raise ValueError('Seçilen işlem kaydı bulunamadı.')
        backup_id=operation.get('backup')
        if not backup_id:raise ValueError('Bu işleme bağlı bir kurtarma yedeği bulunmuyor.')
        backup=self.store.get('backup',backup_id)
        if not backup or not isinstance(backup.get('playlist'),dict) or not isinstance(backup.get('entries'),list):
            raise ValueError('Kurtarma yedeği eksik veya geçersiz. Otomatik geri yükleme yapılmadı.')
        try:
            index=self.backup_ids.index(backup_id)
        except ValueError:
            raise ValueError('Yedek listesi güncel değil. Geçmişi yenileyin.') from None
        self.backup_tree.selection_set(str(index))
        self.backup_tree.see(str(index))
        self.backup_tree.focus(str(index))
        self.status.set('Kurtarma yedeği seçildi. Geri yükleme yalnız ayrıca onayınızla başlatılır.')

    def backup_database(self):
        """User-initiated local database copy; no OAuth token or settings export."""
        from datetime import datetime
        name='PlaylistStudio-YerelVeri-'+datetime.now().strftime('%Y%m%d-%H%M%S')+'.sqlite3'
        destination=filedialog.asksaveasfilename(
            parent=self.root,title='Yerel veritabanı için yedek konumu seçin',
            initialfile=name,defaultextension='.sqlite3',
            filetypes=[('SQLite veritabanı','*.sqlite3')])
        if not destination:return
        target=Path(destination)
        if target.exists():
            raise ValueError('Bu konumda dosya zaten var. Yeni bir dosya adı seçin; mevcut yedeklerin üzerine yazılmaz.')
        if not messagebox.askyesno(
                'Yerel veritabanını yedekle',
                'Bu yedek playlist bilgileri ve yerel etiketlerinizi içerir; dosya şifrelenmez. '
                'Spotify oturum anahtarınız dahil değildir. Güvenli bir klasör seçtiğinizden emin misiniz?',
                parent=self.root):
            return
        def finished(path):
            messagebox.showinfo('Yedek tamamlandı','Yerel veritabanı yedeği oluşturuldu:\n'+str(path),parent=self.root)
        self.submit('Yerel veritabanı yedeği',lambda:self.store.backup_to(target),finished,connected=False)

    def backup_selected(self):
        p=self.selected_playlist();self.submit('Playlist yedekle',lambda:self.lib.snapshot(p['id']))

    def restore_backup(self):
        selected=self.backup_tree.selection()
        if not selected:raise ValueError('Yedek seçin.')
        try:key=self.backup_ids[int(selected[0])]
        except (ValueError,IndexError):raise ValueError('Yedek seçimi güncel değil. Geçmişi yenileyin.') from None
        backup=self.store.get('backup',key)
        if not backup or not isinstance(backup.get('playlist'),dict) or not isinstance(backup.get('entries'),list):
            raise ValueError('Yedek kaydı eksik veya geçersiz. Geri yükleme başlatılmadı.')
        name=simpledialog.askstring('Geri yükle','Yeni playlist adı:',
                                    initialvalue=backup['playlist'].get('name','Playlist')+' — Geri yüklenen')
        if name:self.submit('Yedeği geri yükle',lambda:self.lib.restore(key,name),lambda _:self.refresh())

    def undo_operation(self):
        selected=self.history_tree.selection()
        if not selected:raise ValueError('Geri alınacak işlemi seçin.')
        key=self.history_ids[int(selected[0])];op=self.store.get('operation',key)
        if op['action']=='Ekle':
            if not op.get('added'):raise ValueError('Geri alınacak tamamlanmış ekleme bulunmuyor.')
            prompt='Bu işlemde eklenen %s URI hedef listeden çıkarılsın mı? Sonradan eklenen aynı URI kopyaları da etkilenebilir.'%len(op.get('added',[]))
        elif op['action']=='Çıkar':prompt='Çıkarılan %s parça özgün konumlarına eklensin mi?'%len(op.get('positions',[]))
        elif op['action']=='Sıralama':prompt='Parçalar önceki sıralarına döndürülsün mü?'
        else:raise ValueError('Bu işlem otomatik geri alınamıyor. Yedeği yeni liste olarak geri yükleyebilirsiniz.')
        if op['action']!='Ekle' and op.get('status')!='Tamamlandı':raise ValueError('Yalnızca tamamlanmış işlemler geri alınabilir.')
        if messagebox.askyesno('Geri al',prompt):
            self.submit('İşlemi geri al',lambda:self.lib.undo_edit(key),lambda _:self.reload_loaded_playlist())

    def invalidate_loaded(self):
        self.loaded_tracks=[];self.loaded_pid=None;self.render_tracks();self.render_categories()
        if self.workspace:
            self.workspace['results']=[];self.results=self.workspace['results'];self.persist_results()

    @staticmethod
    def selected_record_key(tree, keys):
        selected=tree.selection()
        if not selected:return None
        try:return keys[int(selected[0])]
        except (ValueError,IndexError,TypeError):return None

    @staticmethod
    def restore_record_selection(tree, keys, key):
        if key is None or key not in keys:return
        index=str(keys.index(key))
        tree.selection_set(index)
        tree.focus(index)
        tree.see(index)

    def refresh_local(self):
        if self.closed:return
        selected_operation=self.selected_record_key(self.history_tree,self.history_ids)
        selected_backup=self.selected_record_key(self.backup_tree,self.backup_ids)
        self.reload_current_workspace()
        ops=self.store.list('operation');self.history_ids=[k for k,v,d in ops]
        self.fill(self.history_tree,[(v.get('action','Bilinmiyor'),v.get('status','Bilinmiyor'),
            len(v.get('added') or []),len(v.get('removed') or []),d[:19]) for k,v,d in ops])
        self.restore_record_selection(self.history_tree,self.history_ids,selected_operation)
        backups=self.store.list('backup');self.backup_ids=[k for k,v,d in backups]
        self.fill(self.backup_tree,[(v.get('playlist',{}).get('name','Yedek bilgisi eksik')
            if isinstance(v.get('playlist'),dict) else 'Yedek bilgisi eksik',
            len(v.get('entries') or []) if isinstance(v.get('entries'),list) else 0,d[:19])
            for k,v,d in backups])
        self.restore_record_selection(self.backup_tree,self.backup_ids,selected_backup)
        rules=self.store.list('rule');self.rule_records=rules;self.fill(self.rule_tree,[(v['name'],v.get('category','Tümü'),v.get('artist',''),v.get('tag',''),v.get('limit',0)) for k,v,d in rules])
        self.summary.set('Hesap: %s\nKayıtlı çalışma: %s · Etiketli parça: %s · Yedek: %s · İşlem: %s'%(self.store.account,len(self.store.list('workspace')),len(self.store.list('label')),len(backups),len(ops)))
        for key,var in self.stat_vars.items():var.set(str(len(self.playlists) if key=='playlists' else len(self.store.list(key))))

    def build_rules(self):
        f=self.tabs['Kurallar']
        section(f,'Kaynak seçimi',
                'Bir veya daha fazla playlist seç. Kurallar yalnızca mevcut etiketleri ve erişilebilir bilgileri kullanır.',
                pady=(0,4))
        self.rule_sources=tk.Listbox(f,selectmode='extended',height=5,exportselection=False)
        self.rule_sources.pack(fill='x',pady=(0,6))
        section(f,'Kural oluştur',
                'İstemediğin koşulları boş bırak; süre için 0 sınırsız anlamına gelir.',
                pady=(3,4))
        fields=ttk.Frame(f);fields.pack(fill='x',pady=(0,4))
        self.rule_vars={}
        settings=[
            ('name','KURAL ADI','Yeni kural',23),
            ('category','KATEGORİ','Tümü',17),
            ('artist','SANATÇI İÇERİR','',23),
            ('tag','ETİKET','',19),
            ('max_seconds','AZAMİ SÜRE (SN)','0',17),
            ('limit','PARÇA SINIRI','50',14)]
        for row in range(2):
            line=ttk.Frame(fields);line.pack(fill='x',pady=(0,3))
            for key,title,default,width in settings[row*3:(row+1)*3]:
                value=tk.StringVar(value=default);self.rule_vars[key]=value
                if key=='category':
                    labeled_control(line,title,lambda parent,v=value,w=width:ttk.Combobox(
                        parent,textvariable=v,values=['Tümü']+list(CATEGORIES),
                        state='readonly',width=w),expand=True)
                else:
                    labeled_control(line,title,lambda parent,v=value,w=width:ttk.Entry(
                        parent,textvariable=v,width=w),expand=True)
        bar=ttk.Frame(f);bar.pack(fill='x',pady=(0,3))
        self.buttons(bar,[('Kuralı kaydet',self.save_rule),
                          ('Seçili kuralı aç',self.load_rule),
                          ('Önizlemeyi oluştur',self.run_rule),
                          ('Sonuçtan yeni liste',
                           lambda:self.new_result_playlist(self.rule_tracks))])
        section(f,'Kaydedilen kurallar',pady=(2,2))
        self.rule_tree=self.tree(f,[('name','Kural',220),('category','Kategori',130),
            ('artist','Sanatçı',180),('tag','Etiket',180),('limit','Sınır',80)])
        section(f,'Önizleme sonuçları',pady=(2,2))
        self.rule_tracks=[]
        self.rule_result=self.tree(f,[('name','Sonuç şarkı',360),('artist','Sanatçı',300)])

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
        f=self.tabs['Ayarlar']
        section(f,'Spotify bağlantısı',
                'Kendi Spotify uygulamanın Client ID değerini yönet. Client Secret kullanılmaz.',
                pady=(0,7))
        self.client_id=tk.StringVar(value=self.api.client_id)
        field=ttk.Frame(f);field.pack(fill='x',pady=(0,6))
        labeled_control(field,'SPOTIFY CLIENT ID',
            lambda parent:ttk.Entry(parent,textvariable=self.client_id,width=65),expand=True)
        ttk.Label(f,text='Client ID değişince Spotify hesabına yeniden giriş yapılması gerekir.',
                  style='Hint.TLabel').pack(anchor='w',pady=(0,7))
        bar=ttk.Frame(f);bar.pack(fill='x',pady=(0,7))
        self.buttons(bar,[('Client ID’yi kaydet',self.save_client),
                          ('Kayıtlı oturumu aç',lambda:self.connect(True)),
                          ('Oturumu kapat',self.logout)])
        section(f,'Güncellemeler','Kurulu sürümü ve yeni yayınları güvenli biçimde kontrol et.',
                pady=(7,4))
        version_card=ttk.Frame(f,style='Card.TFrame',padding=(14,10))
        version_card.pack(fill='x',pady=(0,6))
        ttk.Label(version_card,text='PLAYLIST STUDIO',style='CardTitle.TLabel').pack(anchor='w')
        ttk.Label(version_card,text='Sürüm '+VERSION,style='Card.TLabel').pack(
            anchor='w',pady=(4,0))
        self.update_actions_frame=ttk.Frame(f)
        self.update_actions_frame.pack(fill='x',pady=(0,5))
        section(f,'Gizlilik ve veri güvenliği',pady=(12,5))
        for explanation in (
            'Oturum bilgileri Windows kullanıcı hesabına bağlı olarak şifrelenir.',
            'Çalışmalar ve kişisel etiketler hesaplara göre ayrı tutulur.',
            'Otomatik Hareketli / Slow önerileri Spotify ses verilerine bağlıdır; veri yoksa Belirsiz gösterilir.',
            'Kişisel etiketler Spotify’ın liste dışı önerilerini değiştirmez.',
            'Spotify dönüş adresi: http://127.0.0.1:8888/callback'):
            ttk.Label(f,text='• '+explanation,style='Hint.TLabel',
                      wraplength=840).pack(anchor='w',pady=(0,6))

    def save_client(self):
        if self.active or not self.jobs.empty():raise ValueError('Önce işlemleri tamamlayın.')
        value=self.client_id.get().strip()
        if not value or not value.isalnum():raise ValueError('Geçerli Client ID girin.')
        self.settings['client_id']=value;self.write_settings();self.api.client_id=value;self.logout()

    def logout(self):
        if self.active or not self.jobs.empty():raise ValueError('Önce işlemleri tamamlayın.')
        self.api.vault.clear();self.api.session={};self.api.user_id=None
        self.account_text.set('Bağlantı kapalı · Yerel hesap: '+self.store.account)
        self.connect_button.configure(text='Spotify’a bağlan',state='normal')
        self.onboarding_text.set('Spotify’a bağlanarak listelerini yükle; istersen bağlantı olmadan yerel çalışmalarını sürdür.')
        self.onboarding_button.configure(text='Spotify’a bağlan',state='normal')
        self.onboarding_button.pack(side='right',padx=(12,0))
        # Hide stale Spotify views without deleting the local catalog or labels.
        self.playlists=[];self.playlist_view=[];self.loaded_tracks=[];self.loaded_pid=None
        self.loaded_entry_count=0
        self.render_playlists();self.render_tracks()
        for box in (self.import_target,self.transfer_target,self.playlist_action_target):
            box.configure(values=());box.set('')
        for box in (self.compare_sources,self.rule_sources):
            box.delete(0,'end')

    def close_for_update(self):
        if self.active or not self.jobs.empty() or self.closing:
            raise ValueError('Devam eden işlemin tamamlanmasını bekleyip tekrar güncelleştirin.')
        self.close()
        return True

    def check_version(self):
        self.update_button.check_updates()

    def close(self):
        if self.closed or self.closing:return
        self.closing=True
        if self.active or not self.jobs.empty():
            self.cancel()
            self.status.set('Kapatılıyor; devam eden Spotify isteği tamamlanınca pencere kapanacak.')
        self.jobs.put(None)
        self.finish_close()

    def finish_close(self):
        if self.worker_thread.is_alive():
            self.root.after(50,self.finish_close)
            return
        self.closed=True
        self.root.after_cancel(self.drain_after)
        self.store.close()
        unbind_app(self)
        self.root.destroy()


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
        root.title('Playlist Studio '+VERSION+' · Örnek veri')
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
