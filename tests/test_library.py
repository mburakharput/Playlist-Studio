import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock
from library import Library, compare, duplicate_report, filter_rule, parse_text, read_table, table_rows, write_table
from storage import Store
from spotify import Control, Cancelled


def track(i, title='Song', artist='Artist'):
    return {'uri':'spotify:track:'+str(i),'id':str(i),'name':title,'artists':[{'name':artist}],'type':'track','duration_ms':180000,'album':{'name':'Album'}}


class FakeAPI:
    def __init__(self):
        self.lists={'source':[track(1),track(2)],'target':[track(2)]};self.writes=[];self.fail=None;self.control=Control();self.snapshot_id='s1'
    def playlist(self,pid):return {'id':pid,'name':pid,'snapshot_id':self.snapshot_id}
    def entries(self,pid):return [{'item':t} for t in self.lists[pid]]
    def tracks(self,pid):return self.lists[pid]
    def create(self,name,description=''):
        self.lists[name]=[];return {'id':name,'name':name}
    def request(self,path,method='GET',data=None):
        self.control.check()
        if self.fail and self.fail(path,method,data):raise RuntimeError('network failure')
        if method=='GET':return track(path.split('/')[-1])
        self.writes.append((path,method,data));pid=path.split('/')[2]
        if method=='POST':
            added=[track(u.split(':')[-1]) for u in data['uris']]
            if 'position' in data:self.lists[pid][data['position']:data['position']]=added
            else:self.lists[pid].extend(added)
        if method=='PUT' and 'range_start' not in data:self.lists[pid]=[track(u.split(':')[-1]) for u in data['uris']]
        if method=='DELETE':
            positions={i for item in data['items'] for i in item.get('positions',[])}
            self.lists[pid]=[t for i,t in enumerate(self.lists[pid]) if i not in positions] if positions else [t for t in self.lists[pid] if t['uri'] not in {v['uri'] for v in data['items']}]
        if method=='PUT' and 'range_start' in data:
            start=data['range_start'];length=data['range_length'];target=data['insert_before']
            selected=self.lists[pid][start:start+length];del self.lists[pid][start:start+length]
            if target>start:target-=length
            self.lists[pid][target:target]=selected
        self.snapshot_id='s%d'%(len(self.writes)+1)
        return {'snapshot_id':self.snapshot_id}
    def search(self,artist,title):return [track(title,title,artist)]


class LibraryTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(dir=Path.cwd());self.store=Store(Path(self.tmp.name)/'test.db');self.api=FakeAPI();self.lib=Library(self.api,self.store)
    def tearDown(self):self.store.close();self.tmp.cleanup()

    def test_persistence_and_account_isolation(self):
        self.store.put('label','x',{'category':'Slow'});self.store.account='other';self.assertIsNone(self.store.get('label','x'))
        self.store.close();self.store=Store(Path(self.tmp.name)/'test.db');self.assertEqual(self.store.get('label','x')['category'],'Slow')

    def test_add_only_missing_and_deduplicate(self):
        job=self.lib.add('target',[track(1),track(1),track(2)])
        self.assertEqual(job['added'],['spotify:track:1']);self.assertEqual(job['skipped'],1)
        self.assertEqual(len(self.store.list('backup')),1)

    def test_repeated_add_is_noop(self):
        self.lib.add('target',[track(1)]);self.lib.add('target',[track(1)])
        self.assertEqual(len(self.api.writes),1)

    def test_conflicting_category_blocks_before_write(self):
        self.store.put('label','spotify:track:1',{'category':'Slow'})
        self.store.put('playlist-meta','target',{'category':'Hareketli'})
        with self.assertRaises(ValueError):self.lib.add('target',[track(1)])
        self.assertFalse(self.api.writes)

    def test_unknown_category_does_not_guess(self):
        self.store.put('playlist-meta','target',{'category':'Hareketli'})
        self.assertEqual(self.lib.label('spotify:track:1')['category'],'Belirsiz')
        self.assertEqual(self.lib.conflicts('target',[track(1)]),[])

    def test_move_copies_before_remove(self):
        self.lib.transfer('source','target',[track(1)],True)
        self.assertEqual([m for p,m,d in self.api.writes],['POST','DELETE'])
        self.assertEqual([str(t['id']) for t in self.api.lists['source']],['2'])

    def test_failed_copy_never_removes_source(self):
        self.api.fail=lambda p,m,d:m=='POST'
        with self.assertRaises(RuntimeError):self.lib.transfer('source','target',[track(1)],True)
        self.assertEqual(len(self.api.lists['source']),2);self.assertFalse(any(m=='DELETE' for p,m,d in self.api.writes))

    def test_failed_remove_preserves_target_and_journal(self):
        self.api.fail=lambda p,m,d:m=='DELETE'
        with self.assertRaises(RuntimeError):self.lib.transfer('source','target',[track(1)],True)
        self.assertEqual(len(self.api.lists['target']),2)
        self.assertTrue(any(v['action']=='Taşı' and 'durdu' in v['status'] for k,v,d in self.store.list('operation')))

    def test_source_change_after_copy_prevents_delete(self):
        original_request=self.api.request
        def source_changes_after_target_write(path,method='GET',data=None):
            result=original_request(path,method,data)
            if method=='POST' and path=='/playlists/target/items':
                self.api.lists['source'].append(track(99))
            return result
        self.api.request=source_changes_after_target_write
        with self.assertRaisesRegex(ValueError,'değişti'):
            self.lib.transfer('source','target',[track(1)],True)
        self.assertFalse(any(method=='DELETE' for path,method,data in self.api.writes))
        self.assertIn('spotify:track:1',[t['uri'] for t in self.api.lists['target']])
        self.assertEqual([t['id'] for t in self.api.lists['source']],['1','2','99'])
        operations=[v for key,v,updated in self.store.list('operation') if v['action']=='Taşı']
        self.assertEqual(len(operations),1)
        self.assertIn('durdu',operations[0]['status'])

    def test_move_rejects_track_not_in_source_before_target_copy(self):
        with self.assertRaisesRegex(ValueError,'kaynak playlist'):
            self.lib.transfer('source','target',[track(99)],True)
        self.assertFalse(self.api.writes)

    def test_transfer_rejects_invalid_or_empty_track_set(self):
        with self.assertRaisesRegex(ValueError,'geçerli Spotify'):
            self.lib.transfer('source','target',[],True)
        with self.assertRaisesRegex(ValueError,'geçerli Spotify'):
            self.lib.transfer('source','target',[{'uri':'spotify:local:test'}],False)
        self.assertFalse(self.api.writes)

    def test_partial_batch_is_durable(self):
        tracks=[track(i) for i in range(110)];calls=[]
        def fail(p,m,d):
            if m=='POST':calls.append(1)
            return len(calls)==2
        self.api.fail=fail
        with self.assertRaises(RuntimeError):self.lib.add('target',tracks)
        job=self.store.list('operation')[0][1];self.assertEqual(len(job['added']),100)

    def test_add_stops_after_first_batch_if_playlist_changed(self):
        original_request=self.api.request
        def external_edit_after_first_batch(path,method='GET',data=None):
            result=original_request(path,method,data)
            if path=='/playlists/target/items' and method=='POST':
                self.api.snapshot_id='external-change'
            return result
        self.api.request=external_edit_after_first_batch
        with self.assertRaisesRegex(RuntimeError,'toplu ekleme sırasında değişti'):
            self.lib.add('target',[track(i) for i in range(110)])
        writes=[(path,method,data) for path,method,data in self.api.writes if method=='POST']
        self.assertEqual(len(writes),1)
        job=self.store.list('operation')[0][1]
        self.assertEqual(len(job['added']),100)
        self.assertIn('canlı listeyi kontrol edin',job['status'])
        self.assertEqual(len(self.store.list('backup')),1)

    def test_add_multiple_batches_continue_with_matching_snapshots(self):
        # The fake target already contains track(2), so it must be skipped.
        job=self.lib.add('target',[track(i) for i in range(110)])
        self.assertEqual(len(job['added']),109)
        self.assertEqual(job['skipped'],1)
        self.assertNotIn('spotify:track:2',job['added'])
        self.assertEqual(job['status'],'Tamamlandı')
        self.assertEqual(len([m for p,m,d in self.api.writes if m=='POST']),2)

    def test_add_refuses_missing_snapshot_after_batch(self):
        original_playlist=self.api.playlist
        def missing_snapshot_after_first_batch(pid):
            result=original_playlist(pid)
            if self.api.writes and pid=='target':
                return dict(result,snapshot_id=None)
            return result
        self.api.playlist=missing_snapshot_after_first_batch
        with self.assertRaisesRegex(RuntimeError,'toplu ekleme sırasında değişti'):
            self.lib.add('target',[track(i) for i in range(110)])
        self.assertEqual(len([m for p,m,d in self.api.writes if m=='POST']),1)

    def test_add_stops_if_post_response_has_no_snapshot(self):
        original_request=self.api.request
        def response_without_snapshot(path,method='GET',data=None):
            result=original_request(path,method,data)
            if path=='/playlists/target/items' and method=='POST':
                return {}
            return result
        self.api.request=response_without_snapshot
        with self.assertRaisesRegex(RuntimeError,'toplu ekleme sırasında değişti'):
            self.lib.add('target',[track(i) for i in range(110)])
        self.assertEqual(len([m for p,m,d in self.api.writes if m=='POST']),1)
        self.assertEqual(len(self.store.list('operation')[0][1]['added']),100)

    def test_source_equals_target_rejected(self):
        with self.assertRaises(ValueError):self.lib.transfer('source','source',[track(1)],True)

    def test_restore_creates_new_list_keeps_duplicates(self):
        self.api.lists['source']=[track(1),track(1),{'is_local':True,'uri':'spotify:local:x'}]
        b=self.lib.snapshot('source');self.lib.restore(b['id'],'Restored')
        self.assertEqual(len(self.api.lists['Restored']),2);self.assertEqual(len(self.api.lists['source']),3)
        self.assertEqual(self.store.list('operation')[0][1]['skipped'],1)

    def test_restore_multiple_batches_keeps_order_and_duplicates(self):
        self.api.lists['source']=[track(i) for i in range(110)]+[track(1)]
        backup=self.lib.snapshot('source')
        restored=self.lib.restore(backup['id'],'Restored 111')
        self.assertEqual(restored['id'],'Restored 111')
        self.assertEqual([t['uri'] for t in self.api.lists['Restored 111']],
                         [t['uri'] for t in self.api.lists['source']])
        operations=[v for k,v,d in self.store.list('operation') if v['action']=='Yedekten yeni liste']
        self.assertEqual(len(operations),1)
        self.assertEqual(len(operations[0]['added']),111)
        self.assertEqual(operations[0]['status'],'Tamamlandı')
        self.assertEqual(len([m for p,m,d in self.api.writes if m=='POST']),2)

    def test_restore_stops_if_new_playlist_changes_between_batches(self):
        self.api.lists['source']=[track(i) for i in range(110)]
        backup=self.lib.snapshot('source')
        request=self.api.request
        def change_after_first_batch(path,method='GET',data=None):
            result=request(path,method,data)
            if method=='POST':
                self.api.snapshot_id='external-change'
            return result
        self.api.request=change_after_first_batch
        with self.assertRaisesRegex(RuntimeError,'işlem sırasında değişti'):
            self.lib.restore(backup['id'],'Changed restore')
        self.assertEqual(len([m for p,m,d in self.api.writes if m=='POST']),1)
        self.assertEqual(len(self.api.lists['Changed restore']),100)
        job=[v for k,v,d in self.store.list('operation') if v['action']=='Yedekten yeni liste'][0]
        self.assertEqual(job['status'],'Kısmi geri yükleme')
        self.assertEqual(len(job['added']),100)

    def test_restore_stops_if_first_post_omits_snapshot(self):
        self.api.lists['source']=[track(i) for i in range(110)]
        backup=self.lib.snapshot('source')
        request=self.api.request
        def missing_snapshot(path,method='GET',data=None):
            result=request(path,method,data)
            if method=='POST':return {}
            return result
        self.api.request=missing_snapshot
        with self.assertRaisesRegex(RuntimeError,'işlem sırasında değişti'):
            self.lib.restore(backup['id'],'Missing snapshot')
        self.assertEqual(len([m for p,m,d in self.api.writes if m=='POST']),1)
        job=[v for k,v,d in self.store.list('operation') if v['action']=='Yedekten yeni liste'][0]
        self.assertEqual(job['status'],'Kısmi geri yükleme')
        self.assertEqual(len(job['added']),100)

    def test_changed_snapshot_rejected(self):
        self.api.playlist=Mock(side_effect=[{'id':'source','snapshot_id':'a'},{'id':'source','snapshot_id':'b'}])
        with self.assertRaises(RuntimeError):self.lib.snapshot('source')
        self.assertEqual(self.store.list('backup'),[])

    def test_clean_keeps_first_uri_and_order(self):
        self.api.lists['source']=[track(1),track(2),track(1)]
        job=self.lib.clean_duplicates('source')
        self.assertEqual([t['id'] for t in self.api.lists['source']],['1','2']);self.assertEqual(job['removed_count'],1)
        self.assertEqual(len(self.store.list('backup')[0][1]['entries']),3)

    def test_clean_refuses_unavailable_or_local_entries(self):
        self.api.lists['source']=[track(1),{'uri':'spotify:local:x'}]
        with self.assertRaises(ValueError):self.lib.clean_duplicates('source')
        self.assertFalse(self.api.writes)

    def test_clean_rejects_over_100_unique_without_modifying_original(self):
        self.api.lists['source']=[track(i) for i in range(101)]+[track(1)]
        before=[t['uri'] for t in self.api.lists['source']]
        with self.assertRaisesRegex(ValueError,'100’den fazla'):
            self.lib.clean_duplicates('source')
        self.assertEqual([t['uri'] for t in self.api.lists['source']],before)
        self.assertFalse(self.api.writes)
        self.assertEqual(len(self.store.list('backup')),1)

    def test_clean_exactly_100_unique_uses_only_one_replace(self):
        self.api.lists['source']=[track(i) for i in range(100)]+[track(1)]
        job=self.lib.clean_duplicates('source')
        self.assertEqual(job['written'],100)
        self.assertEqual(job['removed_count'],1)
        self.assertEqual(job['status'],'Tamamlandı')
        self.assertEqual([method for path,method,data in self.api.writes],['PUT'])
        self.assertEqual(len(self.api.lists['source']),100)

    def test_clean_failure_keeps_recovery_backup(self):
        self.api.lists['source']=[track(1),track(1)];self.api.fail=lambda p,m,d:m=='PUT'
        with self.assertRaises(RuntimeError):self.lib.clean_duplicates('source')
        self.assertEqual(len(self.store.list('backup')),1)
        self.assertIn('belirsiz',self.store.list('operation')[0][1]['status'])

    def test_undo_is_persistent(self):
        job=self.lib.add('target',[track(1)]);self.lib.undo_add(job['id'])
        self.assertTrue(self.store.get('operation',job['id'])['undone'])
        self.assertEqual(len(self.api.lists['target']),1)

    def test_undo_add_refuses_playlist_changed_after_operation(self):
        job=self.lib.add('target',[track(1)]);self.api.snapshot_id='external-change'
        with self.assertRaisesRegex(ValueError,'değişmiş'):self.lib.undo_edit(job['id'])
        self.assertIn(track(1)['uri'],[item['uri'] for item in self.api.lists['target']])

    def test_partial_multi_batch_undo_can_resume(self):
        job=self.lib.add('target',[track(i) for i in range(110)]);calls=[]
        def fail(path,method,data):
            if method=='DELETE':calls.append(1)
            return len(calls)==2
        self.api.fail=fail
        with self.assertRaises(RuntimeError):self.lib.undo_edit(job['id'])
        self.api.fail=None;self.lib.undo_edit(job['id'])
        self.assertTrue(self.store.get('operation',job['id'])['undone'])

    def test_remove_rejects_track_changed_since_preview(self):
        self.api.lists['source']=[track(2),track(1)]
        with self.assertRaisesRegex(ValueError,'önizlemeden sonra değişti'):
            self.lib.remove_positions('source',[0],{0:'spotify:track:1'})
        self.assertFalse(self.api.writes)

    def test_remove_accepts_matching_expected_uri(self):
        job=self.lib.remove_positions('source',[0],{0:'spotify:track:1'})
        self.assertEqual(job['status'],'Tamamlandı')
        self.assertEqual([t['id'] for t in self.api.lists['source']],['2'])

    def test_reorder_rejects_playlist_changed_since_preview(self):
        self.api.lists['source']=[track(2),track(1)]
        with self.assertRaisesRegex(ValueError,'önizlemeden sonra değişti'):
            self.lib.move_range('source',0,1,2,['spotify:track:1','spotify:track:2'])
        self.assertFalse(self.api.writes)

    def test_reorder_accepts_matching_expected_order(self):
        job=self.lib.move_range('source',0,1,2,['spotify:track:1','spotify:track:2'])
        self.assertEqual(job['status'],'Tamamlandı')

    def test_remove_exact_duplicate_position_and_undo(self):
        self.api.lists['source']=[track(1),track(2),track(1)]
        job=self.lib.remove_positions('source',[2])
        self.assertEqual([t['id'] for t in self.api.lists['source']],['1','2'])
        request=self.api.writes[-1][2]
        self.assertEqual(request['items'],[{'uri':'spotify:track:1','positions':[2]}])
        self.lib.undo_edit(job['id'])
        self.assertEqual([t['id'] for t in self.api.lists['source']],['1','2','1'])

    def test_remove_refuses_stale_positions(self):
        with self.assertRaisesRegex(ValueError,'konumu'):self.lib.remove_positions('source',[8])
        self.assertFalse(self.api.writes)

    def test_reorder_is_snapshot_guarded_and_undoable(self):
        job=self.lib.move_range('source',0,1,2)
        self.assertEqual([t['id'] for t in self.api.lists['source']],['2','1'])
        self.assertEqual(self.api.writes[-1][2]['snapshot_id'],'s1')
        self.lib.undo_edit(job['id'])
        self.assertEqual([t['id'] for t in self.api.lists['source']],['1','2'])

    def test_reorder_refuses_unavailable_entries(self):
        self.api.lists['source'].append({'uri':'spotify:local:x'})
        with self.assertRaisesRegex(ValueError,'Yerel'):self.lib.move_range('source',0,1,2)
        self.assertFalse(self.api.writes)

    def test_scan_resume_and_recheck_existing(self):
        work={'id':'work','playlist_id':'target','inputs':[{'artist':'Artist','title':'One'},{'artist':'Artist','title':'Two'}],'results':[]}
        calls=[]
        def progress(n,total):
            calls.append(n)
            if n==1:self.api.control.cancelled.set()
        with self.assertRaises(Cancelled):self.lib.scan(work,progress)
        self.assertEqual(len(self.store.get('workspace','work')['results']),1)
        self.api.control=Control();self.lib.scan(work)
        self.assertEqual(len(work['results']),2)
        self.api.lists['target'].append(track('One'));self.lib.scan(work)
        self.assertEqual(work['results'][0]['status'],'Zaten var');self.assertFalse(work['results'][0]['selected'])

    def test_manual_match_is_remembered(self):
        source={'artist':'Artist','title':'Title'};self.lib.remember(source,track(42))
        self.api.search=Mock(side_effect=AssertionError('search not needed'))
        w={'id':'w','playlist_id':'target','inputs':[source]};self.lib.scan(w)
        self.assertEqual(w['results'][0]['track']['uri'],'spotify:track:42')

    def test_sets_preserve_first_order(self):
        a=[track(1),track(2),track(1)];b=[track(2),track(3)]
        self.assertEqual([t['id'] for t in compare([a,b],'Birleşim')],['1','2','3'])
        self.assertEqual([t['id'] for t in compare([a,b],'Ortak')],['2'])
        self.assertEqual([t['id'] for t in compare([a,b],'Fark')],['1'])

    def test_duplicate_versions_separate(self):
        counts,versions=duplicate_report([track(1),track(1),track(2)])
        self.assertEqual(counts['spotify:track:1'],2);self.assertEqual(len(versions),1)

    def test_rules_filter_category_artist_tag_duration_limit(self):
        self.store.put('label','spotify:track:1',{'category':'Slow','tags':'favori, rock'})
        rule={'category':'Slow','artist':'art','tag':'rock','max_seconds':200,'limit':1}
        self.assertEqual(filter_rule([track(1),track(2)],rule,self.lib.label),[track(1)])

    def test_parse_text_keeps_bad_line_numbers(self):
        rows,bad=parse_text('Artist - Song\ninvalid\nhttps://open.spotify.com/track/ABC?si=xxx')
        self.assertEqual(len(rows),2);self.assertEqual(bad,[2]);self.assertEqual(rows[1]['uri'],'spotify:track:ABC')

    def test_csv_semicolon_and_mapping(self):
        p=Path(self.tmp.name)/'test.csv';p.write_text('sanatçı;şarkı\nÖzel;Gurbet\n;Eksik',encoding='utf-8-sig')
        rows,bad=table_rows(read_table(p),0,1)
        self.assertEqual(rows,[{'artist':'Özel','title':'Gurbet'}]);self.assertEqual(bad,[3])

    def test_excel_roundtrip_unicode_and_no_formula_execution(self):
        p=Path(self.tmp.name)/'test.xlsx';values=[['Şarkı & <test>','=1+1','Özel']]
        write_table(p,['title','note','artist'],values)
        self.assertEqual(read_table(p),[['title','note','artist']]+values)

    def test_csv_formula_injection_is_neutralized(self):
        p=Path(self.tmp.name)/'test.csv';write_table(p,['title'],[['=1+1']])
        self.assertEqual(read_table(p)[1][0],"'=1+1")

if __name__=='__main__':unittest.main()
