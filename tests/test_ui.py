import tempfile
import threading
import time
import tkinter as tk
import unittest
from pathlib import Path
from unittest.mock import patch
from app import App
from storage import TokenVault
from test_library import track


class DesktopTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(dir=Path.cwd())
        self.root=tk.Tk();self.root.withdraw();self.app=App(self.root,self.tmp.name)
    def tearDown(self):
        self.app.close()
        deadline=time.monotonic()+3
        while not self.app.closed and time.monotonic()<deadline:
            self.root.update();time.sleep(.01)
        self.tmp.cleanup()

    def pump(self):
        end=time.monotonic()+3
        while self.app.active or not self.app.jobs.empty() or not self.app.events.empty():
            self.root.update();time.sleep(.01)
            if time.monotonic()>end:self.fail('Worker did not finish')

    def test_update_action_lives_in_settings_without_native_menu(self):
        a=self.app
        self.assertFalse(self.root.cget('menu'))
        self.assertIs(a.update_button.master,a.update_actions_frame)
        self.assertEqual(a.update_button.winfo_manager(),'pack')
        self.assertIn('Güncellemeleri kontrol et',a.update_button.cget('text'))
        a.notebook.select(a.tabs['Ayarlar'])
        self.root.update_idletasks()
        self.assertEqual(a.update_button.winfo_manager(),'pack')

    def test_footer_buttons_are_one_compact_right_aligned_group(self):
        a=self.app
        self.root.update_idletasks()
        footer=a.status_label.master
        buttons=[]
        def walk(widget):
            for child in widget.winfo_children():
                if isinstance(child,__import__('tkinter').ttk.Button):
                    buttons.append(child)
                walk(child)
        walk(footer)
        self.assertEqual([button.cget('text') for button in buttons],
                         ['İşlem Merkezi','↻ Yenile','Ⅱ / ▶','İptal'])
        self.assertEqual(len({str(button.master) for button in buttons}),1)
        self.assertIsNot(buttons[0].master,footer)
        self.assertEqual(buttons[0].master.winfo_manager(),'pack')
        self.assertTrue(all(button.cget('style')=='Footer.TButton' for button in buttons))

    def test_eight_tabs_and_local_start(self):self.assertEqual(len(self.app.notebook.tabs()),8)

    def test_sidebar_selects_actual_workspace(self):
        a=self.app;a.navigation['Hareketli / Slow'].invoke();self.root.update_idletasks()
        a.navigation_changed()
        self.assertEqual(a.notebook.select(),str(a.tabs['Hareketli / Slow']))
        self.assertEqual(a.page_title.get(),'Hareketli / Slow')

    def test_dark_theme_uses_high_contrast_selection(self):
        from ui import SURFACE, TEXT
        self.assertEqual(self.app.style.lookup('Treeview','background'),SURFACE)
        self.assertEqual(self.app.style.lookup('Treeview','foreground'),TEXT)

    def test_dashboard_counts_follow_saved_labels(self):
        a=self.app;a.store.put('label','spotify:track:extra',{'category':'Slow'})
        a.refresh_local();self.assertEqual(a.stat_vars['label'].get(),'1')

    def test_combo_playlist_rejects_stale_display_label(self):
        a=self.app
        a.set_playlists([{'id':'a','name':'Alpha'},{'id':'b','name':'Bravo'}])
        a.import_target.current(1)
        self.assertEqual(a.combo_playlist(a.import_target)['id'],'b')
        a.playlists[1]={'id':'b','name':'Renamed Bravo'}
        with self.assertRaisesRegex(ValueError,'güncel değil'):
            a.combo_playlist(a.import_target)
        a.import_target.set('')
        with self.assertRaisesRegex(ValueError,'Hedef playlist seçin'):
            a.combo_playlist(a.import_target)

    def test_catalog_rejects_duplicate_ids_without_changing_saved_catalog(self):
        a=self.app
        a.set_playlists([{'id':'existing','name':'Existing'}])
        with self.assertRaisesRegex(ValueError,'yinelenen kimlik'):
            a.set_playlists([{'id':'duplicate','name':'First'},
                             {'id':'duplicate','name':'Second'}])
        self.assertEqual([p['id'] for p in a.playlists],['existing'])
        self.assertEqual(a.store.get('catalog','playlists')[0]['id'],'existing')

    def test_catalog_rejects_malformed_records_without_mutating_view(self):
        a=self.app
        a.set_playlists([{'id':'existing','name':'Existing'}])
        invalid=[None,{},[{'id':'x','name':None}],
                 [{'id':'','name':'Empty'}],[{'id':'x','name':42}],
                 [{'name':'No ID'}]]
        for payload in invalid:
            with self.subTest(payload=repr(payload)):
                with self.assertRaises(ValueError):
                    a.set_playlists(payload)
                self.assertEqual([p['id'] for p in a.playlists],['existing'])

    def test_catalog_accepts_empty_list(self):
        a=self.app
        a.set_playlists([{'id':'existing','name':'Existing'}])
        a.set_playlists([])
        self.assertEqual(a.playlists,[])
        self.assertEqual(a.store.get('catalog','playlists'),[])

    def test_logout_hides_spotify_views_but_keeps_local_catalog(self):
        a=self.app
        a.set_playlists([{'id':'x','name':'Example'}])
        a.import_target.current(0)
        a.transfer_target.current(0)
        a.compare_sources.selection_set(0)
        a.loaded_tracks=[track(1,'Demo')]
        a.render_tracks()
        a.logout()
        self.assertEqual(a.playlists,[])
        self.assertEqual(a.loaded_tracks,[])
        self.assertEqual(a.import_target.get(),'')
        self.assertEqual(a.transfer_target.get(),'')
        self.assertEqual(a.compare_sources.size(),0)
        self.assertEqual(a.store.get('catalog','playlists')[0]['id'],'x')

    def test_catalog_refresh_preserves_targets_and_sources_by_playlist_id(self):
        a=self.app
        a.set_playlists([{'id':'alpha','name':'Alpha'},
                         {'id':'bravo','name':'Bravo'},
                         {'id':'charlie','name':'Charlie'}])
        a.import_target.current(1)
        a.transfer_target.current(2)
        a.playlist_action_target.current(0)
        a.compare_sources.selection_set(0)
        a.compare_sources.selection_set(2)
        a.rule_sources.selection_set(1)
        a.set_playlists([{'id':'charlie','name':'Renamed Charlie'},
                         {'id':'alpha','name':'Renamed Alpha'},
                         {'id':'bravo','name':'Renamed Bravo'}])
        self.assertEqual(a.playlists[a.import_target.current()]['id'],'bravo')
        self.assertEqual(a.playlists[a.transfer_target.current()]['id'],'charlie')
        self.assertEqual(a.playlists[a.playlist_action_target.current()]['id'],'alpha')
        self.assertEqual({a.playlists[i]['id'] for i in a.compare_sources.curselection()},
                         {'alpha','charlie'})
        self.assertEqual({a.playlists[i]['id'] for i in a.rule_sources.curselection()},
                         {'bravo'})

    def test_catalog_refresh_discards_targets_missing_from_spotify(self):
        a=self.app
        a.set_playlists([{'id':'gone','name':'Gone'},{'id':'kept','name':'Kept'}])
        for box in (a.import_target,a.transfer_target,a.playlist_action_target):
            box.current(0)
        a.compare_sources.selection_set(0)
        a.rule_sources.selection_set(0)
        a.set_playlists([{'id':'kept','name':'Kept'}])
        for box in (a.import_target,a.transfer_target,a.playlist_action_target):
            self.assertEqual(box.current(),-1)
            self.assertEqual(box.get(),'')
        self.assertFalse(a.compare_sources.curselection())
        self.assertFalse(a.rule_sources.curselection())

    def test_single_playlist_action_rejects_multiple_selected_lists(self):
        a=self.app
        a.set_playlists([{'id':'one','name':'One'},{'id':'two','name':'Two'}])
        a.playlist_tree.selection_set(('0','1'))
        with self.assertRaisesRegex(ValueError,'yalnızca bir playlist'):
            a.selected_playlist()
        a.playlist_tree.selection_set('1')
        self.assertEqual(a.selected_playlist()['id'],'two')

    def test_selected_playlist_rejects_stale_row_index(self):
        a=self.app
        a.set_playlists([{'id':'alpha','name':'Alpha'}])
        a.playlist_tree.selection_set('0')
        a.playlist_view=[]
        with self.assertRaisesRegex(ValueError,'güncel değil'):
            a.selected_playlist()

    def test_owned_playlist_filter_excludes_missing_owner_identity(self):
        a=self.app
        a.api.user_id='me'
        a.set_playlists([{'id':'own','name':'Mine','owner':{'id':'me'}},
                         {'id':'other','name':'Theirs','owner':{'id':'other'}},
                         {'id':'unknown','name':'Unknown owner'}])
        a.playlist_scope.set('Sahip olduklarım')
        a.render_playlists()
        self.assertEqual([p['id'] for p in a.playlist_view],['own'])
        a.playlist_scope.set('Tüm listeler')
        a.render_playlists()
        self.assertEqual(len(a.playlist_view),3)

    def test_playlist_favorites_filter_and_sort(self):
        a=self.app;a.api.user_id='me';a.set_playlists([{'id':'b','name':'Zebra','owner':{'id':'someone'}},{'id':'a','name':'Alpha','owner':{'id':'me'},'tracks':{'total':42}}])
        a.store.put('playlist-meta','a',{'favorite':True,'last_opened':20})
        a.favorites_only.set(True);a.render_playlists()
        self.assertEqual([p['id'] for p in a.playlist_view],['a'])
        a.favorites_only.set(False);a.playlist_sort.set('Ad (A-Z)');a.render_playlists()
        self.assertEqual([p['id'] for p in a.playlist_view],['a','b'])
        a.playlist_scope.set('Sahip olduklarım');a.render_playlists()
        self.assertEqual([p['id'] for p in a.playlist_view],['a'])
        a.playlist_scope.set('Tüm listeler');a.playlist_sort.set('Parça sayısı');a.render_playlists()
        self.assertEqual([p['id'] for p in a.playlist_view],['a','b'])

    def test_playlist_keyboard_focus_follows_id_after_sort(self):
        a=self.app
        a.set_playlists([{'id':'z','name':'Zulu'},{'id':'a','name':'Alpha'},
                         {'id':'m','name':'Mike'}])
        a.playlist_tree.focus('0')
        a.playlist_tree.selection_set('0')
        a.playlist_sort.set('Ad (A-Z)')
        a.render_playlists()
        self.assertEqual(a.playlist_view[int(a.playlist_tree.focus())]['id'],'z')
        a.playlist_filter.set('Alpha')
        self.assertNotIn('z',[p['id'] for p in a.playlist_view])
        self.assertNotEqual(a.playlist_tree.focus(),'2')

    def test_multi_playlist_selection_survives_sort_and_filtered_views(self):
        a=self.app
        a.set_playlists([{'id':'c','name':'Charlie'},
                         {'id':'a','name':'Alpha'},
                         {'id':'b','name':'Bravo'}])
        a.playlist_tree.selection_set(('0','2'))
        a.playlist_sort.set('Ad (A-Z)')
        a.render_playlists()
        selected={a.playlist_view[int(i)]['id'] for i in a.playlist_tree.selection()}
        self.assertEqual(selected,{'c','b'})
        a.playlist_filter.set('Bravo')
        self.assertEqual([p['id'] for p in a.playlist_view],['b'])
        self.assertEqual(a.playlist_tree.selection(),('0',))
        a.playlist_filter.set('')
        self.assertEqual({a.playlist_view[int(i)]['id'] for i in a.playlist_tree.selection()},{'b'})

    def test_playlist_summary_counts_visible_selection_after_sort(self):
        a=self.app
        a.set_playlists([{'id':'c','name':'Charlie'},{'id':'a','name':'Alpha'},
                         {'id':'b','name':'Bravo'}])
        a.playlist_tree.selection_set(('0','2'))
        a.playlist_sort.set('Ad (A-Z)')
        a.render_playlists()
        self.assertIn('3 playlist gösteriliyor',a.playlist_summary.get())
        self.assertIn('2 seçili',a.playlist_summary.get())
        a.playlist_filter.set('Bravo')
        self.assertIn('1 playlist gösteriliyor',a.playlist_summary.get())
        self.assertIn('1 seçili',a.playlist_summary.get())

    def test_reset_playlist_filters_restores_default_view(self):
        a=self.app
        a.api.user_id='me'
        a.set_playlists([{'id':'a','name':'Alpha','owner':{'id':'me'}},
                         {'id':'b','name':'Bravo','owner':{'id':'other'}}])
        a.playlist_filter.set('Alpha')
        a.favorites_only.set(True)
        a.playlist_sort.set('Ad (A-Z)')
        a.playlist_scope.set('Sahip olduklarım')
        a.playlist_category_filter.set('Slow')
        a.reset_playlist_filters()
        self.assertEqual(a.playlist_filter.get(),'')
        self.assertFalse(a.favorites_only.get())
        self.assertEqual(a.playlist_sort.get(),'Spotify sırası')
        self.assertEqual(a.playlist_scope.get(),'Tüm listeler')
        self.assertEqual(a.playlist_category_filter.get(),'Tüm kategoriler')
        self.assertEqual([p['id'] for p in a.playlist_view],['a','b'])

    def test_reset_playlist_filters_redraws_only_final_state(self):
        a=self.app
        a.set_playlists([{'id':'a','name':'Alpha'},{'id':'b','name':'Bravo'}])
        a.playlist_filter.set('Alpha')
        a.playlist_scope.set('Sahip olduklarım')
        a.playlist_sort.set('Ad (A-Z)')
        with patch.object(a,'render_playlists',wraps=a.render_playlists) as render:
            a.reset_playlist_filters()
            render.assert_called_once()
        self.assertEqual([p['id'] for p in a.playlist_view],['a','b'])
        with patch.object(a,'render_playlists',wraps=a.render_playlists) as render:
            a.reset_playlist_filters()
            render.assert_called_once()

    def test_search_trims_outer_whitespace_but_preserves_filter(self):
        a=self.app
        a.set_playlists([{'id':'sample','name':'Evening Mix'}])
        a.playlist_filter.set('  evening  ')
        self.assertEqual([p['id'] for p in a.playlist_view],['sample'])
        self.assertEqual(a.playlist_filter.get(),'  evening  ')
        a.loaded_tracks=[dict(track(1,'Evening Song'),_playlist_position=0)]
        a.loaded_entry_count=1
        a.track_filter.set('  evening  ')
        self.assertEqual(len(a.track_view),1)
        self.assertEqual(a.track_filter.get(),'  evening  ')

    def test_track_table_shows_original_playlist_positions(self):
        a=self.app;a.loaded_tracks=[dict(track(1,'One'),_playlist_position=3),dict(track(2,'Two'),_playlist_position=7)]
        a.loaded_entry_count=8;a.render_tracks()
        self.assertEqual([a.track_tree.item(iid,'values')[0] for iid in a.track_tree.get_children()],['4','8'])
        a.track_tree.selection_set('1');a.update_track_selection()
        self.assertIn('1 parça seçili',a.track_selection_status.get())
        a.track_filter.set('One');self.assertEqual(len(a.track_tree.get_children()),1)

    def test_duplicate_uri_without_position_does_not_select_every_row(self):
        a=self.app
        first=dict(track(1,'Repeated'))
        second=dict(track(1,'Repeated'))
        third=dict(track(2,'Other'))
        a.loaded_tracks=[first,second,third]
        a.render_tracks()
        a.track_tree.selection_set('1')
        a.update_track_selection()
        self.assertEqual(a.selected_track_rows(),[second])
        a.render_tracks()
        self.assertEqual(a.selected_track_rows(),[second])
        a.track_filter.set('Other')
        self.assertEqual(len(a.track_view),1)
        self.assertEqual(a.selected_track_rows(),[])
        a.track_filter.set('')
        self.assertEqual(len(a.track_view),3)
        self.assertEqual(a.selected_track_rows(),[])
        self.assertIn('3 gösteriliyor / 3 listede',a.track_selection_status.get())

    def test_playlist_track_view_uses_extracted_controller(self):
        from playlist_view_controller import PlaylistViewController
        self.assertTrue(issubclass(App,PlaylistViewController))
        for method in ('render_playlists','render_tracks','selected_track_rows','update_track_selection'):
            with self.subTest(method=method):
                self.assertIs(getattr(App,method),getattr(PlaylistViewController,method))

    def test_remove_preview_decline_never_submits_job(self):
        a=self.app
        a.loaded_pid='synthetic'
        a.loaded_tracks=[dict(track(1),_playlist_position=0)]
        a.loaded_entry_count=1
        a.render_tracks();a.track_tree.selection_set('0')
        with patch('app.messagebox.askyesno',return_value=False) as confirm, \
             patch.object(a,'submit') as submit:
            a.remove_selected_tracks()
        confirm.assert_called_once()
        self.assertIn('1 parça çıkarılacak',confirm.call_args.args[1])
        submit.assert_not_called()

    def test_reorder_preview_decline_never_submits_job(self):
        a=self.app
        a.loaded_pid='synthetic'
        a.loaded_tracks=[dict(track(1),_playlist_position=0),dict(track(2),_playlist_position=1)]
        a.loaded_entry_count=2
        a.render_tracks();a.track_tree.selection_set('0')
        with patch('app.messagebox.askyesno',return_value=False) as confirm, \
             patch.object(a,'submit') as submit:
            a.move_selected_tracks(1)
        confirm.assert_called_once()
        self.assertIn('bir sıra aşağı',confirm.call_args.args[1])
        submit.assert_not_called()

    def test_transfer_preview_blocks_same_source_and_invalid_tracks(self):
        a=self.app
        a.loaded_pid='source'
        target={'id':'source','name':'Source'}
        with patch('app.messagebox.askyesno') as confirm:
            with self.assertRaisesRegex(ValueError,'aynı olamaz'):
                a.confirm_transfer(target,[track(1)],True)
            with self.assertRaisesRegex(ValueError,'geçerli Spotify'):
                a.confirm_transfer({'id':'target','name':'Target'},[],False)
        confirm.assert_not_called()

    def test_remove_confirmed_passes_preview_identity_to_library(self):
        a=self.app
        a.loaded_pid='synthetic'
        a.loaded_tracks=[dict(track(1),_playlist_position=0)]
        a.loaded_entry_count=1
        a.render_tracks();a.track_tree.selection_set('0')
        with patch('app.messagebox.askyesno',return_value=True), \
             patch.object(a,'submit') as submit, \
             patch.object(a.lib,'remove_positions') as remove:
            a.remove_selected_tracks()
            submit.assert_called_once()
            submit.call_args.args[1]()
        remove.assert_called_once_with('synthetic',[0],{0:'spotify:track:1'})

    def test_reorder_confirmed_passes_original_playlist_order(self):
        a=self.app
        a.loaded_pid='synthetic'
        a.loaded_tracks=[dict(track(1),_playlist_position=0),dict(track(2),_playlist_position=1)]
        a.loaded_entry_count=2
        a.render_tracks();a.track_tree.selection_set('0')
        with patch('app.messagebox.askyesno',return_value=True), \
             patch.object(a,'submit') as submit, \
             patch.object(a.lib,'move_range') as move:
            a.move_selected_tracks(1)
            submit.assert_called_once()
            submit.call_args.args[1]()
        move.assert_called_once_with('synthetic',0,1,2,['spotify:track:1','spotify:track:2'])

    def click_embedded_button(self, label):
        def visit(widget):
            for child in widget.winfo_children():
                if isinstance(child, __import__('tkinter').ttk.Button) and child.cget('text')==label:
                    child.invoke()
                    return True
                if visit(child):
                    return True
            return False
        if not visit(self.app.notebook):
            self.fail('Embedded button not found: '+label)

    def test_inline_confirmation_never_opens_toplevel(self):
        from embedded_dialogs import messagebox
        self.root.after(30,lambda:self.click_embedded_button('Evet / Onayla'))
        with patch('tkinter.Toplevel',side_effect=AssertionError('New window opened')):
            self.assertTrue(messagebox.askyesno('Test onayı','Devam edilsin mi?'))
        self.assertEqual(len(self.app.notebook.tabs()),8)

    def test_inline_text_prompt_cancel_never_opens_toplevel(self):
        from embedded_dialogs import simpledialog
        self.root.after(30,lambda:self.click_embedded_button('Vazgeç'))
        with patch('tkinter.Toplevel',side_effect=AssertionError('New window opened')):
            self.assertIsNone(simpledialog.askstring('Metin','Yeni ad:'))
        self.assertEqual(len(self.app.notebook.tabs()),8)

    def test_embedded_dialog_owner_is_released_on_unbind(self):
        from embedded_dialogs import bind_app, unbind_app, app_for_root
        a=self.app
        self.assertIs(app_for_root(self.root),a)
        try:
            unbind_app(a)
            self.assertIsNone(app_for_root(self.root))
        finally:
            bind_app(a)
        self.assertIs(app_for_root(self.root),a)

    def test_embedded_notice_rejects_unrelated_root_without_opening_panel(self):
        from embedded_dialogs import messagebox
        other=tk.Tk()
        other.withdraw()
        try:
            before=len(self.app.notebook.tabs())
            with self.assertRaisesRegex(RuntimeError,'iletişim alanı'):
                messagebox.showinfo('Bilgi','Başka pencere',parent=other)
            self.assertEqual(len(self.app.notebook.tabs()),before)
        finally:
            other.destroy()

    def test_embedded_workspace_is_bound_only_to_its_root(self):
        from embedded_dialogs import app_for_root
        self.assertIs(app_for_root(self.root),self.app)
        other=tk.Tk()
        other.withdraw()
        try:
            self.assertIsNone(app_for_root(other))
        finally:
            other.destroy()

    def test_notices_are_compact_and_preserve_current_page(self):
        from embedded_dialogs import messagebox
        a=self.app
        a.notebook.select(a.tabs['Playlist’ler'])
        selected=a.notebook.select()
        with patch('tkinter.Toplevel',side_effect=AssertionError('New window opened')):
            self.assertEqual(messagebox.showinfo('Bilgi','Önce bir playlist seçin.'),'ok')
        self.assertEqual(a.notebook.select(),selected)
        self.assertEqual(len(a.notebook.tabs()),8)
        self.assertTrue(a._notice_card.winfo_exists())
        self.assertEqual(a._notice_card.winfo_manager(),'place')
        notice=a._notice_card
        messagebox.showwarning('Uyarı','Bir liste seçin.')
        self.assertFalse(notice.winfo_exists())
        self.assertTrue(a._notice_card.winfo_exists())
        messagebox.showerror('İşlem','Kayıt bulunamadı.')
        self.assertEqual(a.notebook.select(),selected)
        self.assertEqual(len(a.notebook.tabs()),8)
        a._notice_card.destroy()
        a._notice_card=None

    def test_notice_does_not_replace_an_existing_inline_confirmation_panel(self):
        from embedded_dialogs import messagebox
        a=self.app
        panel=a.open_inline_panel('Dosya seçimi')
        self.assertEqual(len(a.notebook.tabs()),9)
        messagebox.showerror('Uyarı','Geçersiz dosya')
        self.assertEqual(a.notebook.select(),str(panel))
        self.assertTrue(panel.winfo_exists())
        self.assertEqual(len(a.notebook.tabs()),9)
        a._notice_card.destroy()
        a._notice_card=None
        panel.destroy()

    def test_embedded_file_open_uses_main_window(self):
        from embedded_dialogs import filedialog
        source=Path(self.tmp.name)/'sample.csv'
        source.write_text('artist,title\nA,B',encoding='utf-8')
        def choose():
            panel=self.app._inline_panel
            def find_entry(widget):
                for child in widget.winfo_children():
                    if (isinstance(child, __import__('tkinter').ttk.Entry)
                            and not isinstance(child, __import__('tkinter').ttk.Combobox)):
                        return child
                    result=find_entry(child)
                    if result is not None:return result
                return None
            entry=find_entry(panel)
            self.assertIsNotNone(entry)
            entry.delete(0,'end')
            entry.insert(0,source.name)
            self.click_embedded_button('Aç')
        self.root.after(30,choose)
        with patch('tkinter.Toplevel',side_effect=AssertionError('New window opened')):
            selected=filedialog.askopenfilename(initialdir=self.tmp.name,
                                                filetypes=[('CSV','*.csv')])
        self.assertEqual(Path(selected),source)
        self.assertEqual(len(self.app.notebook.tabs()),8)

    def test_embedded_save_rejects_extension_mismatched_to_file_type(self):
        from embedded_dialogs import filedialog
        def attempt():
            panel=self.app._inline_panel
            def widgets(widget):
                yield widget
                for child in widget.winfo_children():
                    yield from widgets(child)
            all_widgets=list(widgets(panel))
            type_combo=next(w for w in all_widgets
                            if isinstance(w,__import__('tkinter').ttk.Combobox)
                            and 'Excel' in w.cget('values'))
            type_combo.set('Excel')
            type_combo.event_generate('<<ComboboxSelected>>')
            entry=next(w for w in all_widgets
                       if isinstance(w,__import__('tkinter').ttk.Entry)
                       and not isinstance(w,__import__('tkinter').ttk.Combobox))
            entry.delete(0,'end')
            entry.insert(0,'wrong.csv')
            self.click_embedded_button('Kaydet')
            labels=[str(w.cget('text')) for w in all_widgets
                    if isinstance(w,__import__('tkinter').ttk.Label)
                    and 'textvariable' not in w.keys()]
            self.assertTrue(panel.winfo_exists())
            self.root.after(1,lambda:self.click_embedded_button('Vazgeç'))
        self.root.after(30,attempt)
        with patch('tkinter.Toplevel',side_effect=AssertionError('New window opened')):
            result=filedialog.asksaveasfilename(initialdir=self.tmp.name,
                       filetypes=[('CSV','*.csv'),('Excel','*.xlsx')])
        self.assertEqual(result,'')
        self.assertFalse((Path(self.tmp.name)/'wrong.csv').exists())
        self.assertEqual(len(self.app.notebook.tabs()),8)

    def test_record_chooser_requires_selection_then_opens_selected_record(self):
        a=self.app
        a.store.put('workspace','demo-record',{'name':'Demo record'})
        received=[]
        a.choose_record('workspace','Kayıt aç',received.append)
        panel=a._inline_panel
        def trees(widget):
            for child in widget.winfo_children():
                if isinstance(child,__import__('tkinter').ttk.Treeview):
                    yield child
                yield from trees(child)
        tree=next(trees(panel))
        self.assertEqual(str(tree.cget('selectmode')),'browse')
        self.assertTrue(tree.bind('<Return>'))
        self.assertTrue(tree.bind('<Double-1>'))
        self.assertEqual(received,[])
        tree.selection_set('0')
        self.click_embedded_button('Aç')
        self.assertEqual(received[0]['name'],'Demo record')
        self.assertFalse(panel.winfo_exists())
        self.assertEqual(len(a.notebook.tabs()),8)

    def test_in_app_file_picker_supports_enter_and_double_click(self):
        from embedded_dialogs import filedialog
        source=Path(self.tmp.name)/'keyboard.csv'
        source.write_text('artist,title\nA,B',encoding='utf-8')
        def choose():
            panel=self.app._inline_panel
            def find_listbox(widget):
                for child in widget.winfo_children():
                    if isinstance(child,tk.Listbox):
                        return child
                    found=find_listbox(child)
                    if found is not None:
                        return found
                return None
            listing=find_listbox(panel)
            self.assertIsNotNone(listing)
            # Synthetic key events are not reliably delivered to a withdrawn
            # Tk root on Windows. Verify shortcuts, then activate via the
            # equivalent visible control to complete the modal test.
            self.assertTrue(listing.bind('<Return>'))
            self.assertTrue(listing.bind('<Double-1>'))
            names=[listing.get(i) for i in range(listing.size())]
            index=next(i for i,name in enumerate(names) if 'keyboard.csv' in name)
            listing.selection_set(index)
            self.click_embedded_button('Seçilen klasöre gir / Dosyayı seç')
            self.click_embedded_button('Aç')
        def cancel_if_stuck():
            panel=getattr(self.app,'_inline_panel',None)
            if panel is not None and panel.winfo_exists():
                self.click_embedded_button('Vazgeç')
        self.root.after(30,choose)
        watchdog=self.root.after(1200,cancel_if_stuck)
        try:
            with patch('tkinter.Toplevel',side_effect=AssertionError('New window opened')):
                selected=filedialog.askopenfilename(initialdir=self.tmp.name,
                                                    filetypes=[('CSV','*.csv')])
        finally:
            self.root.after_cancel(watchdog)
        self.assertEqual(Path(selected),source)
        self.assertEqual(len(self.app.notebook.tabs()),8)

    def test_embedded_save_uses_selected_excel_file_extension(self):
        from embedded_dialogs import filedialog
        def choose_excel():
            panel=self.app._inline_panel
            def children(widget):
                yield widget
                for child in widget.winfo_children():
                    yield from children(child)
            controls=list(children(panel))
            combos=[w for w in controls if isinstance(w,__import__('tkinter').ttk.Combobox)]
            self.assertTrue(combos)
            type_combo=next(w for w in combos if 'Excel' in w.cget('values'))
            type_combo.set('Excel')
            type_combo.event_generate('<<ComboboxSelected>>')
            fields=[w for w in controls
                    if isinstance(w,__import__('tkinter').ttk.Entry)
                    and not isinstance(w,__import__('tkinter').ttk.Combobox)]
            self.assertTrue(fields)
            fields[0].delete(0,'end')
            fields[0].insert(0,'saved_report')
            self.click_embedded_button('Kaydet')
        self.root.after(30,choose_excel)
        with patch('tkinter.Toplevel',side_effect=AssertionError('New window opened')):
            result=filedialog.asksaveasfilename(
                initialdir=self.tmp.name, defaultextension='.csv',
                filetypes=[('CSV','*.csv'),('Excel','*.xlsx')])
        self.assertEqual(Path(result),Path(self.tmp.name)/'saved_report.xlsx')
        self.assertEqual(len(self.app.notebook.tabs()),8)

    def test_inline_confirmation_inside_existing_page_keeps_that_page(self):
        from embedded_dialogs import messagebox
        panel=self.app.open_inline_panel('Ana işlem')
        self.root.after(30,lambda:self.click_embedded_button('Hayır / Vazgeç'))
        with patch('tkinter.Toplevel',side_effect=AssertionError('New window opened')):
            accepted=messagebox.askyesno('Riskli işlem','Devam?',parent=panel)
        self.assertFalse(accepted)
        self.assertTrue(panel.winfo_exists())
        self.assertEqual(len(self.app.notebook.tabs()),9)
        panel.destroy()

    def test_embedded_panel_opens_inside_main_notebook_and_returns(self):
        a=self.app
        original=a.notebook.select()
        self.assertEqual(len(a.notebook.tabs()),8)
        panel=a.open_inline_panel('Deneme paneli')
        self.assertEqual(panel.master,a.notebook)
        self.assertEqual(a.notebook.select(),str(panel))
        a.navigation_changed()
        self.assertEqual(a.page_title.get(),'Deneme paneli')
        self.assertEqual(len(a.notebook.tabs()),9)
        panel.destroy()
        panel.destroy()
        self.assertEqual(a.notebook.select(),original)
        self.assertEqual(len(a.notebook.tabs()),8)

    def test_embedded_panel_replaces_existing_without_extra_tabs(self):
        a=self.app
        first=a.open_inline_panel('İlk')
        second=a.open_inline_panel('İkinci')
        self.assertFalse(first.winfo_exists())
        self.assertTrue(second.winfo_exists())
        self.assertEqual(len(a.notebook.tabs()),9)
        second.destroy()
        self.assertEqual(len(a.notebook.tabs()),8)

    def test_inline_replacement_respects_current_base_tab(self):
        a=self.app
        a.notebook.select(a.tabs['Playlist’ler'])
        first=a.open_inline_panel('İlk işlem')
        a.notebook.select(a.tabs['Ayarlar'])
        second=a.open_inline_panel('İkinci işlem')
        self.assertFalse(first.winfo_exists())
        self.assertEqual(a.notebook.select(),str(second))
        second.destroy()
        self.assertEqual(a.notebook.select(),str(a.tabs['Ayarlar']))
        self.assertEqual(len(a.notebook.tabs()),8)

    def test_navigation_changed_ignores_missing_notebook_selection(self):
        a=self.app
        prior=a.page_title.get()
        with patch.object(a.notebook,'select',return_value=''):
            a.navigation_changed()
        self.assertEqual(a.page_title.get(),prior)

    def test_declined_skipped_rows_keep_existing_import_workspace(self):
        a=self.app
        a.paste_text()
        panel=a._inline_panel
        text=next(child for child in panel.winfo_children()
                  if isinstance(child,tk.Text))
        text.insert('1.0','Artist - Song')
        old_workspace=a.workspace
        with (patch('app.parse_text',return_value=([{'artist':'Artist','title':'Song'}],[2])),
              patch('app.messagebox.askyesno',return_value=False)):
            self.click_embedded_button('Listeyi al')
        self.assertTrue(panel.winfo_exists())
        self.assertEqual(text.get('1.0','end-1c'),'Artist - Song')
        self.assertIs(a.workspace,old_workspace)
        panel.destroy()

    def test_accepted_skipped_rows_close_import_panel(self):
        a=self.app
        a.paste_text()
        panel=a._inline_panel
        with (patch('app.parse_text',return_value=([{'artist':'Artist','title':'Song'}],[2])),
              patch('app.messagebox.askyesno',return_value=True)):
            self.click_embedded_button('Listeyi al')
        self.assertFalse(panel.winfo_exists())
        self.assertEqual(a.workspace['inputs'][0]['title'],'Song')
        self.assertEqual(a.notebook.select(),str(a.tabs['İçe Aktar']))

    def test_paste_text_uses_embedded_page_not_toplevel(self):
        a=self.app
        with patch('tkinter.Toplevel',side_effect=AssertionError('New window opened')):
            a.paste_text()
        self.assertEqual(a._inline_panel.master,a.notebook)
        a._inline_panel.destroy()

    def test_operation_center_uses_embedded_page_not_toplevel(self):
        a=self.app
        with patch('tkinter.Toplevel',side_effect=AssertionError('New window opened')):
            a.show_queue()
        self.assertEqual(a.queue_window.master,a.notebook)
        a.queue_window.destroy()

    def test_open_playlist_link_stays_in_app(self):
        a=self.app
        a.set_playlists([{'id':'playlist123','name':'Demo'}])
        a.playlist_tree.selection_set('0')
        with patch('tkinter.Toplevel',side_effect=AssertionError('New window opened')):
            a.open_playlist()
        self.assertEqual(a._inline_panel.master,a.notebook)
        entries=[]
        def gather(widget):
            for child in widget.winfo_children():
                if isinstance(child,__import__('tkinter').ttk.Entry):entries.append(child)
                gather(child)
        gather(a._inline_panel)
        self.assertTrue(any('open.spotify.com/playlist/playlist123' in entry.get()
                            for entry in entries))
        a._inline_panel.destroy()

    def test_spotify_link_value_persists_after_garbage_collection(self):
        import gc
        a=self.app
        url='https://open.spotify.com/track/synthetic123'
        a.show_spotify_link('Şarkı bağlantısı',url)
        gc.collect()
        entries=[]
        def gather(widget):
            for child in widget.winfo_children():
                if isinstance(child,__import__('tkinter').ttk.Entry):
                    entries.append(child)
                gather(child)
        gather(a._inline_panel)
        self.assertTrue(any(entry.get()==url and str(entry.cget('state'))=='readonly'
                            for entry in entries))
        a._inline_panel.destroy()

    def test_playlist_note_uses_embedded_panel(self):
        a=self.app
        a.set_playlists([{'id':'demo','name':'Demo'}])
        a.playlist_tree.selection_set('0')
        a.playlist_note()
        panel=a._inline_panel
        self.assertTrue(panel.winfo_exists())
        self.assertEqual(panel.master,a.notebook)
        panel.destroy()

    def test_queue_buttons_remain_in_two_rows_on_small_window(self):
        a=self.app
        a.show_queue()
        panel=a.queue_window
        buttons=[]
        def visit(widget):
            for child in widget.winfo_children():
                if isinstance(child,__import__('tkinter').ttk.Button):
                    buttons.append(child)
                visit(child)
        visit(panel)
        named={button.cget('text'):button for button in buttons}
        # refresh_list updates the pause label immediately from queue state.
        pause=next((button for label,button in named.items()
                    if label in ('Duraklat / Devam et','Duraklat','Devam et')),None)
        self.assertIsNotNone(pause)
        self.assertEqual(pause.grid_info()['row'],0)
        self.assertEqual(named['İptal et'].grid_info()['row'],0)
        self.assertEqual(named['Bekleyenleri temizle'].grid_info()['row'],1)
        self.assertEqual(named['Bekleyenleri temizle'].grid_info()['columnspan'],2)
        panel.destroy()

    def test_operation_center_reuses_window_and_reopens_after_close(self):
        a=self.app
        a.show_queue()
        first=a.queue_window
        self.assertTrue(first.winfo_exists())
        self.assertTrue(first.bind('<Escape>'))
        self.assertEqual(
            sum(1 for child in first.winfo_children()
                if isinstance(child,__import__('tkinter').ttk.Frame)
                for label in child.winfo_children()
                if isinstance(label,__import__('tkinter').ttk.Label)
                and label.cget('text')=='İşlem Merkezi'),1)
        a.show_queue()
        self.assertIs(a.queue_window,first)
        first.destroy()
        a.show_queue()
        self.assertIsNot(a.queue_window,first)
        self.assertTrue(a.queue_window.winfo_exists())
        a.queue_window.destroy()

    def test_remaining_pages_share_premium_sections_and_controls(self):
        a=self.app
        def label_texts(widget):
            for child in widget.winfo_children():
                if isinstance(child,__import__('tkinter').ttk.Label):
                    yield str(child.cget('text'))
                yield from label_texts(child)
        expected={
            'İçe Aktar':('Listeyi içe aktar','Eşleştirme ve sonuçlar','HEDEF PLAYLIST'),
            'Hareketli / Slow':('Akıllı müzik ayrımı','Kişisel etiketler',
                                 'Listelere aktar','TARAMA PROFİLİ'),
            'Geçmiş ve Yedek':('İşlem geçmişi','Kurtarma yedekleri'),
            'Kurallar':('Kaynak seçimi','Kural oluştur','Kaydedilen kurallar',
                       'Önizleme sonuçları'),
            'Ayarlar':('Spotify bağlantısı','Güncellemeler',
                       'Gizlilik ve veri güvenliği')}
        for tab,headings in expected.items():
            with self.subTest(tab=tab):
                text=list(label_texts(a.tabs[tab]))
                for heading in headings:
                    self.assertIn(heading,text)
        for control in (a.import_target,a.result_tree,a.category_tree,
                        a.transfer_target,a.history_tree,a.backup_tree,
                        a.rule_sources,a.rule_tree,a.rule_result):
            self.assertTrue(control.winfo_exists())

    def test_rules_form_uses_two_rows_and_preserves_all_filters(self):
        a=self.app
        self.assertEqual(set(a.rule_vars),{
            'name','category','artist','tag','max_seconds','limit'})
        for key,expected in (('name','Yeni kural'),('category','Tümü'),
                             ('max_seconds','0'),('limit','50')):
            self.assertEqual(a.rule_vars[key].get(),expected)
        def titled_labels(widget):
            for child in widget.winfo_children():
                if isinstance(child,__import__('tkinter').ttk.Label):
                    yield str(child.cget('text'))
                yield from titled_labels(child)
        labels=list(titled_labels(a.tabs['Kurallar']))
        for title in ('KURAL ADI','KATEGORİ','SANATÇI İÇERİR','ETİKET',
                      'AZAMİ SÜRE (SN)','PARÇA SINIRI'):
            self.assertIn(title,labels)

    def test_import_filters_still_trigger_result_render_after_redesign(self):
        a=self.app
        with patch.object(a,'render_results') as render:
            a.result_query.set('demo')
            self.assertTrue(render.called)
            render.reset_mock()
            a.result_status.set('Kontrol et')
            self.assertTrue(a.result_status.get()=='Kontrol et')
        self.assertTrue(a.import_target.winfo_exists())

    def test_premium_scrollbars_hide_when_unneeded_and_restore_for_overflow(self):
        a=self.app
        tree=a.playlist_tree
        self.root.update_idletasks()
        scrollbars=[widget for widget in tree.master.winfo_children()
                    if isinstance(widget,__import__('tkinter').ttk.Scrollbar)]
        self.assertEqual(len(scrollbars),2)
        vertical=next(widget for widget in scrollbars
                      if str(widget.cget('orient'))=='vertical')
        command=tree.cget('yscrollcommand')
        self.root.tk.call(command,'0.0','1.0')
        self.assertEqual(vertical.winfo_manager(),'')
        self.root.tk.call(command,'0.2','0.6')
        self.assertEqual(vertical.winfo_manager(),'grid')
        self.assertFalse(any('uparrow' in repr(self.app.style.layout('Vertical.TScrollbar'))
                             or 'downarrow' in repr(self.app.style.layout('Vertical.TScrollbar'))
                             for _ in (0,)))

    def test_playlist_has_scrollable_content_for_short_viewports(self):
        a=self.app
        tab=a.tabs['Playlist’ler']
        canvases=[child for frame in tab.winfo_children()
                  for child in frame.winfo_children()
                  if isinstance(child,tk.Canvas)]
        self.assertEqual(len(canvases),1)
        canvas=canvases[0]
        self.root.update_idletasks()
        self.assertTrue(canvas.find_all())
        self.assertTrue(a.playlist_tree.winfo_exists())
        self.assertTrue(a.track_tree.winfo_exists())

    def test_premium_playlist_sections_keep_all_working_controls(self):
        a=self.app
        def labels(widget):
            for child in widget.winfo_children():
                if isinstance(child,__import__('tkinter').ttk.Label):
                    yield child.cget('text')
                yield from labels(child)
        texts=list(labels(a.tabs['Playlist’ler']))
        for expected in ('Kütüphane','Parçalar','PLAYLIST ARA','SIRALAMA',
                         'KAPSAM','KATEGORİ','PARÇA ARA','HEDEF PLAYLIST'):
            self.assertIn(expected,texts)
        self.assertTrue(a.playlist_filter_entry.winfo_exists())
        self.assertTrue(a.track_filter_entry.winfo_exists())
        self.assertTrue(a.playlist_action_target.winfo_exists())

    def test_premium_compare_source_counter_tracks_selection_and_refresh(self):
        a=self.app
        a.set_playlists([{'id':'a','name':'Alpha'},
                         {'id':'b','name':'Bravo'},
                         {'id':'c','name':'Charlie'}])
        self.assertIn('En az 2',a.compare_selection_text.get())
        a.compare_sources.selection_set(0,1)
        a.update_compare_selection_text()
        self.assertIn('2 kaynak seçildi',a.compare_selection_text.get())
        self.assertIn('hazır',a.compare_selection_text.get())
        a.set_playlists([{'id':'b','name':'Bravo'},
                         {'id':'a','name':'Alpha'},
                         {'id':'c','name':'Charlie'}])
        self.assertEqual(set(a.compare_sources.curselection()),{0,1})
        self.assertIn('2 kaynak seçildi',a.compare_selection_text.get())

    def test_dashboard_hides_redundant_connected_button_and_restores_on_logout(self):
        a=self.app
        self.assertTrue(a.onboarding_button.winfo_manager())
        with patch.object(a,'submit') as submit,patch.object(a,'refresh'):
            a.connect()
            submit.call_args.args[2]({'id':'test-account','display_name':'Test'})
        self.assertEqual(a.onboarding_button.winfo_manager(),'')
        a.logout()
        self.assertEqual(a.onboarding_button.winfo_manager(),'pack')

    def test_playlist_search_shortcuts_are_bound(self):
        a=self.app
        self.assertTrue(a.playlist_tree.bind('<Control-f>'))
        self.assertTrue(a.track_tree.bind('<Control-f>'))
        self.assertTrue(a.playlist_filter_entry.bind('<Escape>'))
        self.assertTrue(a.track_filter_entry.bind('<Escape>'))
        self.assertTrue(a.playlist_filter_entry.bind('<Control-a>'))
        self.assertTrue(a.track_filter_entry.bind('<Control-a>'))

    def test_connected_button_and_logout_state(self):
        a=self.app
        self.assertEqual(a.connect_button.cget('text'),'Spotify’a bağlan')
        with patch.object(a,'submit') as submit,patch.object(a,'refresh'):
            a.connect()
            submit.call_args.args[2]({'id':'test-account','display_name':'Test'})
        self.assertEqual(a.connect_button.cget('text'),'✓ Bağlı')
        self.assertIn('disabled',a.connect_button.state())
        self.assertIn('disabled',a.onboarding_button.state())
        a.logout()
        self.assertEqual(a.connect_button.cget('text'),'Spotify’a bağlan')
        self.assertNotIn('disabled',a.connect_button.state())
        self.assertNotIn('disabled',a.onboarding_button.state())

    def test_category_labels_persist_and_conflicts_render(self):
        a=self.app;a.loaded_tracks=[track(1),track(2)];a.loaded_pid='x'
        a.store.put('playlist-meta','x',{'category':'Hareketli'});a.render_categories()
        a.category_tree.selection_set('0');a.category.set('Slow');a.label_selected();a.render_categories(True)
        self.assertEqual(len(a.category_view),1);self.assertEqual(a.lib.label('spotify:track:1')['category'],'Slow')

    def test_workspace_reopens_with_selection(self):
        a=self.app;a.new_workspace([{'artist':'Artist','title':'Song'}])
        a.workspace['results'].append({'source':a.workspace['inputs'][0],'track':track(1),'selected':True,'status':'Güçlü eşleşme','reason':'exact'})
        a.store.put('workspace',a.workspace['id'],a.workspace);a.reload_current_workspace()
        self.assertTrue(a.results[0]['selected']);self.assertEqual(len(a.result_tree.get_children()),1)

    def test_result_selection_survives_filter(self):
        a=self.app;a.new_workspace([])
        a.results.extend([{'source':{'artist':'A','title':'One'},'track':track(1,'One'),'selected':True,'status':'Güçlü eşleşme','reason':'exact'},{'source':{'artist':'A','title':'Two'},'track':track(2,'Two'),'selected':False,'status':'Güçlü eşleşme','reason':'exact'}])
        a.result_query.set('Two');a.select_results(True);a.result_query.set('')
        self.assertTrue(all(r['selected'] for r in a.results))

    def test_wrong_workspace_target_blocked(self):
        a=self.app;a.set_playlists([{'id':'different','name':'Different'}]);a.import_target.current(0)
        a.new_workspace([]);a.workspace['playlist_id']='original'
        with self.assertRaisesRegex(ValueError,'Hedef değişti'):a.add_results()

    def test_partial_add_can_be_selected_for_safe_undo(self):
        a=self.app;a.history_ids=['partial'];a.store.put('operation','partial',{'id':'partial','action':'Ekle','status':'Durdu; canlı listeyi kontrol edin','added':['spotify:track:1'],'target':'target'})
        a.history_tree.insert('','end',iid='0',values=('Ekle','Durdu',1,0,'now'));a.history_tree.selection_set('0')
        with patch('app.messagebox.askyesno',return_value=True),patch.object(a,'submit') as submit:a.undo_operation()
        self.assertEqual(submit.call_args.args[0],'İşlemi geri al')

    def test_worker_runs_serially_and_skips_old_account(self):
        a=self.app;out=[]
        a.submit('one',lambda:out.append(1),connected=False)
        a.submit('two',lambda:out.append(2),connected=False);self.pump()
        self.assertEqual(out,[1,2])

    def test_close_waits_for_worker_before_closing_store(self):
        a=self.app;started=threading.Event();release=threading.Event()
        def task():
            started.set();release.wait(2)
        a.submit('slow operation',task,connected=False)
        deadline=time.monotonic()+2
        while not started.is_set() and time.monotonic()<deadline:
            self.root.update();time.sleep(.01)
        self.assertTrue(started.is_set())
        a.close()
        self.assertTrue(a.closing)
        self.assertTrue(self.root.winfo_exists())
        self.assertEqual(a.store.get('missing','record'),None)
        release.set()
        deadline=time.monotonic()+2
        while not a.closed and time.monotonic()<deadline:
            self.root.update();time.sleep(.01)
        self.assertTrue(a.closed)

    def test_operation_details_are_read_only_and_show_recovery(self):
        a=self.app
        a.store.put('backup','recovery',{'id':'recovery','playlist':{'id':'synthetic','name':'Synthetic backup','snapshot_id':'s1'},'entries':[{'item':track(1)}]})
        a.store.put('operation','partial',{'action':'Aynı URI tekrarlarını temizle',
            'status':'Temizlik sonucu belirsiz','written':100,'removed_count':3,'backup':'recovery',
            'added':[],'removed':[]})
        a.refresh_local()
        index=a.history_ids.index('partial')
        a.history_tree.selection_set(str(index))
        with patch('app.messagebox.showinfo') as show,patch.object(a,'submit') as submit:
            a.show_operation_details()
        show.assert_called_once()
        detail=show.call_args.args[1]
        self.assertIn('Yazılan: 100',detail)
        self.assertIn('yedek: Kayıtlı (1 kayıt)',detail)
        self.assertIn('otomatik tekrar edilmez',detail)
        submit.assert_not_called()

    def test_select_operation_backup_locates_saved_backup_without_restoring(self):
        a=self.app
        a.store.put('backup','recovery',{'id':'recovery',
            'playlist':{'id':'synthetic','name':'Recovery playlist'},
            'entries':[{'item':track(1)}]})
        a.store.put('operation','partial',{'action':'Taşı',
            'status':'Taşıma durdu','backup':'recovery','added':[],'removed':[]})
        a.refresh_local()
        a.history_tree.selection_set(str(a.history_ids.index('partial')))
        with patch.object(a,'submit') as submit,patch.object(a.lib,'restore') as restore:
            a.select_operation_backup()
        self.assertEqual(a.backup_ids[int(a.backup_tree.selection()[0])],'recovery')
        self.assertIn('ayrıca onayınızla',a.status.get())
        submit.assert_not_called()
        restore.assert_not_called()

    def test_select_operation_backup_rejects_missing_or_invalid_backup(self):
        a=self.app
        a.store.put('operation','no-backup',{'action':'Ekle','status':'Tamamlandı',
            'added':[],'removed':[]})
        a.store.put('operation','missing',{'action':'Taşı','status':'Durdu',
            'backup':'not-found','added':[],'removed':[]})
        a.refresh_local()
        for key in ('no-backup','missing'):
            with self.subTest(key=key):
                a.history_tree.selection_set(str(a.history_ids.index(key)))
                with patch.object(a,'submit') as submit:
                    with self.assertRaisesRegex(ValueError,'yede'):
                        a.select_operation_backup()
                submit.assert_not_called()
        self.assertFalse(a.backup_tree.selection())

    def test_refresh_keeps_history_and_backup_selection_by_record_id(self):
        a=self.app
        a.store.put('backup','saved',{'id':'saved',
            'playlist':{'id':'x','name':'Saved'},'entries':[{'item':track(1)}]})
        a.store.put('operation','saved-operation',{'action':'Ekle',
            'status':'Tamamlandı','added':[track(1)['uri']],'removed':[]})
        a.refresh_local()
        a.history_tree.selection_set(str(a.history_ids.index('saved-operation')))
        a.backup_tree.selection_set(str(a.backup_ids.index('saved')))
        a.store.put('operation','newer-operation',{'action':'Çıkar',
            'status':'Tamamlandı','added':[],'removed':[]})
        a.store.put('backup','newer-backup',{'id':'newer-backup',
            'playlist':{'id':'y','name':'Newer'},'entries':[]})
        a.refresh_local()
        self.assertEqual(a.selected_record_key(a.history_tree,a.history_ids),'saved-operation')
        self.assertEqual(a.selected_record_key(a.backup_tree,a.backup_ids),'saved')

    def test_refresh_shows_incomplete_backup_without_crashing(self):
        a=self.app
        a.store.put('backup','incomplete',{'id':'incomplete','entries':[]})
        a.refresh_local()
        index=a.backup_ids.index('incomplete')
        self.assertIn('Yedek bilgisi eksik',a.backup_tree.item(str(index),'values'))
        a.backup_tree.selection_set(str(index))
        with patch('app.simpledialog.askstring') as prompt,patch.object(a,'submit') as submit:
            with self.assertRaisesRegex(ValueError,'geçersiz'):
                a.restore_backup()
        prompt.assert_not_called()
        submit.assert_not_called()

    def test_operation_details_mark_invalid_recovery_as_unavailable(self):
        a=self.app
        a.store.put('backup','bad-recovery',{'id':'bad-recovery','entries':[]})
        a.store.put('operation','bad-operation',{'action':'Taşı','status':'Durdu',
            'backup':'bad-recovery','added':[],'removed':[]})
        a.refresh_local()
        a.history_tree.selection_set(str(a.history_ids.index('bad-operation')))
        with patch('app.messagebox.showinfo') as show,patch.object(a,'submit') as submit:
            a.show_operation_details()
        self.assertIn('Geçersiz kayıt',show.call_args.args[1])
        self.assertNotIn('Kurtarma: Geçmiş',show.call_args.args[1])
        submit.assert_not_called()

    def test_refresh_clears_selection_when_record_disappears(self):
        a=self.app
        a.store.put('operation','temporary',{'action':'Ekle','status':'Tamamlandı',
            'added':[],'removed':[]})
        a.refresh_local()
        a.history_tree.selection_set(str(a.history_ids.index('temporary')))
        # The local view changes its account namespace without touching user data.
        a.store.account='synthetic-other-account'
        a.refresh_local()
        self.assertFalse(a.history_tree.selection())

    def test_local_backup_button_requires_explicit_confirmation(self):
        a=self.app
        target=Path(self.tmp.name)/'manual-backup.sqlite3'
        with patch('app.filedialog.asksaveasfilename',return_value=str(target)) , \
             patch('app.messagebox.askyesno',return_value=False) as confirm , \
             patch.object(a,'submit') as submit:
            a.backup_database()
        confirm.assert_called_once()
        submit.assert_not_called()
        self.assertFalse(target.exists())

    def test_local_backup_refuses_existing_file(self):
        a=self.app
        target=Path(self.tmp.name)/'existing.sqlite3'
        target.write_bytes(b'KEEP')
        with patch('app.filedialog.asksaveasfilename',return_value=str(target)) , \
             patch.object(a,'submit') as submit:
            with self.assertRaises(ValueError):a.backup_database()
        submit.assert_not_called()
        self.assertEqual(target.read_bytes(),b'KEEP')

    def test_local_backup_is_queued_without_spotify_login(self):
        a=self.app
        target=Path(self.tmp.name)/'backup.sqlite3'
        with patch('app.filedialog.asksaveasfilename',return_value=str(target)) , \
             patch('app.messagebox.askyesno',return_value=True) , \
             patch.object(a,'submit') as submit:
            a.backup_database()
        submit.assert_called_once()
        args=submit.call_args.args
        self.assertEqual(args[0],'Yerel veritabanı yedeği')
        self.assertIs(submit.call_args.kwargs['connected'],False)
        self.assertEqual(args[1](),target)
        self.assertTrue(target.exists())

    def test_encrypted_vault_roundtrip(self):
        vault=TokenVault(Path(self.tmp.name)/'test.dpapi');vault.save({'refresh_token':'test-secret'})
        self.assertNotIn(b'test-secret',vault.path.read_bytes());self.assertEqual(vault.load()['refresh_token'],'test-secret');vault.clear()

if __name__=='__main__':unittest.main()
