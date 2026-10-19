import importlib.util
import threading
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

spec = importlib.util.spec_from_file_location('manager33', Path(__file__).with_name('spotify_playlist_manager_v3.3.py'))
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

def row(uri, status='Guclu eslesme'):
    return ('OK', 'Artist', 'Title', 'Artist', 'Title', '100', status, uri)

def app():
    a = m.App.__new__(m.App)
    a.tok = 'fake'
    a.busy = False
    a.scan_playlist_id = 'original'
    a.scan_generation = 0
    a.scan_cancel = threading.Event()
    a.scanning = False
    a.all_display_rows = []
    a.last_added = ['spotify:track:previous']
    a.last_playlist_id = 'original'
    a.post = lambda f: f()
    a.apply_filter = Mock()
    a.cancel_button = Mock()
    a.st = Mock()
    for name in ('card_total', 'card_have', 'card_good', 'card_check', 'card_missing'):
        setattr(a, name, Mock())
    a.playlist = lambda: {'id': 'original', 'name': 'My playlist'}
    return a

class SafetyTests(unittest.TestCase):
    def test_wrong_target_cannot_add(self):
        a = app(); a.playlist = lambda: {'id': 'different', 'name': 'Other'}
        a.bg = Mock()
        with patch.object(m.messagebox, 'showwarning') as warning:
            a.add()
        a.bg.assert_not_called(); warning.assert_called_once()

    def test_playlist_change_invalidates_and_cancels(self):
        a = app(); a.all_display_rows = [row('spotify:track:a')]
        a.playlist_changed()
        self.assertTrue(a.scan_cancel.is_set())
        self.assertIsNone(a.scan_playlist_id)
        self.assertEqual(a.all_display_rows, [])
        self.assertEqual(a.scan_generation, 1)

    def test_existing_and_duplicate_inputs_are_skipped(self):
        a = app(); a.all_display_rows = [row('spotify:track:a'), row('spotify:track:b')]
        a.playlist_items = lambda p: [{'uri': 'spotify:track:a'}]
        with patch.object(m, 'api') as api, patch.object(m.messagebox, 'showinfo'):
            a._add('original', ['spotify:track:a', 'spotify:track:b', 'spotify:track:b'])
        self.assertEqual(api.call_count, 1)
        self.assertEqual(api.call_args.args[3], {'uris': ['spotify:track:b']})
        self.assertEqual(a.last_added, ['spotify:track:b'])
        self.assertTrue(all(z[0] == '' and z[6] == 'Zaten var' for z in a.all_display_rows))
        a.card_have.set.assert_called_with('Mevcut: 2')

    def test_repeated_add_does_not_write_or_erase_undo(self):
        a = app(); a.playlist_items = lambda p: [{'uri': 'spotify:track:a'}]
        with patch.object(m, 'api') as api, patch.object(m.messagebox, 'showinfo'):
            a._add('original', ['spotify:track:a'])
        api.assert_not_called()
        self.assertEqual(a.last_added, ['spotify:track:previous'])

    def test_partial_failure_updates_only_successful_batch(self):
        a = app(); a.playlist_items = lambda p: []
        uris = ['spotify:track:' + str(i) for i in range(101)]
        a.all_display_rows = [row(u) for u in uris]
        with patch.object(m, 'api', side_effect=[{}, RuntimeError('offline')]):
            with self.assertRaisesRegex(RuntimeError, 'offline'): a._add('original', uris)
        self.assertEqual(a.last_added, uris[:100])
        self.assertTrue(all(z[6] == 'Zaten var' for z in a.all_display_rows[:100]))
        self.assertEqual(a.all_display_rows[100][6], 'Guclu eslesme')

    def test_failed_preflight_keeps_undo_and_does_not_write(self):
        a = app(); a.playlist_items = Mock(side_effect=RuntimeError('offline'))
        with patch.object(m, 'api') as api:
            with self.assertRaises(RuntimeError): a._add('original', ['spotify:track:a'])
        api.assert_not_called(); self.assertEqual(a.last_added, ['spotify:track:previous'])

    def test_cancel_keeps_completed_rows(self):
        a = app()
        def search(*args):
            a.cancel_scan()
            return [{'uri':'spotify:track:a','name':'Title','artists':[{'name':'Artist'}]}]
        a.scanning = True
        with patch.object(m, 'api', return_value={'items': []}), patch.object(m, 'search_candidates', side_effect=search) as search_mock:
            a._scan({'id':'original'}, [('Artist','Title'), ('Artist','Other')])
        self.assertEqual(search_mock.call_count, 1)
        self.assertEqual(len(a.all_display_rows), 1)
        self.assertEqual(a.scan_playlist_id, 'original')
        self.assertFalse(a.scanning)
        self.assertIn('iptal', a.st.set.call_args.args[0])

    def test_cancel_during_playlist_pagination_stops_next_request(self):
        a = app()
        def response(*args):
            a.scan_cancel.set()
            return {'items': [], 'next': 'next-page'}
        with patch.object(m, 'api', side_effect=response) as api, patch.object(m, 'search_candidates') as search:
            a._scan({'id':'original'}, [('Artist','Title')])
        self.assertEqual(api.call_count, 1); search.assert_not_called()
        self.assertEqual(a.all_display_rows, [])

    def test_playlist_change_during_scan_discards_old_results(self):
        a = app()
        with patch.object(m, 'api', return_value={'items': []}), patch.object(m, 'search_candidates', side_effect=lambda *args: (a.playlist_changed() or [])):
            a._scan({'id':'original'}, [('Artist','Title')])
        self.assertIsNone(a.scan_playlist_id); self.assertEqual(a.all_display_rows, [])

    def test_failed_scan_keeps_completed_rows(self):
        a = app()
        with patch.object(m, 'api', return_value={'items': []}), patch.object(m, 'search_candidates', side_effect=[[], RuntimeError('offline')]), patch.object(m.messagebox, 'showerror') as error:
            a._scan({'id':'original'}, [('A','One'), ('A','Two')])
        self.assertEqual(len(a.all_display_rows), 1); error.assert_called_once()
        self.assertFalse(a.scanning)

    def test_updates_do_not_affect_another_playlist(self):
        a = app(); a.all_display_rows = [row('spotify:track:a')]
        a.mark_existing('different', {'spotify:track:a'})
        self.assertEqual(a.all_display_rows[0][6], 'Guclu eslesme')

    def test_busy_add_does_not_start(self):
        a = app(); a.busy = True; a.playlist = Mock(); a.add()
        a.playlist.assert_not_called()

    def test_cancel_prevents_fallback_search(self):
        cancel = threading.Event()
        def response(*args):
            cancel.set()
            return {'tracks': {'items': []}}
        with patch.object(m, 'api', side_effect=response) as api:
            self.assertEqual(m.search_candidates('Artist', 'Title', 'fake', cancel), [])
        self.assertEqual(api.call_count, 1)

    def test_delayed_worker_cannot_restore_changed_playlist(self):
        a = app(); generation = a.scan_generation
        a.playlist_changed()
        with patch.object(m, 'api') as api:
            a._scan({'id': 'original'}, [('Artist', 'Title')], generation)
        api.assert_not_called()
        self.assertIsNone(a.scan_playlist_id)

    def test_repeated_operation_only_posts_once(self):
        a = app(); stored = set()
        a.playlist_items = lambda p: [{'uri': u} for u in stored]
        def write(url, token, method, payload): stored.update(payload['uris'])
        with patch.object(m, 'api', side_effect=write) as api, patch.object(m.messagebox, 'showinfo'):
            a._add('original', ['spotify:track:a'])
            a._add('original', ['spotify:track:a'])
        self.assertEqual(api.call_count, 1)

    def test_undo_clears_stale_comparison(self):
        a = app(); a.bg = lambda f: f()
        with patch.object(m.messagebox, 'askyesno', return_value=True), patch.object(m.messagebox, 'showinfo'), patch.object(m, 'api'):
            a.undo_last()
        self.assertIsNone(a.scan_playlist_id)
        self.assertEqual(a.last_added, [])

if __name__ == '__main__':
    unittest.main(verbosity=2)
