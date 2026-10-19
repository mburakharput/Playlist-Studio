import importlib.util
from pathlib import Path
import unittest
from unittest.mock import patch
from types import SimpleNamespace
import threading

p=Path(__file__).resolve().parent/'spotify_playlist_manager_v3.3.py'
spec=importlib.util.spec_from_file_location('manager_matching',p)
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
def track(artist,title,uri='spotify:track:test'):
 return {'name':title,'artists':[{'name':artist}], 'uri':uri,'type':'track'}

class MatchingTests(unittest.TestCase):
 def test_screenshot_false_matches(self):
  cases=[
   ('Erkin Koray','Gün Doğmuyor','Erkin Koray','Yağmur'),
   ('Barış Manço','Tambur Taksimi - Baykoca Destanı','Barış Manço','Ömrünün Sonbaharında'),
   ('Moğollar','Katip Arzuhalim Yaz Yare Böyle','Özdemir Erdoğan','Katip Arzuhalim Yaz Yare Böyle'),
   ('Moğollar','Garip Çoban','Mustafa Özarslan','Garip Çoban'),
   ('Moğollar','Behind the Dark','Moğollar','Alageyik Destanı'),
   ('3 Hürel','Ve Ölüm','3 Hürel','Sevenler Ağlarmış'),
   ('3 Hürel','Diday Dom','3 Hürel','Bir Sevmek Bin Defa Ölmek Demekmiş'),
   ('3 Hürel','Pembelikler','Mode XL','Pembeler'),
   ('3 Hürel','Aşk Davası','3 Hürel','Sana Değmez'),
   ('Ersen & Dadaşlar','Bugün Bana Yarın Sana','Şekersiz','Bugünün Yarını Duvar'),
   ('Ersen ve Dadaşlar','Hor Görme Garibi','Erkin Koray','Hor Görme Garibi'),
   ('Selda Bağcan','Nasır','Selda Bağcan','Nasırlı Eller'),
   ('Esin Afşar','Gurbet Yorganı','Seren Saraç','GURBET'),
   ('Esin Afşar','Halalay','Arzu','Halaylar'),
   ('Alpay','Bekledim Yıllar Boyu','Alpay','Beklediğim Yine'),
   ('Zafer Dilek','Çarşamba Çiftetellisi','Zafer Dilek','Çarşambayı Sel Aldı'),
   ('Gökçen Kaynatan','Sihirbaz','Moğollar','Sihirli Ay'),
   ('Derdiyoklar İkilisi','Ötme Bülbül','Kardeş Türküler','Ötme Bülbül'),
   ('Derdiyoklar','Gurbetçi','Özdemir Erdoğan','Gurbet'),
   ('Beyaz Kelebekler','Ne Tadı Var Bu Dünyanın','Gökçe Kılınçer','Ne Tadı Var Bu Dünyanın'),
   ('Kerem Güney','Ağlaya Ağlaya','Gevende','Ağlaya Ağlaya'),
   ('Arif Sağ','Osman Pehlivan','Dönüşüm','Osman Pehlivan 1972'),
   ('Ümit Aksu Orkestrası','Bermuda Şeytan Üçgeni','Gaye Su Akyol, Simple Symmetry','Berduş - Simple Symmetry Remix'),
   ('Atlantik 74','My Love','Route 94, Jess Glynne','My Love'),
   ('Ünol Büyükgönenç','Dostum Dostum','Selda Bağcan','Dostum Dostum'),
   ('Ünol Büyükgönenç','Kızıl Dere','Pilli Bebek','Kızıl Gerdan'),
   ('Cem Karaca','Hudey Hudey','Moğollar','Hudey Hudey'),
   ('Erkin Koray','Mecnun','Buray','Mecnun'),
   ('Selda Bağcan','Kalktı Göç Eyledi Avşar Elleri','Muharrem Ertaş','Kalktı Göç Eyledi Avşar Elleri'),
   ('Ersen ve Dadaşlar','Gurbet','Ersen ve Dadaşlar','Bir Yiğit Gurbete Gitse (Kırıklare Köyresi)'),
   ('Selda Bağcan','Aldırma Gönül','Selda Bağcan','Anayasso - Acıyı Bal Eyledik - Aldırma Gönül - Ben Bir Papatyayım'),
  ]
  for ar,ti,sa,st in cases:
   with self.subTest(title=ti):
    row=m.matching_row(ar,ti,[track(sa,st)],{'spotify:track:test'})
    self.assertEqual(row[6],'Bulunamadi');self.assertEqual(row[7],'')
 def test_exact_and_existing(self):
  t=track('Erkin Koray','Cemalim')
  self.assertEqual(m.matching_row('Erkin Koray','Cemalim',[t],set())[0],'OK')
  self.assertEqual(m.matching_row('Erkin Koray','Cemalim',[t],{t['uri']})[6],'Zaten var')
 def test_collaborators_and_turkish(self):
  t=track('Özel Türkbaş',"Ozel's Dance Routine");t['artists'].append({'name':'John Tatasopoulos'})
  self.assertTrue(m.match_quality('Ozel Turkbas',"Ozel's Dance Routine",t)[1])
  self.assertTrue(m.match_quality('Ersen & Dadaşlar','Gurbet',track('Ersen ve Dadaşlar','Gurbet'))[1])
 def test_remaster_vs_versions(self):
  self.assertTrue(m.match_quality('Erkin Koray','Cemalim',track('Erkin Koray','Cemalim - 2020 Remastered'))[1])
  for name in ('Acı Doktor - Kısım 2','Acı Doktor - Live','Acı Doktor - Remix'):
   row=m.matching_row('Cem Karaca','Acı Doktor',[track('Cem Karaca',name)],{'spotify:track:test'})
   self.assertEqual(row[6],'Kontrol et');self.assertEqual(row[0],'')
 def test_missing_and_malformed(self):
  for items in ([],[None],[{}],[track('','Cemalim')],[track('Erkin Koray','')]):
   self.assertEqual(m.matching_row('Erkin Koray','Cemalim',items,set())[6],'Bulunamadi')
  self.assertEqual(m.matching_row('','Cemalim',[track('Erkin Koray','Cemalim')],set())[6],'Bulunamadi')
 def test_exact_wins_over_partial(self):
  partial=track('Cem Karaca','Acı Doktor - Kısım 2','spotify:track:partial');exact=track('Cem Karaca','Acı Doktor','spotify:track:exact')
  self.assertEqual(m.best_match('Cem Karaca','Acı Doktor',[partial,exact])[0],exact)
 def test_fallback_after_nonempty_bad_response(self):
  with patch.object(m,'api',side_effect=[{'tracks':{'items':[track('Buray','Mecnun')]}},{'tracks':{'items':[track('Erkin Koray','Mecnun','spotify:track:right')]}}]) as api:
   candidates=m.search_candidates('Erkin Koray','Mecnun','fake')
   self.assertEqual(api.call_count,2);self.assertTrue(m.best_match('Erkin Koray','Mecnun',candidates)[2])
 def test_scan_counts_do_not_count_wrong_existing(self):
  app=m.App.__new__(m.App);app.tok='fake';app.post=lambda f:f();app.apply_filter=lambda:None
  app.scan_generation=0;app.scan_cancel=threading.Event();app.cancel_button=SimpleNamespace(configure=lambda **kw:None)
  class Var:
   def set(self,value):self.value=value
  for name in ('st','card_total','card_have','card_good','card_check','card_missing'):setattr(app,name,Var())
  with patch.object(m,'api',return_value={'items':[{'item':track('Buray','Mecnun')}]}),patch.object(m,'search_candidates',return_value=[track('Buray','Mecnun')]):
   app._scan({'id':'fake'},[('Erkin Koray','Mecnun')])
  self.assertEqual(app.card_have.value,'Mevcut: 0');self.assertEqual(app.card_missing.value,'Bulunamadi: 1')

if __name__=='__main__':unittest.main(verbosity=2)
