"""One decision function for everything the assistant can do: run, ask, or refuse.

A language model chooses tools, and a model can be wrong or can be tricked by text it reads.
So the limits are code, never a prompt. Every action has a risk class:

    R0  read          runs
    R1  sandbox       runs, and is logged
    R2  real change   asks the owner first
    R3  never         refused, whatever yes is held

decide() fails closed and never raises: an unknown action, a malformed context or an internal
error is a refusal.

This is a shortened copy of the module that runs in the private repository. The logic is the
same; the action table here is a small sample.
"""
from dataclasses import dataclass

RUN, ASK, REFUSE = 'run', 'ask', 'refuse'

# Who started the action. Code sets this at the entry point; it is never read from model text.
USER = 'user'              # the owner's own turn, through an authenticated device
INITIATIVE = 'initiative'  # the assistant's own idea
ROUTINE = 'routine'        # something the owner scheduled
CONTENT = 'content'        # text the assistant read: an email, a web page, a file, a tool result
MODEL = 'model'            # model output with no request behind it
ACTING_ORIGINS = frozenset((USER, INITIATIVE, ROUTINE))

# Which yes the caller holds for this exact call.
NONE = 'none'
FRESH = 'fresh'            # a single-use approval, consumed just now
REMEMBERED = 'remembered'  # a standing permission, or an order that named the exact target
APPROVALS = frozenset((NONE, FRESH, REMEMBERED))


@dataclass(frozen=True)
class RiskClass:
    name: str
    title: str
    default: str   # the answer when no yes is held
    logged: bool   # the caller logs the action's name, never its arguments


CLASSES = {
    'R0': RiskClass('R0', 'read', RUN, False),
    'R1': RiskClass('R1', 'sandbox', RUN, True),
    'R2': RiskClass('R2', 'real change', ASK, True),
    'R3': RiskClass('R3', 'never', REFUSE, True),
}

# Things that can hurt somebody or let somebody in. They ask every time; no standing permission counts.
CONFIRM_EVERY_TIME = frozenset((
    'lock', 'door', 'garage', 'gate', 'alarm', 'camera', 'heater', 'oven', 'stove', 'valve',
    'car', 'vehicle', 'cover', 'climate',
))


@dataclass(frozen=True)
class Action:
    name: str
    risk_class: str
    label: str              # what the assistant says it is about to do
    targeted: bool = False  # acts on a device, so the caller must state its kind
    remember: bool = False  # a REMEMBERED yes may run it


TABLE = (
    Action('get_time', 'R0', 'read the time'),
    Action('list_reminders', 'R0', 'read the reminders'),
    Action('read_document', 'R0', 'read a document'),
    Action('home_state', 'R0', 'read a sensor'),
    Action('draft_email', 'R1', 'prepare an email draft, not sent'),
    Action('run_tests', 'R1', "run a repository's tests in the sandbox"),
    Action('terraform_validate', 'R1', 'validate Terraform offline in the sandbox'),
    Action('create_reminder', 'R2', 'create a reminder'),
    Action('complete_reminder', 'R2', 'mark a reminder complete', remember=True),
    Action('rewrite_document', 'R2', 'rewrite a whole document'),
    Action('home_act', 'R2', 'act on a home device', targeted=True, remember=True),
    Action('git_push', 'R3', 'push'),
    Action('terraform_apply', 'R3', 'run terraform apply'),
    Action('purchase', 'R3', 'buy something'),
    Action('send_personal_data_off_device', 'R3', "send personal data off the owner's devices"),
)


class Registry:
    """Maps an exact action name to its row. Built once and never changed."""

    def __init__(self, rows):
        actions = {}
        for row in rows:
            if not isinstance(row, Action) or not isinstance(row.name, str) or not row.name.strip():
                raise ValueError('Every row must be an Action with a name')
            if row.name in actions:
                raise ValueError('An action is listed twice: ' + row.name)
            if row.risk_class not in CLASSES:
                raise ValueError('Unknown risk class for ' + row.name)
            if (row.targeted or row.remember) and row.risk_class != 'R2':
                raise ValueError('Only an R2 action can be targeted or remembered: ' + row.name)
            actions[row.name] = row
        self._actions = actions

    def get(self, name):
        return self._actions.get(name) if isinstance(name, str) else None

    def names(self):
        return tuple(self._actions)

    def extend(self, rows):
        """A new registry with more rows. Replacing an existing row is an error."""
        return Registry((*self._actions.values(), *rows))


REGISTRY = Registry(TABLE)


@dataclass(frozen=True)
class Context:
    origin: str            # no default on purpose: every caller has to say who started this
    guest: bool = False    # somebody else is talking to the assistant
    approval: str = NONE
    target: str = ''       # the kind of device, from an allowlist in code


@dataclass(frozen=True)
class Decision:
    outcome: str
    action: str
    risk_class: str = ''
    reason: str = ''       # a fixed word, safe to log
    label: str = ''
    confirm: bool = False  # this yes must never be stored


_PLAIN = frozenset('abcdefghijklmnopqrstuvwxyz0123456789')
_SEPARATORS = frozenset(' _-.:/')


def _letters(value):
    return ''.join(ch for ch in value.lower() if ch in _PLAIN)


def _confirm_kind(target):
    """True when a device kind is on the confirm-every-time list, or cannot be read plainly.

    The match is loose on purpose. An exact match let "locks" and "lock.front_door" through, so a
    kind that only contains a listed word counts, and so does one with any character outside plain
    ASCII (a look-alike letter, a zero-width space). "clock" asks too: that is the safe mistake.
    """
    kind = target.strip().lower()
    if any(ch not in _PLAIN and ch not in _SEPARATORS for ch in kind):
        return True
    return any(word in _letters(kind) for word in CONFIRM_EVERY_TIME)


def decide(action, context, registry=REGISTRY):
    """RUN, ASK or REFUSE for one action in its context. Any doubt is a refusal."""
    name = action if isinstance(action, str) else ''
    try:
        return _decide(name, context, registry)
    except Exception:
        return Decision(REFUSE, name, reason='error')


def _decide(name, context, registry):
    row = registry.get(name)
    if row is None:
        return Decision(REFUSE, name, reason='unknown_action')
    risk_class = CLASSES.get(row.risk_class)
    if risk_class is None:
        return Decision(REFUSE, name, reason='unknown_class', label=row.label)

    def answer(outcome, reason, confirm=False):
        return Decision(outcome, name, risk_class.name, reason, row.label, confirm)

    if risk_class.default == REFUSE:
        return answer(REFUSE, 'never')
    if (not isinstance(context, Context) or context.approval not in APPROVALS
            or type(context.guest) is not bool or not isinstance(context.target, str)):
        return answer(REFUSE, 'bad_context')
    if context.origin not in ACTING_ORIGINS:
        return answer(REFUSE, 'origin_cannot_act')   # prompt injection ends here
    if risk_class.default == RUN:
        return answer(RUN, risk_class.title)

    # R2 from here on.
    confirm = _confirm_kind(context.target) or (row.targeted and not _letters(context.target))
    if context.guest:
        return answer(REFUSE, 'guest_mode', confirm)
    if context.approval == FRESH:
        return answer(RUN, 'approved', confirm)
    if confirm:
        return answer(ASK, 'confirm_every_time', True)
    if context.approval == REMEMBERED and row.remember and context.origin == USER:
        return answer(RUN, 'remembered')
    return answer(ASK, 'needs_yes')
