"""Original desktop visual system: dark surfaces, mint accents, responsive actions."""
import math
import tkinter as tk
from tkinter import ttk

BG='#0b0e10'
SURFACE='#13181c'
CARD='#1a2227'
HOVER='#263239'
TEXT='#f1f5f3'
MUTED='#92a29e'
ACCENT='#73efb2'
LINE='#273237'


def theme(root):
    root.configure(background=BG)
    root.option_add('*Text.font',('Segoe UI',10))
    root.option_add('*Listbox.font',('Segoe UI',10))
    root.option_add('*Listbox.borderWidth',0)
    root.option_add('*Listbox.highlightThickness',0)
    root.option_add('*Text.borderWidth',0)
    root.option_add('*Text.highlightThickness',0)
    root.option_add('*Background',SURFACE)
    root.option_add('*Foreground',TEXT)
    root.option_add('*insertBackground',ACCENT)
    root.option_add('*selectBackground','#245b46')
    root.option_add('*selectForeground',TEXT)
    root.option_add('*Listbox.background',CARD)
    root.option_add('*Listbox.foreground',TEXT)
    root.option_add('*Text.background',CARD)
    root.option_add('*Text.foreground',TEXT)
    root.option_add('*TCombobox*Listbox.background',CARD)
    root.option_add('*TCombobox*Listbox.foreground',TEXT)
    s=ttk.Style(root);s.theme_use('clam')
    s.configure('.',background=SURFACE,foreground=TEXT,font=('Segoe UI',10),borderwidth=0)
    s.configure('TFrame',background=SURFACE)
    s.configure('Footer.TButton',background=CARD,foreground=TEXT,
                padding=(12,7),font=('Segoe UI',9),borderwidth=0,relief='flat')
    s.map('Footer.TButton',background=[('active',HOVER),('pressed','#30443b')],
          foreground=[('disabled','#61706d')])
    s.configure('FooterStatus.TLabel',background=BG,foreground=MUTED,
                font=('Segoe UI',9))
    s.configure('Shell.TFrame',background=BG)
    s.configure('Card.TFrame',background=CARD)
    s.configure('TLabel',background=SURFACE,foreground=TEXT)
    s.configure('Muted.TLabel',foreground=MUTED)
    s.configure('Card.TLabel',background=CARD,foreground=MUTED)
    s.configure('Section.TLabel',background=SURFACE,foreground=TEXT,font=('Segoe UI',13,'bold'))
    s.configure('Hint.TLabel',background=SURFACE,foreground=MUTED,font=('Segoe UI',9))
    s.configure('Field.TLabel',background=SURFACE,foreground=MUTED,font=('Segoe UI',9,'bold'))
    s.configure('CardTitle.TLabel',background=CARD,foreground=TEXT,font=('Segoe UI',11,'bold'))
    s.configure('Quiet.TButton',background=SURFACE,foreground=MUTED,padding=(11,7))
    s.map('Quiet.TButton',background=[('active',HOVER)],foreground=[('active',TEXT)])
    s.configure('Number.TLabel',background=CARD,foreground=TEXT,font=('Segoe UI',25,'bold'))
    s.configure('Title.TLabel',font=('Segoe UI',24,'bold'))
    s.configure('Eyebrow.TLabel',font=('Segoe UI',9,'bold'),foreground=ACCENT)
    s.configure('TButton',background=CARD,foreground=TEXT,padding=(13,9),borderwidth=0,relief='flat')
    s.map('TButton',background=[('active',HOVER),('pressed','#30443b'),('disabled','#171c1f')],foreground=[('disabled','#61706d')])
    s.configure('Primary.TButton',background=ACCENT,foreground='#09271b',font=('Segoe UI',10,'bold'),padding=(17,10))
    s.map('Primary.TButton',background=[('active','#a0f9cc'),('pressed','#43cd8c')],foreground=[('disabled','#3d6952')])
    s.configure('Nav.TButton',background=BG,foreground=MUTED,anchor='w',padding=(16,12),font=('Segoe UI',11))
    s.map('Nav.TButton',background=[('active',SURFACE)])
    s.configure('Active.Nav.TButton',background='#193b2b',foreground=ACCENT,anchor='w',padding=(16,12),font=('Segoe UI',11,'bold'))
    s.map('Active.Nav.TButton',background=[('active','#214d39')])
    s.configure('TEntry',fieldbackground=CARD,foreground=TEXT,insertcolor=ACCENT,bordercolor=LINE,lightcolor=LINE,darkcolor=LINE,padding=9)
    s.map('TEntry',bordercolor=[('focus',ACCENT)])
    s.configure('TCombobox',fieldbackground=CARD,background=CARD,foreground=TEXT,
                arrowcolor=MUTED,arrowsize=13,padding=(12,9),borderwidth=1,
                bordercolor=LINE,lightcolor=LINE,darkcolor=LINE,relief='flat')
    s.map('TCombobox',fieldbackground=[('readonly',CARD),('focus',HOVER)],
          foreground=[('readonly',TEXT)],selectbackground=[('readonly',CARD)],
          selectforeground=[('readonly',TEXT)],background=[('readonly',CARD),
          ('active',HOVER)],arrowcolor=[('active',ACCENT),('focus',ACCENT)],
          bordercolor=[('focus','#417b61'),('active','#3a6555')])
    # The popdown is Tk's native listbox, but keeps the workspace palette.
    root.option_add('*TCombobox*Listbox.selectBackground','#245b46')
    root.option_add('*TCombobox*Listbox.selectForeground',TEXT)
    root.option_add('*TCombobox*Listbox.font',('Segoe UI',10))
    root.option_add('*TCombobox*Listbox.relief','flat')
    s.configure('Treeview',background=SURFACE,fieldbackground=SURFACE,foreground=TEXT,rowheight=39,font=('Segoe UI',10),borderwidth=0,bordercolor=SURFACE,lightcolor=SURFACE,darkcolor=SURFACE)
    s.map('Treeview',background=[('selected','#254b3b')],foreground=[('selected','#b5ffcf')])
    s.configure('Treeview.Heading',background=CARD,foreground=MUTED,font=('Segoe UI',9,'bold'),padding=(10,12),relief='flat')
    s.map('Treeview.Heading',background=[('active',HOVER)])
    s.configure('TNotebook',background=SURFACE,borderwidth=0,tabmargins=0,bordercolor=SURFACE,lightcolor=SURFACE,darkcolor=SURFACE)
    s.layout('TNotebook.Tab',[])
    # Slender scrollbars: no bulky Windows-style up/down arrow buttons.
    for orientation, axis in (('Vertical','ns'),('Horizontal','we')):
        name=orientation+'.TScrollbar'
        s.layout(name,[(orientation+'.Scrollbar.trough',{'sticky':axis,
            'children':[(orientation+'.Scrollbar.thumb',
                        {'expand':'1','sticky':axis})]})])
        s.configure(name,background='#3b554d',troughcolor=SURFACE,
                    borderwidth=0,relief='flat',width=9,
                    bordercolor=SURFACE,lightcolor=SURFACE,darkcolor=SURFACE)
        s.map(name,background=[('active','#649b80'),('pressed',ACCENT)])
    s.configure('TSeparator',background=LINE)
    return s



def section(parent, title, description='', *, pady=(10, 6)):
    """Consistent compact section heading used by the workspace pages."""
    container = ttk.Frame(parent)
    container.pack(fill='x', pady=pady)
    ttk.Label(container, text=title, style='Section.TLabel').pack(anchor='w')
    if description:
        ttk.Label(container, text=description, style='Hint.TLabel',
                  wraplength=760).pack(anchor='w', pady=(2, 0))
    return container


def labeled_control(parent, title, create_control, *, expand=False):
    """Create an entry or selector under a persistent label; return the widget."""
    wrapper = ttk.Frame(parent)
    wrapper.pack(side='left', fill='x' if expand else 'none',
                 expand=expand, padx=(0, 12), pady=3)
    ttk.Label(wrapper, text=title, style='Field.TLabel').pack(anchor='w', pady=(0, 4))
    control = create_control(wrapper)
    control.pack(fill='x')
    return control



def scrollable_page(parent):
    """Keep dense pages reachable in short windows without resizing the shell."""
    outer=ttk.Frame(parent)
    outer.pack(fill='both',expand=True)
    canvas=tk.Canvas(outer,bg=SURFACE,highlightthickness=0,borderwidth=0,
                     yscrollincrement=28)
    bar=ttk.Scrollbar(outer,orient='vertical',command=canvas.yview)
    canvas.pack(side='left',fill='both',expand=True)
    canvas.configure(yscrollcommand=bar.set)
    inner=ttk.Frame(canvas)
    item=canvas.create_window((0,0),window=inner,anchor='nw')
    def resize(event):
        canvas.itemconfigure(item,width=event.width)
        canvas.configure(scrollregion=canvas.bbox('all'))
    canvas.bind('<Configure>',resize)
    def content_changed(event=None):
        canvas.configure(scrollregion=canvas.bbox('all'))
        total=canvas.bbox('all')
        if total and total[3]>canvas.winfo_height()+2:
            if not bar.winfo_manager():bar.pack(side='right',fill='y')
        elif bar.winfo_manager():
            bar.pack_forget()
            canvas.yview_moveto(0)
    inner.bind('<Configure>',content_changed)
    def wheel(event):
        # Treeviews/listboxes scroll their own content; labels and forms scroll the page.
        if event.delta:
            canvas.yview_scroll(-int(event.delta/120) or (-1 if event.delta>0 else 1),'units')
    def bind_wheel(widget):
        if isinstance(widget,(ttk.Treeview,tk.Listbox,ttk.Combobox,tk.Text)):
            return
        widget.bind('<MouseWheel>',wheel,add='+')
        for child in widget.winfo_children():
            bind_wheel(child)
    inner.bind('<Map>',lambda event:inner.after_idle(lambda:bind_wheel(inner)),add='+')
    return inner


class Actions(ttk.Frame):
    """Wrap actions inside their own surface without mixing pack and grid."""
    def __init__(self,parent,items,safe):
        super().__init__(parent)
        self.controls=[]
        for title,callback in items:
            primary=title in ('Seçilenleri ekle','Karşılaştır / Devam et','Yeni liste','Önizlemeyi oluştur','Seçilenleri etiketle')
            button=ttk.Button(self,text=title,style='Primary.TButton' if primary else 'TButton',command=lambda fn=callback:safe(fn))
            self.controls.append(button)
        self.configure(height=43)
        self.bind('<Configure>',self.arrange)

    def arrange(self,event=None):
        width=max(120,self.winfo_width());x=0;y=0;height=40
        for button in self.controls:
            w=button.winfo_reqwidth();h=button.winfo_reqheight();height=max(height,h)
            if x and x+w>width:x=0;y+=height+6
            button.place(x=x,y=y,width=min(w,width),height=h);x+=w+7
        needed=y+height+3
        if self.winfo_reqheight()!=needed:self.configure(height=needed)


class Hero(tk.Canvas):
    def __init__(self,parent,command):
        super().__init__(parent,height=218,highlightthickness=0,bg=SURFACE)
        self.command=command;self.bind('<Configure>',self.draw)
        self.bind('<Button-1>',lambda e:command())
        self.configure(cursor='hand2')

    def draw(self,event=None):
        self.delete('all');w=max(self.winfo_width(),400);h=218
        for x in range(0,w,3):
            ratio=x/w;color='#%02x%02x%02x'%(int(27-10*ratio),int(63-30*ratio),int(52-19*ratio))
            self.create_rectangle(x,0,x+3,h,fill=color,outline=color)
        cx=w-125;cy=105
        for radius in (96,83,70,57,44):self.create_oval(cx-radius,cy-radius,cx+radius,cy+radius,outline='#37674f',width=1)
        self.create_oval(cx-25,cy-25,cx+25,cy+25,fill=ACCENT,outline='')
        self.create_oval(cx-5,cy-5,cx+5,cy+5,fill='#132c20',outline='')
        self.create_text(28,29,text='KÜTÜPHANENİ YENİDEN KEŞFET',anchor='nw',fill=ACCENT,font=('Segoe UI',9,'bold'))
        self.create_text(28,60,text='Her liste, doğru ritimde.',anchor='nw',fill=TEXT,font=('Segoe UI',27,'bold'))
        self.create_text(30,112,text='Düzenle. Karşılaştır. Kendi müzik akışını oluştur.',anchor='nw',fill='#c0d5c9',font=('Segoe UI',11))
        self.create_rectangle(29,157,210,193,fill=ACCENT,outline='')
        self.create_text(119,175,text='Kütüphaneyi aç  →',fill='#103423',font=('Segoe UI',10,'bold'))


class Collection(tk.Canvas):
    def __init__(self,parent,title,subtitle,color,kind,command):
        super().__init__(parent,width=1,height=150,bg=CARD,highlightthickness=0,cursor='hand2')
        self.title=title;self.subtitle=subtitle;self.color=color;self.kind=kind
        self.bind('<Configure>',self.draw);self.bind('<Button-1>',lambda e:command())

    def draw(self,event=None):
        self.delete('all');w=self.winfo_width();self.create_rectangle(16,16,89,89,fill=self.color,outline='')
        if self.kind=='wave':
            for i,height in enumerate([15,30,43,23,36,13]):self.create_rectangle(27+i*9,53-height//2,31+i*9,53+height//2,fill='#d4ffdf',outline='')
        elif self.kind=='moon':
            self.create_oval(33,29,73,69,fill='#e8dfef',outline='');self.create_oval(45,24,78,57,fill=self.color,outline='')
        else:
            self.create_line(31,39,73,39,fill='#cfe4f2',width=3);self.create_line(31,52,65,52,fill='#cfe4f2',width=3);self.create_line(31,65,54,65,fill='#cfe4f2',width=3)
        self.create_text(105,29,text=self.title,anchor='nw',fill=TEXT,font=('Segoe UI',12,'bold'))
        self.create_text(105,58,text=self.subtitle,anchor='nw',fill=MUTED,font=('Segoe UI',10),width=max(90,w-125))
        self.create_text(18,118,text='Çalışma alanını aç  ↗',anchor='nw',fill=ACCENT,font=('Segoe UI',9,'bold'))
