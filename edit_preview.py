"""Read-only previews for selected Spotify playlist edits.

No API access, database writes or side effects. An edit is dispatched only
after the caller separately obtains user confirmation.
"""
from library import artists


def describe(track):
    return '%s — %s' % (artists(track), track.get('name', ''))


def removal_preview(tracks):
    if not tracks:
        raise ValueError('Çıkarılacak parçaları seçin.')
    if len(tracks) > 100:
        raise ValueError('Bir seferde en fazla 100 parça çıkarabilirsiniz.')
    positions = []
    for track in tracks:
        position = track.get('_playlist_position')
        if type(position) is not int or position < 0:
            raise ValueError('Seçilen parçanın listedeki konumu bilinmiyor. Playlist’i yeniden açın.')
        positions.append(position)
    if len(set(positions)) != len(positions):
        raise ValueError('Aynı playlist konumu birden fazla seçildi. Listeyi yeniden açın.')
    ordered = [track for _, track in sorted(zip(positions, tracks), key=lambda pair: pair[0])]
    text = '\n'.join('%s. %s' % (track['_playlist_position'] + 1, describe(track)) for track in ordered[:12])
    if len(ordered) > 12:
        text += '\n… ve %s parça daha' % (len(ordered) - 12)
    return '%s parça çıkarılacak. İşlem öncesi playlist yedeği alınır.\n\n%s' % (len(ordered), text)


def move_preview(loaded_tracks, selected_tracks, direction, count):
    if direction not in (-1, 1):
        raise ValueError('Geçersiz sıralama yönü.')
    if not selected_tracks:
        raise ValueError('Sırası değiştirilecek parçaları seçin.')
    if len(loaded_tracks) != count:
        raise ValueError('Playlist eksik veya erişilemeyen kayıt içeriyor.')
    positions = [track.get('_playlist_position') for track in selected_tracks]
    if any(type(pos) is not int for pos in positions):
        raise ValueError('Sıralama için parça konumları bilinmeli.')
    positions = sorted(positions)
    if len(set(positions)) != len(positions) or positions != list(range(positions[0], positions[-1] + 1)):
        raise ValueError('Birlikte taşınacak parçalar bitişik olmalı.')
    start, length = positions[0], len(positions)
    if start < 0 or start + length > count:
        raise ValueError('Seçim playlist sınırları dışında.')
    insert_before = start - 1 if direction == -1 else start + length + 1
    if insert_before < 0 or insert_before > count:
        raise ValueError('Seçim zaten playlist sınırında.')
    by_position = {track.get('_playlist_position'): track for track in loaded_tracks}
    if len(by_position) != count or set(by_position) != set(range(count)):
        raise ValueError('Playlist sıra bilgileri eksik. Listeyi yeniden açın.')
    block = [by_position[pos] for pos in positions]
    neighbor_pos = start - 1 if direction == -1 else start + length
    neighbor = by_position[neighbor_pos]
    label = 'Yukarı' if direction == -1 else 'Aşağı'
    lines = '\n'.join('• %s' % describe(track) for track in block[:10])
    if length > 10:
        lines += '\n… ve %s parça daha' % (length - 10)
    return (start, length, insert_before,
            '%s parça bir sıra %s taşınacak.\n\n%s\n\nYer değiştirilecek komşu parça: %s\n\n'
            'İşlem öncesi playlist yedeği alınır.' % (length, label.lower(), lines, describe(neighbor)))
