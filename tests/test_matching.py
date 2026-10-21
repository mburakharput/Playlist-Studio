import json
import unittest
from pathlib import Path
from matching import best_match, match_quality, norm

def track(artist,title,uri='spotify:track:x'):
    return {'name':title,'artists':[{'name':artist}],'uri':uri,'type':'track'}

class MatchingTests(unittest.TestCase):
    def test_previous_31_false_matches_stay_rejected(self):
        cases=json.loads(Path(__file__).with_name('false_matches.json').read_text(encoding='utf-8'))
        for ar,ti,sa,st in cases:
            with self.subTest(artist=ar,title=ti):self.assertIsNone(best_match(ar,ti,[track(sa,st)]))

    def test_turkish_normalization(self):self.assertEqual(norm('Çığ ÖŞÜ & ÂÎÛ'),'cig osu ve aiu')

    def test_exact_beats_live(self):
        exact=track('Cem Karaca','Acı Doktor');live=track('Cem Karaca','Acı Doktor - Live')
        self.assertEqual(best_match('Cem Karaca','Acı Doktor',[live,exact])[0],exact)
        self.assertFalse(match_quality('Cem Karaca','Acı Doktor',live)[1])

    def test_remaster_keeps_strong_match(self):self.assertTrue(match_quality('Erkin Koray','Cemalim',track('Erkin Koray','Cemalim - 2020 Remastered'))[1])

    def test_collaborators_do_not_break_match(self):
        t=track('Özel Türkbaş','Dance');t['artists'].append({'name':'Other'})
        self.assertTrue(match_quality('Ozel Turkbas','Dance',t)[1])

    def test_malformed_candidates(self):self.assertIsNone(best_match('Artist','Song',[None,{},track('','Song')]))

if __name__=='__main__':unittest.main()
