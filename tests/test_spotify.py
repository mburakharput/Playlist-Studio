import io
import json
import time
import unittest
import urllib.error
from unittest.mock import Mock, patch
from spotify import Spotify, Control, Cancelled


class Response(io.BytesIO):
    def __enter__(self):return self
    def __exit__(self,*args):self.close()

def response(value):return Response(json.dumps(value).encode())
def error(code, payload='', headers=None):return urllib.error.HTTPError('https://api.spotify.com/v1/me',code,'failure',headers or {},io.BytesIO(payload.encode()))


class TransportTests(unittest.TestCase):
    def setUp(self):
        self.vault=Mock();self.vault.load.return_value={}
        self.api=Spotify(self.vault)
        self.api.session={'access_token':'fake','refresh_token':'refresh','expires_at':time.time()+3600}
        self.api.control.wait=Mock()

    def test_expired_token_refreshes_and_preserves_refresh_token(self):
        self.api.session['expires_at']=0
        with patch('spotify.urllib.request.urlopen',side_effect=[response({'access_token':'new','expires_in':3600}),response({'id':'me'})]) as urlopen:
            self.assertEqual(self.api.request('/me')['id'],'me')
        self.assertEqual(self.api.session['refresh_token'],'refresh')
        self.assertEqual(urlopen.call_args.args[0].get_header('Authorization'),'Bearer new')
        self.vault.save.assert_called_once()

    def test_unauthorized_refreshes_once(self):
        with patch('spotify.urllib.request.urlopen',side_effect=[error(401),response({'access_token':'new'}),response({'id':'me'})]) as urlopen:
            self.assertEqual(self.api.request('/me')['id'],'me')
        self.assertEqual(urlopen.call_count,3)

    def test_429_get_retries_bounded(self):
        with patch('spotify.urllib.request.urlopen',side_effect=[error(429,headers={'Retry-After':'1'}),response({'items':[]})]) as urlopen:
            self.api.request('/me/playlists')
        self.assertEqual(urlopen.call_count,2);self.api.control.wait.assert_called_once_with(1)

    def test_quota_error_never_retries(self):
        with patch('spotify.urllib.request.urlopen',side_effect=error(429,'{"reason":"QUOTA_EXCEEDED"}')) as urlopen:
            with self.assertRaisesRegex(RuntimeError,'kotası'):self.api.request('/me/playlists')
        self.assertEqual(urlopen.call_count,1)

    def test_post_network_error_not_retried(self):
        with patch('spotify.urllib.request.urlopen',side_effect=urllib.error.URLError('offline')) as urlopen:
            with self.assertRaises(RuntimeError):self.api.request('/playlists/x/items','POST',{'uris':['spotify:track:a']})
        self.assertEqual(urlopen.call_count,1)

    def test_post_server_error_not_retried(self):
        with patch('spotify.urllib.request.urlopen',side_effect=error(503)) as urlopen:
            with self.assertRaises(RuntimeError):self.api.request('/playlists/x/items','POST',{'uris':['spotify:track:a']})
        self.assertEqual(urlopen.call_count,1)

    def test_get_transient_error_retries(self):
        with patch('spotify.urllib.request.urlopen',side_effect=[error(503),response({'id':'me'})]) as urlopen:
            self.api.request('/me')
        self.assertEqual(urlopen.call_count,2)

    def test_external_pagination_url_rejected(self):
        with self.assertRaises(ValueError):self.api.request('https://example.com/steal-token')

    def test_cancellation_stops_request(self):
        self.api.control.cancelled.set()
        with patch('spotify.urllib.request.urlopen') as urlopen:
            with self.assertRaises(Cancelled):self.api.request('/me')
        urlopen.assert_not_called()

    def test_cancel_while_paused(self):
        control=Control();control.paused.set();control.cancelled.set()
        with self.assertRaises(Cancelled):control.check()

    def test_client_change_does_not_reuse_saved_session(self):
        vault=Mock();vault.load.return_value={'client_id':'other','access_token':'secret'}
        self.assertEqual(Spotify(vault).session,{})

if __name__=='__main__':unittest.main()
