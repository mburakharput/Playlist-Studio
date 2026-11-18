"""Queue shutdown guards without a GUI or live Spotify session."""
import queue
import threading
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from app import App
from spotify import Cancelled
from queue_controller import QueueController


class QueueShutdownTests(unittest.TestCase):
    def test_app_inherits_extracted_queue_controller(self):
        self.assertTrue(issubclass(App, QueueController))
        for method in ('post','drain','submit','worker','show_queue','queue_snapshot','queue_lines','retained_queue_selection','pause','cancel','clear_pending'):
            with self.subTest(method=method):
                self.assertIs(getattr(App, method), getattr(QueueController, method))

    def test_cancel_removes_pending_jobs_and_balances_queue(self):
        jobs = queue.Queue()
        jobs.put(('first', lambda: None, lambda _: None, 'offline'))
        jobs.put(('second', lambda: None, lambda _: None, 'offline'))
        control = SimpleNamespace(cancelled=threading.Event(), paused=threading.Event())
        status = SimpleNamespace(set=lambda _: None)
        fake = SimpleNamespace(api=SimpleNamespace(control=control), jobs=jobs, status=status)
        App.cancel(fake)
        self.assertTrue(control.cancelled.is_set())
        self.assertTrue(jobs.empty())
        self.assertEqual(jobs.unfinished_tasks, 0)

    def test_cancel_preserves_shutdown_sentinel_and_queue_accounting(self):
        jobs=queue.Queue()
        jobs.put(('queued',lambda:None,lambda _:None,'offline'))
        jobs.put(None)
        control=SimpleNamespace(cancelled=threading.Event(),paused=threading.Event())
        control.paused.set()
        statuses=[]
        fake=SimpleNamespace(jobs=jobs,api=SimpleNamespace(control=control),
                             status=SimpleNamespace(set=statuses.append))
        App.cancel(fake)
        self.assertTrue(control.cancelled.is_set())
        self.assertFalse(control.paused.is_set())
        self.assertEqual(jobs.unfinished_tasks,1)
        self.assertIsNone(jobs.get_nowait())
        jobs.task_done()
        self.assertEqual(jobs.unfinished_tasks,0)
        self.assertIn('1 bekleyen iş',statuses[-1])

    def test_cancel_with_only_shutdown_sentinel_is_safe(self):
        jobs=queue.Queue()
        jobs.put(None)
        control=SimpleNamespace(cancelled=threading.Event(),paused=threading.Event())
        fake=SimpleNamespace(jobs=jobs,api=SimpleNamespace(control=control),
                             status=SimpleNamespace(set=lambda _:None))
        App.cancel(fake)
        self.assertIsNone(jobs.get_nowait())
        jobs.task_done()
        self.assertEqual(jobs.unfinished_tasks,0)

    def test_clear_pending_preserves_active_control_and_queue_accounting(self):
        jobs=queue.Queue()
        jobs.put(('first',lambda:None,lambda _:None,'offline'))
        jobs.put(('second',lambda:None,lambda _:None,'offline'))
        control=SimpleNamespace(cancelled=threading.Event(),paused=threading.Event())
        statuses=[]
        fake=SimpleNamespace(jobs=jobs,api=SimpleNamespace(control=control),
                             status=SimpleNamespace(set=statuses.append))
        self.assertEqual(App.clear_pending(fake),2)
        self.assertEqual(jobs.unfinished_tasks,0)
        self.assertTrue(jobs.empty())
        self.assertFalse(control.cancelled.is_set())
        self.assertFalse(control.paused.is_set())
        self.assertIn('2 bekleyen iş',statuses[-1])

    def test_clear_pending_preserves_shutdown_sentinel(self):
        jobs=queue.Queue()
        jobs.put(('queued',lambda:None,lambda _:None,'offline'))
        jobs.put(None)
        fake=SimpleNamespace(jobs=jobs,status=SimpleNamespace(set=lambda _:None))
        self.assertEqual(App.clear_pending(fake),1)
        self.assertIsNone(jobs.get_nowait())
        self.assertEqual(jobs.unfinished_tasks,1)
        jobs.task_done()
        self.assertEqual(jobs.unfinished_tasks,0)

    def test_clear_pending_empty_queue_is_safe(self):
        jobs=queue.Queue()
        statuses=[]
        fake=SimpleNamespace(jobs=jobs,status=SimpleNamespace(set=statuses.append))
        self.assertEqual(App.clear_pending(fake),0)
        self.assertIn('0 bekleyen iş',statuses[-1])

    def test_pause_ignores_cancelled_active_job(self):
        control=SimpleNamespace(cancelled=threading.Event(),paused=threading.Event())
        control.cancelled.set()
        messages=[]
        fake=SimpleNamespace(active=True,active_title='Sync',
                             api=SimpleNamespace(control=control),
                             status=SimpleNamespace(set=messages.append))
        App.pause(fake)
        self.assertFalse(control.paused.is_set())
        self.assertIn('İptal bekleniyor',messages[-1])

    def test_pause_resume_names_active_job(self):
        control=SimpleNamespace(cancelled=threading.Event(),paused=threading.Event())
        messages=[]
        fake=SimpleNamespace(active=True,active_title='Metadata',
                             api=SimpleNamespace(control=control),
                             status=SimpleNamespace(set=messages.append))
        App.pause(fake)
        self.assertTrue(control.paused.is_set())
        self.assertIn('Metadata',messages[-1])
        App.pause(fake)
        self.assertFalse(control.paused.is_set())
        self.assertIn('Metadata',messages[-1])

    def test_cancel_idle_status_does_not_claim_running_job(self):
        jobs=queue.Queue()
        jobs.put(('queued',lambda:None,lambda _:None,'offline'))
        control=SimpleNamespace(cancelled=threading.Event(),paused=threading.Event())
        messages=[]
        fake=SimpleNamespace(active=False,jobs=jobs,api=SimpleNamespace(control=control),
                             status=SimpleNamespace(set=messages.append))
        App.cancel(fake)
        self.assertIn('çalışan iş yok',messages[-1])
        self.assertEqual(jobs.unfinished_tasks,0)

    def test_queue_snapshot_is_non_destructive(self):
        jobs=queue.Queue()
        jobs.put(('first',lambda:None,lambda _:None,'offline'))
        jobs.put(('second',lambda:None,lambda _:None,'offline'))
        control=SimpleNamespace(paused=threading.Event(),cancelled=threading.Event())
        fake=SimpleNamespace(jobs=jobs,active=True,active_title='Active',
                             api=SimpleNamespace(control=control))
        snap=App.queue_snapshot(fake)
        self.assertEqual(snap['state'],'Çalışıyor')
        self.assertEqual(snap['active'],'Active')
        self.assertEqual(snap['pending'],['first','second'])
        self.assertEqual(jobs.qsize(),2)
        self.assertEqual(jobs.unfinished_tasks,2)
        control.paused.set()
        self.assertEqual(App.queue_snapshot(fake)['state'],'Duraklatıldı')
        control.cancelled.set()
        self.assertEqual(App.queue_snapshot(fake)['state'],'İptal bekleniyor')
        fake.active=False
        self.assertEqual(App.queue_snapshot(fake)['state'],'Bekliyor')
        self.assertEqual(jobs.qsize(),2)
        while not jobs.empty():
            jobs.get_nowait()
            jobs.task_done()
        self.assertEqual(App.queue_snapshot(fake)['state'],'Hazır')
        self.assertEqual(jobs.unfinished_tasks,0)

    def test_queue_snapshot_reports_waiting_when_no_active_job(self):
        jobs=queue.Queue()
        jobs.put(('queued',lambda:None,lambda _:None,'offline'))
        control=SimpleNamespace(paused=threading.Event(),cancelled=threading.Event())
        fake=SimpleNamespace(jobs=jobs,active=False,active_title='',
                             api=SimpleNamespace(control=control))
        snapshot=App.queue_snapshot(fake)
        self.assertEqual(snapshot['state'],'Bekliyor')
        self.assertEqual(snapshot['pending'],['queued'])
        self.assertEqual(jobs.unfinished_tasks,1)

    def test_snapshot_omits_shutdown_sentinel(self):
        jobs=queue.Queue()
        jobs.put(None)
        control=SimpleNamespace(paused=threading.Event(),cancelled=threading.Event())
        fake=SimpleNamespace(jobs=jobs,active=False,active_title='',
                             api=SimpleNamespace(control=control))
        self.assertEqual(App.queue_snapshot(fake)['pending'],[])
        self.assertEqual(jobs.unfinished_tasks,1)

    def test_queue_lines_empty_running_and_pending(self):
        self.assertEqual(App.queue_lines({'state':'Hazır','active':None,'pending':[]}),
                         ['Etkin iş yok','Bekleyen iş yok'])
        self.assertEqual(App.queue_lines({'state':'Duraklatıldı','active':'Download',
                                          'pending':['one','two']}),
                         ['Duraklatıldı · Download','Bekliyor 1 · one','Bekliyor 2 · two'])

    def test_queue_lines_displays_waiting_without_active_job(self):
        lines=App.queue_lines({'state':'Bekliyor','active':None,
                               'pending':['Import','Sync']})
        self.assertEqual(lines,['Sıradaki işler','Bekliyor 1 · Import',
                                'Bekliyor 2 · Sync'])
        self.assertNotIn('Etkin iş yok',lines)

    def test_queue_lines_does_not_mutate_snapshot(self):
        pending=['one']
        snapshot={'state':'Çalışıyor','active':'Task','pending':pending}
        self.assertEqual(App.queue_lines(snapshot),['Çalışıyor · Task','Bekliyor 1 · one'])
        self.assertEqual(pending,['one'])
        self.assertEqual(snapshot['active'],'Task')

    def test_selection_preservation_handles_duplicate_queue_titles(self):
        previous=['Etkin iş yok','Bekliyor 1 · Sync','Bekliyor 2 · Sync']
        self.assertEqual(App.retained_queue_selection(previous,list(previous),[2]),[2])
        self.assertEqual(App.retained_queue_selection(previous,
            ['Etkin iş yok','Bekliyor 1 · Other','Bekliyor 2 · Sync'],[1,2]),[2])
        self.assertEqual(App.retained_queue_selection(previous,previous[:2],[2]),[])
        self.assertEqual(App.retained_queue_selection(previous,previous,[-1,999]),[])

    def test_submit_refuses_new_job_while_closing(self):
        for closing, closed in ((True, False), (False, True)):
            with self.subTest(closing=closing, closed=closed):
                fake = SimpleNamespace(closing=closing, closed=closed,
                                       api=SimpleNamespace(user_id='synthetic'),
                                       jobs=queue.Queue(), store=SimpleNamespace(account='offline'))
                with self.assertRaises(ValueError):
                    App.submit(fake, 'new task', lambda: None, connected=False)
                self.assertTrue(fake.jobs.empty())

    def test_worker_completion_is_discarded_while_closing(self):
        for field in ('closing','closed'):
            with self.subTest(field=field):
                jobs=queue.Queue()
                received=[]
                jobs.put(('Refresh catalog',lambda:'old data',received.append,'offline'))
                jobs.put(None)
                callbacks=[]
                statuses=[]
                fake=SimpleNamespace(jobs=jobs,active=False,active_title='',
                                     api=SimpleNamespace(control=None),
                                     store=SimpleNamespace(account='offline'),
                                     status=SimpleNamespace(set=statuses.append),
                                     post=callbacks.append,refresh_local=lambda:None,
                                     closing=False,closed=False)
                App.worker(fake)
                setattr(fake,field,True)
                callbacks[1]()
                self.assertEqual(received,[])
                self.assertNotIn('Tamamlandı: Refresh catalog',statuses)
                self.assertEqual(jobs.unfinished_tasks,0)

    def test_worker_completion_rejects_account_switch_before_ui_callback(self):
        jobs=queue.Queue()
        jobs.put(('Load metadata',lambda:'old account data',
                  lambda value:received.append(value),'offline'))
        jobs.put(None)
        received=[]
        statuses=[]
        callbacks=[]
        store=SimpleNamespace(account='offline')
        fake=SimpleNamespace(jobs=jobs,closed=False,active=False,active_title='',
                             api=SimpleNamespace(control=None),store=store,
                             status=SimpleNamespace(set=statuses.append),
                             post=callbacks.append,refresh_local=lambda:None)
        App.worker(fake)
        store.account='different-account'
        with self.assertRaisesRegex(ValueError,'Hesap değişti'):
            callbacks[1]()
        self.assertEqual(received,[])
        self.assertFalse(any(message.startswith('Tamamlandı:') for message in statuses))
        self.assertEqual(jobs.unfinished_tasks,0)

    def test_worker_does_not_report_success_when_ui_callback_fails(self):
        jobs=queue.Queue()
        jobs.put(('Render result',lambda:'result',
                  lambda value:(_ for _ in ()).throw(ValueError('UI failed')),'offline'))
        jobs.put(None)
        messages=[]
        callbacks=[]
        fake=SimpleNamespace(jobs=jobs,closed=False,active=False,active_title='',
                             api=SimpleNamespace(control=None),
                             store=SimpleNamespace(account='offline'),
                             status=SimpleNamespace(set=messages.append),
                             post=callbacks.append,refresh_local=lambda:None)
        App.worker(fake)
        with self.assertRaisesRegex(RuntimeError,'İşlem sonucu gösterilemedi \\(Render result\\): UI failed'):
            callbacks[1]()
        self.assertFalse(any(message=='Tamamlandı: Render result' for message in messages))
        self.assertEqual(jobs.unfinished_tasks,0)

    def test_worker_reports_success_after_ui_callback(self):
        jobs=queue.Queue()
        received=[]
        jobs.put(('Render result',lambda:'result',received.append,'offline'))
        jobs.put(None)
        messages=[]
        callbacks=[]
        fake=SimpleNamespace(jobs=jobs,closed=False,active=False,active_title='',
                             api=SimpleNamespace(control=None),
                             store=SimpleNamespace(account='offline'),
                             status=SimpleNamespace(set=messages.append),
                             post=callbacks.append,refresh_local=lambda:None)
        App.worker(fake)
        callbacks[1]()
        self.assertEqual(received,['result'])
        self.assertEqual(messages[-1],'Tamamlandı: Render result')
        self.assertEqual(jobs.unfinished_tasks,0)

    def test_worker_error_mentions_failed_job_without_retry(self):
        jobs=queue.Queue()
        def fail():
            raise RuntimeError('synthetic network failure')
        jobs.put(('Playlist sync',fail,lambda result:None,'offline'))
        jobs.put(None)
        callbacks=[]
        status=SimpleNamespace(set=lambda value:None)
        control=SimpleNamespace(paused=threading.Event(),cancelled=threading.Event())
        fake=SimpleNamespace(jobs=jobs,closed=False,active=False,active_title='',
                             api=SimpleNamespace(control=control),
                             store=SimpleNamespace(account='offline'),
                             status=status,post=callbacks.append,
                             refresh_local=lambda:None)
        App.worker(fake)
        with patch('queue_controller.messagebox.showerror') as show:
            for callback in callbacks:callback()
        show.assert_called_once_with('İşlem durdu: Playlist sync','synthetic network failure')
        self.assertEqual(jobs.unfinished_tasks,0)

    def test_cancelled_worker_message_includes_job_title(self):
        jobs=queue.Queue()
        def cancelled_job():raise Cancelled()
        jobs.put(('Import backup',cancelled_job,lambda result:None,'offline'))
        jobs.put(None)
        callbacks=[]
        status_messages=[]
        fake=SimpleNamespace(jobs=jobs,closed=False,active=False,active_title='',
                             api=SimpleNamespace(control=None),
                             store=SimpleNamespace(account='offline'),
                             status=SimpleNamespace(set=status_messages.append),
                             post=callbacks.append,refresh_local=lambda:None)
        App.worker(fake)
        for callback in callbacks:callback()
        self.assertTrue(any('İptal edildi: Import backup' in message
                            for message in status_messages))
        self.assertEqual(jobs.unfinished_tasks,0)

    def test_closed_worker_marks_dequeued_job_finished(self):
        jobs = queue.Queue()
        jobs.put(('work', lambda: None, lambda _: None, 'offline'))
        fake = SimpleNamespace(jobs=jobs, closed=True)
        App.worker(fake)
        self.assertEqual(jobs.unfinished_tasks, 0)


if __name__ == '__main__':
    unittest.main()
