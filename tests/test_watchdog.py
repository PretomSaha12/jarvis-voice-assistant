import datetime as dt
from pathlib import Path
import tempfile
import unittest

from watchdog.watchdog import DOWN, UP, State, check

NOON = dt.datetime(2026, 1, 1, 12, 0, tzinfo=dt.timezone.utc)


class WatchdogTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / 'state.json'
        self.now, self.up, self.push_works, self.sent = NOON, True, True, []

    def push(self, text):
        if self.push_works:
            self.sent.append(text)
        return self.push_works

    def run_checks(self, count, up, minutes=2):
        for _ in range(count):
            said = check(self.path, self.now, lambda: up, self.push)
            self.now += dt.timedelta(minutes=minutes)
        return said

    def test_one_lost_packet_is_not_an_outage(self):
        self.run_checks(2, up=False)
        self.run_checks(1, up=True)
        self.run_checks(2, up=False)
        self.assertEqual(self.sent, [])

    def test_an_outage_is_one_alert_and_one_all_clear(self):
        self.run_checks(20, up=False)
        self.run_checks(5, up=True)
        self.assertEqual(self.sent, [DOWN, UP])

    def test_an_alert_that_did_not_get_out_is_tried_again(self):
        self.push_works = False
        self.run_checks(4, up=False)
        self.push_works = True
        self.run_checks(2, up=False)
        self.assertEqual(self.sent, [DOWN])

    def test_a_flapping_server_is_one_alert_an_hour(self):
        for _ in range(3):
            self.run_checks(3, up=False)
            self.run_checks(1, up=True)
        self.assertEqual(self.sent.count(DOWN), 1)

    def test_old_misses_do_not_count_after_a_pause(self):
        self.run_checks(2, up=False)
        self.now += dt.timedelta(hours=8)
        self.run_checks(1, up=False)
        self.assertEqual(self.sent, [])

    def test_a_damaged_state_file_starts_over(self):
        for text in ('', '[]', '{"misses": "many"}', '{"misses": 9, "checked": "2026-01-01T12:00:00"}'):
            self.path.write_text(text)
            self.assertEqual(State.read(self.path), State(), text)

    def test_the_state_file_is_private(self):
        self.run_checks(1, up=True)
        self.assertEqual(self.path.stat().st_mode & 0o777, 0o600)


if __name__ == '__main__':
    unittest.main()
