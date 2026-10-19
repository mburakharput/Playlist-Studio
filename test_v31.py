import ast, importlib.util, unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
p=Path(__file__).resolve().parent / 'spotify_playlist_manager_v3.3.py'
spec=importlib.util.spec_from_file_location('manager',p)
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
class Tests(unittest.TestCase):
 def test_syntax_and_geometry_options(self):
  tree=ast.parse(p.read_text(encoding='utf-8'))
  allowed={'pack':{'side','fill','expand','padx','pady','ipadx','ipady','anchor','before','after','in_'},'grid':{'row','column','rowspan','columnspan','sticky','padx','pady','ipadx','ipady','in_'},'place':{'x','y','relx','rely','width','height','relwidth','relheight','anchor','bordermode','in_'}}
  for n in ast.walk(tree):
   if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr in allowed:
    for k in n.keywords:self.assertIn(k.arg,allowed[n.func.attr])
 def test_normalization(self):
  self.assertEqual(m.norm('Çığ ÖŞÜ & ÂÎÛ'),'cig osu ve aiu');self.assertEqual(m.sim('Cemalim','cemalim'),1)
 def test_error_callback(self):
  app=m.App.__new__(m.App);callbacks=[];app.post=callbacks.append
  def fail():raise ValueError('test error')
  with patch.object(m.messagebox,'showerror') as show:
   app.guard(fail);callbacks[0]();show.assert_called_once_with('Hata','test error')
 def test_pagination_and_null_items(self):
  app=m.App.__new__(m.App);app.tok='mock'
  with patch.object(m,'api',side_effect=[{'items':[{'track':{'uri':'spotify:track:a'}},{'track':None}],'next':'next'},{'items':[{'item':{'uri':'spotify:track:b'}}]}]):
   self.assertEqual(len(app.playlist_items({'id':'x'})),2)
 def test_add_batches_and_partial_failure(self):
  app=m.App.__new__(m.App);app.tok='mock';app.post=lambda f:None
  app.playlist_items=lambda p:[]
  uris=['spotify:track:'+str(i) for i in range(205)]
  with patch.object(m,'api') as api:
   app._add('original',uris);self.assertEqual([len(c.args[3]['uris']) for c in api.call_args_list],[100,100,5]);self.assertEqual(app.last_playlist_id,'original')
  with patch.object(m,'api',side_effect=[{},RuntimeError('failure')]):
   with self.assertRaises(RuntimeError):app._add('original',uris)
   self.assertEqual(app.last_added,uris[:100])
 def test_undo_original_playlist(self):
  app=m.App.__new__(m.App);app.tok='mock';app.last_added=['spotify:track:a'];app.last_playlist_id='original';app.bg=lambda f:f();app.post=lambda f:None
  app.busy=False
  with patch.object(m.messagebox,'askyesno',return_value=True),patch.object(m,'api') as api:
   app.undo_last();self.assertIn('/original/items',api.call_args.args[0]);self.assertEqual(app.last_added,[])
 def test_filter_and_selection_persistence(self):
  app=m.App.__new__(m.App)
  row=('OK','Erkin','Cemalim','Erkin','Cemalim','100','Guclu eslesme','spotify:track:a')
  app.all_display_rows=[row];app.tv=SimpleNamespace(get_children=lambda:['0'],item=lambda i,k:row[:7] if k=='values' else ('spotify:track:b','manual'))
  app.save_visible_rows();self.assertEqual(app.all_display_rows[0][7],'spotify:track:b')
  app.filter_var=SimpleNamespace(get=lambda:'cemalim');app.status_filter=SimpleNamespace(get=lambda:'Tumu');app.render_rows=lambda rows:setattr(app,'rendered',rows)
  app.apply_filter();self.assertEqual(len(app.rendered),1)
if __name__=='__main__':unittest.main(verbosity=2)
