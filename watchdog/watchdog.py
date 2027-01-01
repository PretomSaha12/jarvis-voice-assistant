"""Notices that the home server stopped answering, and says so once.

It runs on a second machine, as one short check every two minutes from a systemd timer. It asks
the gateway's open GET /health, so it needs no key. It sees a server that is off, hung, off the
network or without its gateway. It does not see a gateway that answers while the model behind it
does not.

Only two fixed sentences can ever leave the house, and the state is written before the alert is
sent: a crash in between repeats an alert and never loses one.

This is a shortened copy of the module that runs in the private repository, which also has quiet
hours and a test alert. Standard library only.
"""
import dataclasses
import datetime as dt
import json
import os
import tempfile

DOWN = 'Watchdog: the home server does not answer.'
UP = 'Watchdog: the home server answers again.'
MISSES = 3                            # one lost packet is not an outage
STALE = dt.timedelta(minutes=15)      # after a longer pause, earlier misses say nothing about now
SPACING = dt.timedelta(hours=1)       # a server that keeps falling over is one alert an hour


@dataclasses.dataclass
class State:
    misses: int = 0
    told: bool = False                    # the last message that got out said "does not answer"
    alerted: dt.datetime | None = None
    checked: dt.datetime | None = None

    @classmethod
    def read(cls, path):
        """A missing or damaged file is an empty state: the watchdog starts counting again."""
        try:
            data = json.loads(path.read_text())
            times = {name: dt.datetime.fromisoformat(data[name]) if data.get(name) else None
                     for name in ('alerted', 'checked')}
            if any(value is not None and value.tzinfo is None for value in times.values()):
                return cls()
            return cls(misses=int(data['misses']), told=data.get('told') is True, **times)
        except (OSError, ValueError, TypeError, KeyError, AttributeError):
            return cls()

    def write(self, path):
        """Atomic: a reader sees the old file or the new one, never half of one."""
        data = {name: value.isoformat() if isinstance(value, dt.datetime) else value
                for name, value in dataclasses.asdict(self).items()}
        handle, temporary = tempfile.mkstemp(dir=path.parent, prefix='.state-')   # mode 600
        try:
            with os.fdopen(handle, 'w') as file:
                json.dump(data, file)
            os.replace(temporary, path)
        except BaseException:
            os.unlink(temporary)
            raise


def within(earlier, now, span):
    """True when `earlier` is at most `span` ago. A time in the future (a clock set back) is not."""
    return earlier is not None and dt.timedelta(0) <= now - earlier <= span


def check(path, now, healthy, push):
    """One check. `healthy()` asks the server; `push(text)` returns True when the alert got out."""
    state = State.read(path)
    if not state.told and not within(state.checked, now, STALE):
        state.misses = 0
    up = healthy()
    state.misses = 0 if up else state.misses + 1
    state.checked = now
    state.write(path)

    due = state.told if up else state.misses >= MISSES and not state.told
    if not due:
        return 'the server answers' if up else f'no answer, {state.misses} in a row'
    if not up and within(state.alerted, now, SPACING):
        return 'no answer; the last alert is less than an hour old'
    if not push(UP if up else DOWN):
        return 'the alert could not be sent; the next check tries again'
    state.told = not up
    state.alerted = state.alerted if up else now
    state.write(path)
    return 'the owner was told'
