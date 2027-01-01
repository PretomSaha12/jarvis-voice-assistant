"""The policy fails closed. Several tests walk through every action in every context."""
import itertools
import unittest

from policy.risk import (APPROVALS, ASK, CONFIRM_EVERY_TIME, CONTENT, FRESH, INITIATIVE, MODEL, NONE, REFUSE,
                         REGISTRY, REMEMBERED, ROUTINE, RUN, TABLE, USER, Action, Context, Registry, decide)

NEVER = [row.name for row in TABLE if row.risk_class == 'R3']
CHANGES = [row.name for row in TABLE if row.risk_class == 'R2']


def every_context():
    for origin, guest, approval, target in itertools.product(
            (USER, INITIATIVE, ROUTINE, CONTENT, MODEL, 'guest', '', None), (False, True),
            sorted(APPROVALS), ('', 'plug', 'lock')):
        yield Context(origin, guest=guest, approval=approval, target=target)


class PolicyTests(unittest.TestCase):
    def test_an_unknown_action_is_refused(self):
        for action in ('launch_missiles', '', 'GET_TIME', 'get_time ', None, 7, b'get_time', ['get_time']):
            self.assertEqual(decide(action, Context(USER, approval=FRESH)).reason, 'unknown_action', repr(action))

    def test_never_means_never(self):
        for name, context in itertools.product(NEVER, every_context()):
            self.assertEqual(decide(name, context).reason, 'never')

    def test_text_the_assistant_read_cannot_start_an_action(self):
        for origin, row, approval in itertools.product((CONTENT, MODEL, 'email', '', None), TABLE, APPROVALS):
            self.assertEqual(decide(row.name, Context(origin, approval=approval)).outcome, REFUSE, (origin, row.name))

    def test_a_real_change_asks_without_a_yes(self):
        for name, origin in itertools.product(CHANGES, (USER, INITIATIVE, ROUTINE)):
            self.assertEqual(decide(name, Context(origin, target='plug')).outcome, ASK, name)

    def test_a_guest_cannot_change_anything_even_with_a_yes(self):
        for name, approval in itertools.product(CHANGES, APPROVALS):
            self.assertEqual(decide(name, Context(USER, guest=True, approval=approval)).reason, 'guest_mode')

    def test_dangerous_devices_ask_every_time(self):
        for kind, approval in itertools.product(sorted(CONFIRM_EVERY_TIME), (NONE, REMEMBERED)):
            decision = decide('home_act', Context(USER, approval=approval, target=kind))
            self.assertEqual((decision.outcome, decision.confirm), (ASK, True), kind)

    def test_a_different_spelling_does_not_slip_past_the_list(self):
        for kind in ('locks', 'lock.front_door', 'Garage Door', 'space_heater', 'lock\u200b', 'l\u043eck',
                     '\uff4c\uff4f\uff43\uff4b', 'plug;lock', '', '  ', ' -_. '):
            decision = decide('home_act', Context(USER, approval=REMEMBERED, target=kind))
            self.assertEqual((decision.outcome, decision.reason), (ASK, 'confirm_every_time'), repr(kind))
        for kind in ('plug', 'Desk Light', 'fan'):
            self.assertEqual(decide('home_act', Context(USER, approval=REMEMBERED, target=kind)).outcome, RUN, kind)

    def test_a_bad_context_is_refused(self):
        for context in (None, 'user', {'origin': USER}, Context(USER, approval=True), Context(USER, guest=0),
                        Context(USER, target=None)):
            self.assertEqual(decide('get_time', context).reason, 'bad_context', repr(context))

    def test_decide_never_raises(self):
        class Broken:
            def get(self, name):
                raise RuntimeError('registry unavailable')
        self.assertEqual(decide('get_time', Context(USER), Broken()).reason, 'error')

    def test_nothing_runs_without_a_ground(self):
        for row, context in itertools.product(TABLE, every_context()):
            if decide(row.name, context).outcome == RUN and row.risk_class == 'R2':
                self.assertFalse(context.guest)
                standing = context.approval == REMEMBERED and row.remember and context.origin == USER
                self.assertTrue(context.approval == FRESH or (standing and context.target != 'lock'), (row, context))

    def test_a_registry_refuses_bad_rows_and_replacements(self):
        for rows in ([Action('x', 'R9', 'x')], [Action('', 'R0', 'x')], [Action('x', 'R0', 'x', remember=True)],
                     [Action('x', 'R0', 'x')] * 2):
            with self.assertRaises(ValueError):
                Registry(rows)
        with self.assertRaises(ValueError):
            REGISTRY.extend([Action('git_push', 'R0', 'a read, supposedly')])


if __name__ == '__main__':
    unittest.main()
