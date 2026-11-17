"""Queue shutdown guards without a GUI or live Spotify session."""
import queue
import threading
import unittest
from types import SimpleNamespace

from app import App
from queue_controller import QueueController


class QueueShutdownTests(unittest.TestCase):
    def test_app_inherits_extracted_queue_controller(self):
        self.assertTrue(issubclass(App, QueueController))
        for method in ('post','drain','submit','worker','show_queue','pause','cancel'):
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

    def test_submit_refuses_new_job_while_closing(self):
        for closing, closed in ((True, False), (False, True)):
            with self.subTest(closing=closing, closed=closed):
                fake = SimpleNamespace(closing=closing, closed=closed,
                                       api=SimpleNamespace(user_id='synthetic'),
                                       jobs=queue.Queue(), store=SimpleNamespace(account='offline'))
                with self.assertRaises(ValueError):
                    App.submit(fake, 'new task', lambda: None, connected=False)
                self.assertTrue(fake.jobs.empty())

    def test_closed_worker_marks_dequeued_job_finished(self):
        jobs = queue.Queue()
        jobs.put(('work', lambda: None, lambda _: None, 'offline'))
        fake = SimpleNamespace(jobs=jobs, closed=True)
        App.worker(fake)
        self.assertEqual(jobs.unfinished_tasks, 0)


if __name__ == '__main__':
    unittest.main()
