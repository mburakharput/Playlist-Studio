import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock
from organizer import Organizer, classify, name_category
from library import Library
from spotify import SpotifyError, Cancelled
from storage import Store
from test_library import FakeAPI, track


class ClassificationTests(unittest.TestCase):
    def test_energetic_dance_track(self):self.assertEqual(classify({'tempo':125,'energy':.85,'danceability':.8})['category'],'Hareketli')
    def test_gentle_track(self):self.assertEqual(classify({'tempo':75,'energy':.2})['category'],'Slow')
    def test_fast_bpm_alone_is_not_moving(self):self.assertEqual(classify({'tempo':160,'energy':.18})['category'],'Slow')
    def test_intermediate_is_reviewed(self):self.assertEqual(classify({'tempo':98,'energy':.56})['category'],'Arada')
    def test_missing_or_malformed_is_unknown(self):
        for value in ({},{'tempo':110},{'tempo':float('nan'),'energy':.8},{'tempo':True,'energy':.6},{'tempo':110,'energy':3}):
            with self.subTest(value=value):self.assertEqual(classify(value)['category'],'Belirsiz')
    def test_conflicting_name_is_not_destination(self):self.assertIsNone(name_category('Hareketli ve Slow karışık'))


class OrganizerTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(dir=Path.cwd());self.store=Store(Path(self.tmp.name)/'data.db');self.api=FakeAPI();self.api.user_id='me'
        self.lib=Library(self.api,self.store);self.organizer=Organizer(self.lib)
    def tearDown(self):self.store.close();self.tmp.cleanup()
    def report(self):return {'id':'report','source':'source','account':self.store.account,'rows':[{'track':track(1),'category':'Hareketli','reason':'metadata','manual':False}],'status':'Tamamlandı'}

    def test_scan_requests_features_and_never_mutates_playlist(self):
        self.api.request=Mock(return_value={'audio_features':[{'uri':'spotify:track:1','tempo':125,'energy':.8},{'uri':'spotify:track:2','tempo':75,'energy':.2}]})
        report=self.organizer.scan('source')
        self.assertEqual([r['category'] for r in report['rows']],['Hareketli','Slow'])
        self.assertEqual(self.api.request.call_count,1);self.assertIn('/audio-features?',self.api.request.call_args.args[0])
        self.assertIsNone(self.store.get('label','spotify:track:1'))

    def test_manual_preference_wins(self):
        self.store.put('label','spotify:track:1',{'category':'Slow'})
        result=self.organizer.proposal(track(1),{'tempo':130,'energy':.99},'Dengeli')
        self.assertEqual(result['category'],'Slow');self.assertTrue(result['manual'])

    def test_denied_features_stop_further_calls_and_explain(self):
        self.api.lists['source']=[track(i) for i in range(205)]
        self.api.request=Mock(side_effect=SpotifyError('denied',403))
        report=self.organizer.scan('source')
        self.assertEqual(self.api.request.call_count,1)
        self.assertEqual(len(report['rows']),205)
        self.assertTrue(all(r['category']=='Belirsiz' for r in report['rows']));self.assertIn('sağlamıyor',report['notice'])

    def test_null_features_are_not_assigned_to_another_track(self):
        self.api.request=Mock(return_value={'audio_features':[None,{'uri':'spotify:track:2','tempo':75,'energy':.2},{'uri':'spotify:track:unrelated','tempo':130,'energy':.8}]})
        report=self.organizer.scan('source');self.assertEqual(report['rows'][0]['category'],'Belirsiz');self.assertEqual(report['rows'][1]['category'],'Slow')

    def test_batches_and_cache(self):
        self.api.lists['source']=[track(i) for i in range(101)];self.api.request=Mock(return_value={'audio_features':[]})
        self.organizer.scan('source');self.assertEqual(self.api.request.call_count,2)
        self.store.put('audio-feature','spotify:track:0',{'tempo':120,'energy':.8,'expires_at':9999999999})
        self.api.lists['source']=[track(0)];self.api.request.reset_mock()
        self.assertEqual(self.organizer.scan('source')['rows'][0]['category'],'Hareketli');self.api.request.assert_not_called()

    def test_failure_saves_partial_report(self):
        self.api.lists['source']=[track(i) for i in range(101)]
        self.api.request=Mock(side_effect=[{'audio_features':[]},RuntimeError('offline')])
        with self.assertRaises(RuntimeError):self.organizer.scan('source')
        report=self.store.list('organizer-report')[0][1]
        self.assertEqual(len(report['rows']),100);self.assertIn('Durdu',report['status'])

    def test_explicit_category_beats_title_and_source_excluded(self):
        self.store.put('playlist-meta','correct',{'category':'Hareketli'})
        playlists=[{'id':'source','name':'Hareketli'},{'id':'name','name':'Hareketli mix'},{'id':'correct','name':'Benim listem'}]
        result=self.organizer.recommendations(self.report(),'Hareketli',playlists)
        self.assertEqual([r['playlist']['id'] for r in result],['correct','name'])

    def test_wrong_owner_and_conflicting_category_not_suggested(self):
        self.store.put('playlist-meta','opposite',{'category':'Slow'})
        result=self.organizer.recommendations(self.report(),'Hareketli',[{'id':'other','name':'Hareketli','owner':{'id':'other'}},{'id':'opposite','name':'Hareketli'}])
        self.assertEqual(result,[])

    def test_no_destination_does_not_create_playlist(self):
        self.api.create=Mock()
        self.assertEqual(self.organizer.recommendations(self.report(),'Hareketli',[{'id':'x','name':'Karışık'}]),[])
        self.api.create.assert_not_called()

    def test_existing_destination_copies_and_saves_accepted_labels(self):
        self.organizer.accept_group(self.report(),'Hareketli',target='target')
        self.assertEqual(len(self.api.lists['source']),2)
        self.assertEqual(self.lib.label('spotify:track:1')['source'],'auto')

    def test_explicit_new_destination_is_created_with_category(self):
        self.organizer.accept_group(self.report(),'Hareketli',new_name='Yeni hareketli')
        self.assertIn('Yeni hareketli',self.api.lists);self.assertEqual(self.lib.expected('Yeni hareketli'),'Hareketli')

    def test_unknown_cannot_be_auto_applied(self):
        report=self.report();report['rows'][0]['category']='Belirsiz'
        with self.assertRaises(ValueError):self.organizer.accept_group(report,'Belirsiz',new_name='New')
        self.assertFalse(self.api.writes)

    def test_move_only_when_explicit(self):
        self.organizer.accept_group(self.report(),'Hareketli',target='target',move=True)
        self.assertEqual([t['id'] for t in self.api.lists['source']],['2'])

    def test_changed_manual_label_is_not_overwritten(self):
        self.store.put('label','spotify:track:1',{'category':'Slow','source':'manual'})
        with self.assertRaises(ValueError):self.organizer.accept_group(self.report(),'Hareketli',target='target')
        self.assertFalse(self.api.writes)

    def test_explicit_manual_correction_is_allowed(self):
        self.store.put('label','spotify:track:1',{'category':'Slow','source':'manual'})
        report=self.report();report['rows'][0]['manual']=True;self.organizer.save_labels(report,report['rows'])
        self.assertEqual(self.lib.label('spotify:track:1')['category'],'Hareketli')

    def test_report_account_change_blocks_apply(self):
        report=self.report();self.store.account='other'
        with self.assertRaises(ValueError):self.organizer.accept_group(report,'Hareketli',new_name='New')
        self.assertFalse(self.api.writes)

if __name__=='__main__':unittest.main()
