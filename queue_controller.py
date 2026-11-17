"""Tk queue controller for Playlist Studio background jobs.

Owns job submission, background execution, pause/cancel and queue presentation.
The hosting App owns its widgets, account state and lifecycle.
"""
import queue
import tkinter as tk
from tkinter import ttk, messagebox

from spotify import Control, Cancelled


class QueueController:
    def post(self, fn):self.events.put(fn)

    def drain(self):
        if self.closed:return
        try:
            while True:self.safe(self.events.get_nowait())
        except queue.Empty:pass
        self.drain_after=self.root.after(80,self.drain)

    def submit(self, title, fn, done=lambda result:None, connected=True):
        if self.closing or self.closed:raise ValueError('Uygulama kapatılırken yeni işlem başlatılamaz.')
        if connected and not self.api.user_id:raise ValueError('Önce Spotify’a bağlanın veya Ayarlar’dan kayıtlı oturumu açın.')
        self.jobs.put((title,fn,done,self.store.account))
        self.status.set('%s · Kuyruktaki iş: %s'%(title,self.jobs.qsize()))

    def worker(self):
        while True:
            job=self.jobs.get()
            if job is None:self.jobs.task_done();return
            title,fn,done,account=job
            if self.closed:
                self.jobs.task_done()
                return
            self.active=True;self.active_title=title;self.api.control=Control()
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
                self.post(lambda error=str(exc):self.status.set('Hata · '+error))
            finally:
                self.active=False;self.active_title='';self.jobs.task_done();self.post(self.refresh_local)

    def show_queue(self):
        window=tk.Toplevel(self.root);window.title('İş kuyruğu');window.geometry('520x360');window.transient(self.root)
        ttk.Label(window,text='Etkin ve bekleyen işler',style='Title.TLabel').pack(anchor='w',padx=16,pady=(16,8))
        listing=tk.Listbox(window,height=10,exportselection=False);listing.pack(fill='both',expand=True,padx=16,pady=8)
        note=ttk.Label(window,text='İptal, çalışan ağ isteği tamamlandıktan sonra uygulanır.',style='Muted.TLabel');note.pack(anchor='w',padx=16,pady=(0,12))
        def refresh_list():
            try:
                if not window.winfo_exists():return
            except tk.TclError:return
            listing.delete(0,'end')
            listing.insert('end','Çalışıyor · '+self.active_title if self.active else 'Etkin iş yok')
            with self.jobs.mutex:pending=[job[0] for job in self.jobs.queue if job is not None]
            for index,title in enumerate(pending,1):listing.insert('end','Bekliyor %s · %s'%(index,title))
            if not self.closed:window.after(350,refresh_list)
        refresh_list()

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

