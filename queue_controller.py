"""Tk queue controller for Playlist Studio background jobs.

Owns job submission, background execution, pause/cancel and queue presentation.
The hosting App owns its widgets, account state and lifecycle.
"""
import queue
import tkinter as tk
from tkinter import ttk
from embedded_dialogs import messagebox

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
                # The UI callback is part of completion: if it fails, App.safe
                # must report the error rather than a later "Tamamlandı".
                def finish(value=value,done=done,title=title,account=account):
                    if getattr(self,'closing',False) or getattr(self,'closed',False):
                        return
                    if account!=self.store.account:
                        raise ValueError('Hesap değişti; '+title+' sonucunu yeni hesaba uygulamadık.')
                    try:
                        done(value)
                    except Exception as exc:
                        raise RuntimeError('İşlem sonucu gösterilemedi ('+title+'): '+str(exc)) from exc
                    self.status.set('Tamamlandı: '+title)
                self.post(finish)
            except Cancelled:
                self.post(lambda title=title:self.status.set('İptal edildi: '+title+' · Tamamlanan adımlar kaydedildi.'))
            except Exception as exc:
                self.post(lambda error=str(exc),title=title:messagebox.showerror('İşlem durdu: '+title,error))
                self.post(lambda error=str(exc),title=title:self.status.set('Hata · '+title+' · '+error))
            finally:
                self.active=False;self.active_title='';self.jobs.task_done();self.post(self.refresh_local)

    def queue_snapshot(self):
        """Read-only queue state for the Tk main thread; no job is consumed."""
        with self.jobs.mutex:
            pending=[job[0] for job in self.jobs.queue if job is not None]
        active=bool(self.active)
        control=self.api.control
        paused=active and control.paused.is_set()
        cancelling=active and control.cancelled.is_set()
        if cancelling:
            state='İptal bekleniyor'
        elif paused:
            state='Duraklatıldı'
        elif active:
            state='Çalışıyor'
        elif pending:
            state='Bekliyor'
        else:
            state='Hazır'
        return {'state':state,'active':self.active_title if active else None,
                'pending':pending,'paused':paused,'cancelling':cancelling}

    @staticmethod
    def queue_lines(snapshot):
        """Pure presentation: no queue access, no mutation."""
        active=snapshot.get('active')
        state=snapshot.get('state','Hazır')
        pending=snapshot.get('pending') or []
        lines=[state+' · '+active if active else
               'Sıradaki işler' if pending else 'Etkin iş yok']
        lines.extend('Bekliyor %s · %s'%(index,title) for index,title in enumerate(pending,1))
        if not active and not pending:lines.append('Bekleyen iş yok')
        return lines

    @staticmethod
    def retained_queue_selection(previous, current, selected_indices):
        """Only retain an identical row at its old position; duplicates stay distinct."""
        return [i for i in selected_indices
                if 0<=i<len(previous) and i<len(current) and previous[i]==current[i]]

    def show_queue(self):
        existing=getattr(self,'queue_window',None)
        if existing is not None:
            try:
                if existing.winfo_exists():
                    self.notebook.select(existing)
                    existing.focus_set()
                    return
            except tk.TclError:pass
        window=self.open_inline_panel('İşlem Merkezi');self.queue_window=window
        window.bind('<Escape>',lambda event:window.destroy())
        header=ttk.Frame(window,padding=(16,14));header.pack(fill='x')
        ttk.Label(header,text='İşlem Merkezi',style='Title.TLabel').pack(anchor='w')
        summary=tk.StringVar(value='İşlem durumu okunuyor…')
        ttk.Label(header,textvariable=summary,style='Muted.TLabel').pack(anchor='w',pady=(5,0))
        listing=tk.Listbox(window,height=11,exportselection=False)
        listing.pack(fill='both',expand=True,padx=16,pady=8)
        controls=ttk.Frame(window,padding=(16,4));controls.pack(fill='x')
        controls.columnconfigure(0,weight=1)
        controls.columnconfigure(1,weight=1)
        pause_button=ttk.Button(controls,text='Duraklat / Devam et',command=self.pause)
        pause_button.grid(row=0,column=0,sticky='ew',padx=(0,4),pady=3)
        cancel_button=ttk.Button(controls,text='İptal et',command=self.cancel)
        cancel_button.grid(row=0,column=1,sticky='ew',padx=(4,0),pady=3)
        clear_button=ttk.Button(controls,text='Bekleyenleri temizle',command=self.clear_pending)
        clear_button.grid(row=1,column=0,columnspan=2,sticky='ew',pady=3)
        ttk.Label(window,text='İptal, devam eden ağ isteği bittikten sonra uygulanır.',
                  style='Muted.TLabel').pack(anchor='w',padx=16,pady=(4,14))
        def refresh_list():
            try:
                if not window.winfo_exists():return
            except tk.TclError:return
            snapshot=self.queue_snapshot()
            count=len(snapshot['pending'])
            summary.set('%s · Bekleyen iş: %s'%(snapshot['state'],count))
            lines=self.queue_lines(snapshot)
            previous=tuple(listing.get(0,'end'))
            if previous!=tuple(lines):
                selected=self.retained_queue_selection(previous,lines,listing.curselection())
                listing.delete(0,'end')
                for line in lines:listing.insert('end',line)
                for index in selected:listing.selection_set(index)
            pause_button.configure(state='normal' if snapshot['active'] and not snapshot['cancelling'] else 'disabled',
                                   text='Devam et' if snapshot['paused'] else 'Duraklat')
            cancel_button.configure(state='normal' if snapshot['active'] or count else 'disabled')
            clear_button.configure(state='normal' if count else 'disabled')
            if not self.closed:window.after(350,refresh_list)
        refresh_list()

    def pause(self):
        if not self.active:return
        control=self.api.control
        if control.cancelled.is_set():
            self.status.set('İptal bekleniyor; işlem yeniden duraklatılamaz.')
            return
        paused=control.paused
        if paused.is_set():paused.clear();self.status.set('Devam ediyor: '+self.active_title)
        else:paused.set();self.status.set('Duraklatıldı: '+self.active_title+' · Devam eden istek tamamlanınca bekleyecek.')

    def clear_pending(self):
        """Remove queued work without cancelling the currently running action."""
        removed=0
        with self.jobs.mutex:
            # Keep shutdown sentinel intact so closing the app can finish.
            pending=[job for job in self.jobs.queue if job is not None]
            removed=len(pending)
            if removed:
                kept=[job for job in self.jobs.queue if job is None]
                self.jobs.queue.clear()
                self.jobs.queue.extend(kept)
                self.jobs.unfinished_tasks-=removed
                if self.jobs.unfinished_tasks==0:self.jobs.all_tasks_done.notify_all()
                self.jobs.not_full.notify_all()
        self.status.set('%s bekleyen iş kaldırıldı; çalışan iş etkilenmedi.'%removed)
        return removed

    def cancel(self):
        self.api.control.cancelled.set();self.api.control.paused.clear()
        # Cancel queued jobs, but never consume the shutdown sentinel.
        # All queue bookkeeping stays under its mutex, as with clear_pending.
        with self.jobs.mutex:
            pending=[job for job in self.jobs.queue if job is not None]
            removed=len(pending)
            if removed:
                sentinels=[job for job in self.jobs.queue if job is None]
                self.jobs.queue.clear()
                self.jobs.queue.extend(sentinels)
                self.jobs.unfinished_tasks-=removed
                if self.jobs.unfinished_tasks==0:self.jobs.all_tasks_done.notify_all()
                self.jobs.not_full.notify_all()
        if getattr(self,'active',False):
            self.status.set('İptal istendi: '+getattr(self,'active_title','İşlem')+' · %s bekleyen iş kaldırıldı.'%removed)
        else:
            self.status.set('%s bekleyen iş kaldırıldı; çalışan iş yok.'%removed)

