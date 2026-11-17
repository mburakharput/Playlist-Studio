"""Queue shutdown guards without a GUI or live Spotify session."""
import queue
import threading
import unittest
from types import SimpleNamespace

from app import App


class QueueShutdownTests(unittest.TestCase):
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
