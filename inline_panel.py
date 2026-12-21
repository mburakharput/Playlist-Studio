"""Embedded operation pages for the single-window Tk workspace."""
import tkinter as tk
from tkinter import ttk


class InlinePanel(ttk.Frame):
    """A temporary Notebook page that returns to its source when closed."""

    def __init__(self, notebook, title):
        super().__init__(notebook, padding=12)
        self.notebook = notebook
        self._destroyed = False
        self.return_tab = notebook.select()
        notebook.add(self, text=title)
        notebook.select(self)
        header = ttk.Frame(self)
        header.pack(fill='x', pady=(0, 9))
        header.columnconfigure(0, weight=1)
        ttk.Label(header, text=title, style='Title.TLabel',
                  wraplength=440).grid(row=0, column=0, sticky='w', padx=(0, 8))
        ttk.Button(header, text='← Geri / Kapat',
                   command=self.destroy).grid(row=0, column=1, sticky='e')
        self.bind('<Escape>', lambda event: self.destroy())

    def destroy(self):
        if self._destroyed:return
        self._destroyed = True
        notebook = self.notebook
        try:
            if self.winfo_exists():
                is_current = notebook.select() == str(self)
                if str(self) in notebook.tabs():
                    notebook.forget(self)
                if is_current and self.return_tab in notebook.tabs():
                    notebook.select(self.return_tab)
        except tk.TclError:
            # Parent notebook may already be shutting down.
            pass
        super().destroy()
