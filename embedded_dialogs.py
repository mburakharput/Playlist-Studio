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


def _host(title, parent=None):
    app = _active_app
    if app is None or getattr(app, 'closed', False):
        return None, None
    if parent is not None:
        try:
            if parent.winfo_exists() and parent is getattr(app, '_inline_panel', None):
                return parent, None
        except tk.TclError:
            pass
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
    ttk.Label(area, text=str(message), wraplength=680, justify='left').pack(
        fill='x', anchor='w', pady=(7, 12))
    return area, temporary


def _dismiss(area, temporary):
    if area.winfo_exists():
        area.destroy()
    if temporary is not None and temporary.winfo_exists():
        temporary.destroy()


class _MessageBox:
    def _notify(self, title, message, parent=None, **kwargs):
        area, temporary = _dialog_area(title, message, parent=parent)
        ttk.Button(area, text='Kapat', command=lambda: _dismiss(area, temporary)).pack(anchor='e')
        _active_app.status.set(str(title)+' · '+str(message).replace('\n', ' '))
        return 'ok'

    def showinfo(self, title, message, **kwargs):
        return self._notify(title, message, **kwargs)

    def showwarning(self, title, message, **kwargs):
        return self._notify(title, message, **kwargs)

    def showerror(self, title, message, **kwargs):
        return self._notify(title, message, **kwargs)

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
