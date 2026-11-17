"""Preview tests use synthetic tracks and never connect to Spotify."""
import unittest
from edit_preview import removal_preview, move_preview


def song(number, position):
    return {'name':'Song %s'%number,'artists':[{'name':'Artist'}],
            'uri':'spotify:track:%s'%number,'_playlist_position':position}


class PreviewTests(unittest.TestCase):
    def test_remove_preview_keeps_distinct_duplicate_positions(self):
        first=song(1,0)
        duplicate=song(1,2)
        preview=removal_preview([duplicate,first])
        self.assertIn('2 parça çıkarılacak',preview)
        self.assertIn('1. Artist — Song 1',preview)
        self.assertIn('3. Artist — Song 1',preview)

    def test_remove_rejects_unknown_or_duplicate_position(self):
        for tracks in ([song(1,None)],[song(1,2),song(2,2)],[]):
            with self.subTest(tracks=tracks),self.assertRaises(ValueError):
                removal_preview(tracks)

    def test_move_down_preview_computes_correct_insert_before(self):
        tracks=[song(i,i) for i in range(5)]
        start,length,target,text=move_preview(tracks,[tracks[1],tracks[2]],1,5)
        self.assertEqual((start,length,target),(1,2,4))
        self.assertIn('Song 3',text)
        self.assertEqual([track['_playlist_position'] for track in tracks],[0,1,2,3,4])

    def test_move_up_preview_computes_correct_insert_before(self):
        tracks=[song(i,i) for i in range(5)]
        start,length,target,text=move_preview(tracks,[tracks[2],tracks[3]],-1,5)
        self.assertEqual((start,length,target),(2,2,1))
        self.assertIn('yukarı',text)

    def test_move_rejects_noncontiguous_or_boundary_selection(self):
        tracks=[song(i,i) for i in range(5)]
        for selection,direction in [([tracks[1],tracks[3]],1),([tracks[0]],-1),([tracks[4]],1)]:
            with self.subTest(selection=selection,direction=direction),self.assertRaises(ValueError):
                move_preview(tracks,selection,direction,5)

    def test_move_rejects_partial_position_data(self):
        tracks=[song(i,i) for i in range(5)]
        tracks[3].pop('_playlist_position')
        with self.assertRaises(ValueError):
            move_preview(tracks,[tracks[1]],1,5)


if __name__=='__main__':
    unittest.main()
