"""Playlist and track presentation for the Playlist Studio Tk workspace.

This mixin owns only view filtering, sorting, selection and local favorites.
Spotify write operations remain in the App/library transaction layer.
"""
from library import artists


class PlaylistViewController:
    def focus_track_search(self):
        self.notebook.select(self.tabs['Playlist’ler']);self.track_filter_entry.focus_set()

    def invert_track_selection(self):
        current=set(self.track_tree.selection())
        for iid in self.track_tree.get_children():
            if iid in current:self.track_tree.selection_remove(iid)
            else:self.track_tree.selection_add(iid)

    def render_playlists(self):
        if not hasattr(self,'playlist_tree'):return
        q=self.playlist_filter.get().strip().casefold()
        selected_ids=set()
        for iid in self.playlist_tree.selection():
            try:selected_ids.add(self.playlist_view[int(iid)]['id'])
            except (IndexError,ValueError,KeyError,TypeError):pass
        focused_id=None
        try:
            focus=self.playlist_tree.focus()
            if focus:focused_id=self.playlist_view[int(focus)]['id']
        except (IndexError,ValueError,KeyError,TypeError):pass
        self.playlist_view=[];rows=[]
        sortable=[]
        for p in self.playlists:
            meta=self.store.get('playlist-meta',p['id'],{})
            if self.favorites_only.get() and not meta.get('favorite'):continue
            category=meta.get('category','Belirsiz');owner=p.get('owner') or {};owner_id=owner.get('id','')
            scope=self.playlist_scope.get()
            if scope=='Sahip olduklarım' and (not owner_id or owner_id!=self.api.user_id):continue
            if scope=='Ortak çalışılan' and not p.get('collaborative') and (not owner_id or owner_id==self.api.user_id):continue
            category_filter=self.playlist_category_filter.get()
            if category_filter!='Tüm kategoriler' and category!=category_filter:continue
            count=self.playlist_count(p);owner_name=owner.get('display_name') or owner_id
            values=(('★ ' if meta.get('favorite') else '')+p['name'],count,owner_name,category,meta.get('folder',''),meta.get('note',''))
            if q and q not in ' '.join(map(str,values)).casefold():continue
            sortable.append((p,meta,values))
        order=self.playlist_sort.get()
        if order=='Ad (A-Z)':sortable.sort(key=lambda item:item[0].get('name','').casefold())
        elif order=='Parça sayısı':sortable.sort(key=lambda item:self.playlist_count(item[0]),reverse=True)
        elif order=='Son açılan':sortable.sort(key=lambda item:item[1].get('last_opened',0),reverse=True)
        elif order=='Sabitleme':sortable.sort(key=lambda item:(not item[1].get('favorite'),item[0].get('name','').casefold()))
        for p,meta,values in sortable:self.playlist_view.append(p);rows.append(values)
        self.fill(self.playlist_tree,rows)
        for index,p in enumerate(self.playlist_view):
            if p['id'] in selected_ids:self.playlist_tree.selection_add(str(index))
            if p['id']==focused_id:self.playlist_tree.focus(str(index))
        selected_count=len(self.playlist_tree.selection())
        self.playlist_summary.set('%s playlist gösteriliyor · %s toplam · %s seçili'%
                                  (len(rows),len(self.playlists),selected_count))

    @staticmethod
    def playlist_count(playlist):
        return (playlist.get('tracks') or playlist.get('items') or {}).get('total',0)

    def reset_playlist_filters(self):
        """Reset all filters before the search variable triggers a single redraw."""
        self.favorites_only.set(False)
        self.playlist_sort.set('Spotify sırası')
        self.playlist_scope.set('Tüm listeler')
        self.playlist_category_filter.set('Tüm kategoriler')
        # build_playlists subscribes to writes on playlist_filter, so setting
        # it last redraws the complete final state, not intermediate filters.
        self.playlist_filter.set('')

    def toggle_favorite(self):
        playlist=self.selected_playlist();meta=self.store.get('playlist-meta',playlist['id'],{})
        meta['favorite']=not meta.get('favorite',False);self.store.put('playlist-meta',playlist['id'],meta);self.render_playlists()

    @staticmethod
    def track_selection_key(track):
        position=track.get('_playlist_position')
        return ('position',position) if position is not None else ('object',id(track))

    def render_tracks(self):
        # Missing playlist positions are not unique: use each row's identity instead.
        selected_keys={self.track_selection_key(track) for track in self.selected_track_rows()} if hasattr(self,'track_tree') else set()
        q=self.track_filter.get().strip().casefold();self.track_view=[];rows=[]
        for t in self.loaded_tracks:
            label=self.lib.label(t.get('uri',''))
            availability='Yerel kayıt' if t.get('is_local') else 'Erişilemiyor' if t.get('unavailable') or t.get('is_playable') is False else 'Spotify kaydı'
            position=t.get('_playlist_position')
            values=(position+1 if position is not None else '',t.get('name',''),artists(t),(t.get('album') or {}).get('name',''),self.duration(t),label['category'],label.get('tags',''),availability)
            if q and q not in ' '.join(map(str,values)).casefold():continue
            self.track_view.append(t);rows.append(values)
        self.fill(self.track_tree,rows)
        for index,track in enumerate(self.track_view):
            if self.track_selection_key(track) in selected_keys:self.track_tree.selection_add(str(index))
        self.update_track_selection()

    def selected_track_rows(self):
        rows=[]
        for iid in self.track_tree.selection():
            try:index=int(iid)
            except ValueError:continue
            if 0<=index<len(self.track_view):rows.append(self.track_view[index])
        return rows

    def update_track_selection(self):
        selected=self.selected_track_rows()
        visible=len(self.track_view)
        total=len(self.loaded_tracks)
        self.track_selection_status.set('%s parça seçili · %s gösteriliyor / %s listede'%(len(selected),visible,total))

