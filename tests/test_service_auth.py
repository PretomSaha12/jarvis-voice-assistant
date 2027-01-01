import asyncio
import unittest

from auth.service_auth import ServiceAuth, allowed_hosts, checked_listener, checked_upstream

KEY, OTHER, SHORT = 'k' * 32, 'o' * 32, 's' * 31
HERE, THERE = '100.64.0.1', '100.64.0.2'      # example addresses, not real machines


def call(headers, path='/work', method='POST', kind='http'):
    """Send one request through the middleware. Returns (reached the application, messages sent)."""
    reached, sent = [], []

    async def app(scope, receive, send):
        reached.append(scope['path'])

    async def send(message):
        sent.append(message)

    scope = {'type': kind, 'method': method, 'path': path, 'headers': headers}
    asyncio.run(ServiceAuth(app, (KEY, OTHER))(scope, None, send))
    return bool(reached), sent


class ListenerTests(unittest.TestCase):
    def test_wildcards_are_refused_in_every_spelling(self):
        for host in ('0.0.0.0', '::', '::ffff:0.0.0.0', '224.0.0.1', 'example.org', ''):
            with self.assertRaises(ValueError, msg=host):
                checked_listener(host, (KEY,), {THERE})

    def test_loopback_needs_nothing_and_the_network_needs_everything(self):
        self.assertEqual(checked_listener('127.0.0.1', (), set()), '127.0.0.1')
        self.assertEqual(checked_listener(HERE, (KEY,), {THERE}), HERE)
        for keys, upstreams in (((), {THERE}), ((KEY,), set()), ((SHORT,), {THERE}), ((KEY, SHORT), {THERE}),
                                ((KEY, KEY), {THERE})):
            with self.assertRaises(ValueError) as caught:
                checked_listener(HERE, keys, upstreams)
            self.assertNotIn(SHORT, str(caught.exception))


class UpstreamTests(unittest.TestCase):
    def test_only_a_listed_host_with_a_long_key(self):
        url = f'http://{THERE}:8081'
        self.assertEqual(checked_upstream(url, KEY, {THERE}), url)
        for bad, key in ((url, ''), (url, SHORT), ('http://100.64.0.3:8081', KEY), (f'https://{THERE}', KEY),
                         (f'http://user@{THERE}', KEY), (f'http://{THERE}?key=x', KEY), (f'http://{THERE}:99999', KEY)):
            with self.assertRaises(ValueError, msg=bad):
                checked_upstream(bad, key, {THERE})

    def test_the_list_takes_no_wildcard(self):
        self.assertEqual(allowed_hosts(f' {THERE}, Voice.Example '), {THERE, 'voice.example'})
        with self.assertRaises(ValueError):
            allowed_hosts('*')


class MiddlewareTests(unittest.TestCase):
    def test_the_right_key_gets_through(self):
        for key in (KEY, OTHER):
            self.assertEqual(call([(b'authorization', f'Bearer {key}'.encode())]), (True, []))

    def test_everything_else_stops_before_the_application(self):
        good = (b'authorization', f'Bearer {KEY}'.encode())
        for headers in ([], [(b'authorization', b'Bearer wrong')], [(b'authorization', f'Basic {KEY}'.encode())],
                        [good, good]):
            reached, sent = call(headers)
            self.assertEqual((reached, sent[0]['status']), (False, 401), headers)
            self.assertNotIn(KEY.encode(), sent[1]['body'])

    def test_a_websocket_is_closed(self):
        self.assertEqual(call([], kind='websocket'), (False, [{'type': 'websocket.close', 'code': 1008}]))

    def test_only_get_health_is_open(self):
        self.assertTrue(call([], path='/health', method='GET')[0])
        for path, method in (('/health', 'POST'), ('/health/', 'GET'), ('/work', 'GET')):
            self.assertFalse(call([], path=path, method=method)[0], path)

    def test_no_key_is_an_error_and_not_an_open_door(self):
        with self.assertRaises(ValueError):
            ServiceAuth(None, ())


if __name__ == '__main__':
    unittest.main()
