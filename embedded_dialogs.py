"""Embedded prompts and notifications without secondary Tk windows.

The existing dialog API is intentionally preserved so operation handlers and
mocked regression tests keep their original call signatures.
"""
import tkinter as tk
from tkinter import ttk


_active_app = None


def bind_app(app):
    global _active_app
    _active_app = app


def unbind_app(app):
    """Drop the closed window, without detaching a newer workspace."""
    global _active_app
    if _active_app is app:
        _active_app = None


def app_for_root(root):
    """Find a live embedded workspace only for its own Tk root."""
    app = _active_app
    if app is None or getattr(app, 'closed', False):
        return None
    if getattr(app, 'root', None) is not root:
        return None
    try:
        if not root.winfo_exists() or not app.notebook.winfo_exists():
            return None
    except (AttributeError, tk.TclError):
        return None
    return app


def _host(title, parent=None):
    """Never attach a prompt to a different or already closed Tk root."""
    app = _active_app
    if app is None:
        return None, None
    try:
        root = parent.winfo_toplevel() if parent is not None else app.root
    except (AttributeError, tk.TclError):
        return None, None
    if app_for_root(root) is not app:
        return None, None
    if parent is not None:
        try:
            if parent.winfo_exists() and parent is getattr(app, '_inline_panel', None):
                return parent, None
        except tk.TclError:
            return None, None
    current = getattr(app, '_inline_panel', None)
    if current is not None:
        try:
            if current.winfo_exists() and app.notebook.select() == str(current):
                return current, None
        except tk.TclError:
            pass
    page = app.open_inline_panel(title)
    return page, page


def _dialog_area(title, message, parent=None):
    host, temporary = _host(title, parent)
    if host is None:
        raise RuntimeError('Uygulama içi iletişim alanı kullanılamıyor.')
    area = ttk.Frame(host, padding=12, borderwidth=1, relief='solid')
    area.pack(fill='x', padx=8, pady=8)
    ttk.Label(area, text=title, style='Title.TLabel').pack(anchor='w')
    description=str(message)
    if len(description)>500 or description.count('\n')>8:
        container=ttk.Frame(area)
        container.pack(fill='both', expand=True, pady=(7, 12))
        text=tk.Text(container, height=11, wrap='word', relief='flat')
        scroll=ttk.Scrollbar(container, orient='vertical', command=text.yview)
        text.configure(yscrollcommand=scroll.set)
        text.pack(side='left', fill='both', expand=True)
        scroll.pack(side='right', fill='y')
        text.insert('1.0', description)
        text.configure(state='disabled')
    else:
        ttk.Label(area, text=description, wraplength=680, justify='left').pack(
            fill='x', anchor='w', pady=(7, 12))
    return area, temporary


def _dismiss(area, temporary):
    if area.winfo_exists():
        area.destroy()
    if temporary is not None and temporary.winfo_exists():
        temporary.destroy()


class _MessageBox:
    def _notify(self, title, message, parent=None, level='info', **kwargs):
        app = _active_app
        if app is None:
            raise RuntimeError('Uygulama içi iletişim alanı kullanılamıyor.')
        try:
            root = parent.winfo_toplevel() if parent is not None else app.root
        except (AttributeError, tk.TclError):
            raise RuntimeError('Uygulama içi iletişim alanı kullanılamıyor.') from None
        if app_for_root(root) is not app:
            raise RuntimeError('Uygulama içi iletişim alanı kullanılamıyor.')
        # Informational notices must not replace the current workspace tab.
        # Only confirmation, text and file prompts use a full inline panel.
        previous = getattr(app, '_notice_card', None)
        if previous is not None:
            try:
                previous.destroy()
            except tk.TclError:
                pass
        palette = {'info': '#73efb2', 'warning': '#e9ba69', 'error': '#f2a29a'}
        accent = palette.get(level, palette['info'])
        card = tk.Frame(app.notebook, bg='#1b2827', highlightbackground='#3b594d',
                        highlightthickness=1, bd=0)
        app._notice_card = card
        card.place(relx=1, x=-18, y=16, anchor='ne', width=360)
        stripe = tk.Frame(card, bg=accent, width=4)
        stripe.pack(side='left', fill='y')
        content = tk.Frame(card, bg='#1b2827', padx=13, pady=11)
        content.pack(side='left', fill='both', expand=True)
        heading = tk.Frame(content, bg='#1b2827')
        heading.pack(fill='x')
        tk.Label(heading, text=str(title), bg='#1b2827', fg=accent,
                 font=('Segoe UI', 10, 'bold'), anchor='w').pack(side='left', fill='x', expand=True)
        def dismiss():
            try:
                if app._notice_card is card:
                    app._notice_card = None
                if card.winfo_exists():
                    card.destroy()
            except tk.TclError:
                pass
        tk.Button(heading, text='×', bg='#1b2827', fg='#b5c9c2',
                  activebackground='#2c403a', activeforeground='#ffffff',
                  relief='flat', bd=0, font=('Segoe UI', 12),
                  command=dismiss, cursor='hand2').pack(side='right', padx=(8, 0))
        tk.Label(content, text=str(message), bg='#1b2827', fg='#e2eee8',
                 font=('Segoe UI', 10), justify='left', anchor='w',
                 wraplength=310).pack(fill='x', pady=(5, 0))
        card.lift()
        # Replacing an existing notice makes its old dismissal harmless.
        app.root.after(6500, dismiss)
        app.status.set(str(title)+' · '+str(message).replace('\n', ' '))
        return 'ok'

    def showinfo(self, title, message, **kwargs):
        return self._notify(title, message, level='info', **kwargs)

    def showwarning(self, title, message, **kwargs):
        return self._notify(title, message, level='warning', **kwargs)

    def showerror(self, title, message, **kwargs):
        return self._notify(title, message, level='error', **kwargs)

    def askyesno(self, title, message, parent=None, **kwargs):
        area, temporary = _dialog_area(title, message, parent)
        accepted = tk.BooleanVar(master=area, value=False)
        finished = tk.BooleanVar(master=area, value=False)
        def complete(value):
            accepted.set(value)
            finished.set(True)
        row = ttk.Frame(area)
        row.pack(anchor='e')
        ttk.Button(row, text='Hayır / Vazgeç', command=lambda:complete(False)).pack(side='left', padx=5)
        ttk.Button(row, text='Evet / Onayla', command=lambda:complete(True)).pack(side='left')
        area.bind('<Destroy>', lambda event:finished.set(True) if event.widget is area else None, add='+')
        area.wait_variable(finished)
        result = accepted.get()
        _dismiss(area, temporary)
        return result


class _SimpleDialog:
    def askstring(self, title, prompt, initialvalue='', parent=None, **kwargs):
        area, temporary = _dialog_area(title, prompt, parent)
        value = tk.StringVar(master=area, value=initialvalue or '')
        answer = [None]
        finished = tk.BooleanVar(master=area, value=False)
        entry = ttk.Entry(area, textvariable=value, width=58)
        entry.pack(fill='x', pady=(0, 10))
        def complete(ok):
            if ok:
                answer[0] = value.get()
            finished.set(True)
        row = ttk.Frame(area)
        row.pack(anchor='e')
        ttk.Button(row, text='Vazgeç', command=lambda:complete(False)).pack(side='left', padx=5)
        ttk.Button(row, text='Kaydet / Devam et', command=lambda:complete(True)).pack(side='left')
        entry.bind('<Return>', lambda event:complete(True))
        area.bind('<Destroy>', lambda event:finished.set(True) if event.widget is area else None, add='+')
        entry.focus_set()
        area.wait_variable(finished)
        _dismiss(area, temporary)
        return answer[0]


messagebox = _MessageBox()
simpledialog = _SimpleDialog()


class _FileDialog:
    """A small in-app directory navigator; never invokes an OS dialog."""

    def _choose(self, save=False, **kwargs):
        from pathlib import Path
        import fnmatch
        title = kwargs.get('title') or ('Dosyayı kaydet' if save else 'Dosya aç')
        area, temporary = _dialog_area(title, 'Konum seçin veya tam dosya yolunu girin.')
        folder = [Path(kwargs.get('initialdir') or Path.home()).expanduser()]
        initial_name = kwargs.get('initialfile') or ''
        pathname = tk.StringVar(master=area, value=initial_name)
        location = tk.StringVar(master=area, value=str(folder[0]))
        notice = tk.StringVar(master=area, value='')
        completed = tk.BooleanVar(master=area, value=False)
        result = [None]
        ttk.Label(area, textvariable=location, wraplength=680).pack(anchor='w')
        places = {'Kullanıcı klasörü':Path.home()}
        for label, directory in (('Masaüstü',Path.home()/'Desktop'),
                                 ('Belgeler',Path.home()/'Documents'),
                                 ('İndirilenler',Path.home()/'Downloads')):
            if directory.is_dir():
                places[label]=directory
        import os
        if os.name=='nt':
            for letter in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ':
                drive=Path(letter+':'+chr(92))
                if drive.is_dir():places[letter+':']=drive
        shortcut=tk.StringVar(master=area)
        chooser=ttk.Combobox(area,textvariable=shortcut,values=list(places),
                             state='readonly',width=24)
        chooser.pack(anchor='w',pady=(4,5))
        listing = tk.Listbox(area, height=12, exportselection=False)
        listing.pack(fill='both', expand=True, pady=6)
        ttk.Entry(area, textvariable=pathname).pack(fill='x', pady=(4, 6))
        ttk.Label(area, textvariable=notice, wraplength=680).pack(anchor='w')
        items = []
        filetypes = list(kwargs.get('filetypes', []))
        type_names = [label for label, _spec in filetypes]
        selected_type = tk.StringVar(master=area, value=type_names[0] if type_names else '')
        if type_names:
            type_row = ttk.Frame(area)
            type_row.pack(fill='x', pady=(2, 6))
            ttk.Label(type_row, text='Dosya türü:').pack(side='left', padx=(0, 7))
            types = ttk.Combobox(type_row, textvariable=selected_type, values=type_names,
                                 state='readonly', width=26)
            types.pack(side='left')
        def patterns_for_type():
            if not filetypes:
                return []
            index = type_names.index(selected_type.get())
            spec = filetypes[index][1]
            return spec.split() if isinstance(spec, str) else list(spec)
        def refresh():
            listing.delete(0, 'end')
            items.clear()
            location.set(str(folder[0]))
            if folder[0].parent != folder[0]:
                items.append(('..', folder[0].parent, True))
            try:
                entries = sorted(folder[0].iterdir(), key=lambda p: (not p.is_dir(), p.name.casefold()))
                for path in entries:
                    if path.is_dir():
                        items.append((path.name+'/', path, True))
                    elif (not patterns_for_type() or
                          any(fnmatch.fnmatch(path.name.lower(), pat.lower())
                              for pat in patterns_for_type())):
                        items.append((path.name, path, False))
                for label, path, is_dir in items:
                    listing.insert('end', ('📁 ' if is_dir else '📄 ')+label)
                notice.set('')
            except OSError as exc:
                notice.set('Klasör açılamadı: '+str(exc))
        def highlight(event=None):
            selected = listing.curselection()
            if selected:
                _label, path, is_dir = items[selected[0]]
                if not is_dir:
                    pathname.set(path.name)
        def activate(event=None, complete_file=False):
            selected = listing.curselection()
            if not selected:
                return
            _label, path, is_dir = items[selected[0]]
            if is_dir:
                folder[0] = path
                pathname.set('')
                refresh()
            else:
                pathname.set(path.name)
                if complete_file:
                    finish(True)
        def finish(ok):
            if not ok:
                completed.set(True)
                return
            raw = pathname.get().strip()
            if not raw:
                notice.set('Dosya adını veya yolunu girin.')
                return
            candidate = Path(raw).expanduser()
            if not candidate.is_absolute():
                candidate = folder[0]/candidate
            suffix = kwargs.get('defaultextension', '')
            allowed_suffixes = []
            if save and filetypes:
                for pattern in patterns_for_type():
                    if pattern.startswith('*.') and '*' not in pattern[2:] and '?' not in pattern:
                        allowed_suffixes.append(pattern[1:].lower())
                if allowed_suffixes:
                    suffix = allowed_suffixes[0]
            if save and suffix and not candidate.suffix:
                candidate = candidate.with_suffix(suffix)
            if save and allowed_suffixes and candidate.suffix.lower() not in allowed_suffixes:
                notice.set('Dosya uzantısı seçilen türle uyuşmuyor. '
                           'Dosya adını veya dosya türünü değiştirin.')
                return
            if not save and (not candidate.is_file()):
                notice.set('Dosya bulunamadı: '+str(candidate))
                return
            if save and not candidate.parent.is_dir():
                notice.set('Hedef klasör bulunamadı: '+str(candidate.parent))
                return
            if save and candidate.exists():
                if not candidate.is_file():
                    notice.set('Bu yol bir dosya değil: '+str(candidate))
                    return
                if not messagebox.askyesno(
                        'Üzerine yazma onayı',
                        'Bu dosya zaten var. Üzerine yazılsın mı?\n'+str(candidate),
                        parent=temporary or area):
                    return
            result[0] = str(candidate)
            completed.set(True)
        def choose_place(event=None):
            target=places.get(shortcut.get())
            if target is not None:
                folder[0]=target
                refresh()
        chooser.bind('<<ComboboxSelected>>',choose_place)
        if type_names:
            types.bind('<<ComboboxSelected>>',lambda event:refresh())
        listing.bind('<<ListboxSelect>>',highlight)
        listing.bind('<Double-1>',lambda event:activate(event,complete_file=True))
        listing.bind('<Return>',lambda event:activate(event,complete_file=True))
        ttk.Button(area, text='Seçilen klasöre gir / Dosyayı seç', command=activate).pack(anchor='w')
        row = ttk.Frame(area)
        row.pack(anchor='e', pady=5)
        ttk.Button(row, text='Vazgeç', command=lambda:finish(False)).pack(side='left', padx=5)
        ttk.Button(row, text='Kaydet' if save else 'Aç', command=lambda:finish(True)).pack(side='left')
        area.bind('<Destroy>', lambda event:completed.set(True) if event.widget is area else None, add='+')
        refresh()
        area.wait_variable(completed)
        _dismiss(area, temporary)
        return result[0] or ''

    def askopenfilename(self, **kwargs):
        return self._choose(save=False, **kwargs)

    def asksaveasfilename(self, **kwargs):
        return self._choose(save=True, **kwargs)


filedialog = _FileDialog()
