"""Spotify retry/backoff regression tests. No network, accounts or user data."""
import io
import time
import unittest
import urllib.error
from unittest.mock import Mock, patch

from spotify import Spotify, SpotifyError, Cancelled, retry_after_seconds


class SpotifyRetryTests(unittest.TestCase):
    def setUp(self):
        self.api = Spotify(Mock(load=Mock(return_value={})))
        self.api.session = {'access_token': 'synthetic-token', 'expires_at': time.time() + 3600}
        self.api.control = Mock()
        self.api.control.check.return_value = None

    def rate_limit(self, retry):
        return urllib.error.HTTPError(
            'https://api.spotify.com/v1/me', 429, 'Too Many Requests',
            {'Retry-After': retry}, io.BytesIO(b'{"error":"rate limit"}')
        )

    def test_parses_only_finite_bounded_retry_seconds(self):
        for value, expected in [('0', 0.0), ('2', 2.0), ('30', 30.0), ('0.5', 0.5)]:
            with self.subTest(value=value):
                self.assertEqual(retry_after_seconds(value), expected)

    def test_invalid_retry_values_are_rejected(self):
        for value in ('NaN', 'Infinity', '-1', '31', 'not-a-number', '', None,
                      'Wed, 21 Oct 2026 07:28:00 GMT', '1e309'):
            with self.subTest(value=value):
                self.assertIsNone(retry_after_seconds(value))

    def test_invalid_header_does_not_crash_with_value_error(self):
        with patch('spotify.urllib.request.urlopen', side_effect=self.rate_limit('nan')):
            with self.assertRaises(SpotifyError) as caught:
                self.api.request('/me')
        self.assertEqual(caught.exception.status, 429)
        self.api.control.wait.assert_not_called()

    def test_bounded_get_retries(self):
        response = Mock()
        response.__enter__ = Mock(return_value=io.BytesIO(b'{}'))
        response.__exit__ = Mock(return_value=False)
        with patch('spotify.urllib.request.urlopen', side_effect=[self.rate_limit('0'), response]) as opened:
            self.assertEqual(self.api.request('/me'), {})
        self.assertEqual(opened.call_count, 2)
        self.api.control.wait.assert_called_once_with(0.0)

    def test_post_is_never_retried_after_rate_limit(self):
        with patch('spotify.urllib.request.urlopen', side_effect=self.rate_limit('1')) as opened:
            with self.assertRaises(SpotifyError):
                self.api.request('/me/playlists', 'POST', {'name': 'test'})
        self.assertEqual(opened.call_count, 1)
        self.api.control.wait.assert_not_called()

    def test_cancel_during_retry_prevents_second_request(self):
        self.api.control.wait.side_effect = Cancelled()
        with patch('spotify.urllib.request.urlopen', side_effect=self.rate_limit('1')) as opened:
            with self.assertRaises(Cancelled):
                self.api.request('/me')
        self.assertEqual(opened.call_count, 1)


if __name__ == '__main__':
    unittest.main()
