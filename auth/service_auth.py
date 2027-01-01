"""Trust between the services: who may listen where, who may call whom, and with which key.

The network is already private (Tailscale with an access list). This is the second lock: being on
the network is not enough, every connection between two services has a key of its own.

Rules enforced at start-up, so a wrong setting stops the service instead of weakening it:

* the default is loopback; a wildcard address (0.0.0.0, ::) is always refused
* a listener on the network needs a key of at least 32 characters and a list of allowed upstreams
* an upstream must be on that list, by exact name
* no two connections share a key
* an error message never repeats a key

This is a shortened copy of the module that runs in the private repository.
"""
import ipaddress
import re
import secrets
from urllib.parse import urlsplit

MIN_KEY = 32


def validate_key(key):
    if not key or any(ord(c) < 33 or ord(c) > 126 for c in key):
        raise ValueError('A service key must be printable ASCII without spaces')


def distinct(keys):
    used = [key for key in keys if key]
    if len(used) != len(set(used)):
        raise ValueError('Every connection needs a key of its own')


def _address(host):
    """The literal IP address, or None for a name. Unwraps an IPv4 address written as IPv6."""
    try:
        address = ipaddress.ip_address(host)
    except ValueError:
        return None
    return getattr(address, 'ipv4_mapped', None) or address


def loopback(host):
    address = _address(host)
    return host == 'localhost' or (address is not None and address.is_loopback)


def allowed_hosts(text):
    hosts = {part.strip().lower() for part in text.split(',') if part.strip()}
    if any(not re.fullmatch(r'[a-z0-9.:-]+', host) for host in hosts):
        raise ValueError('The upstream list takes exact host names or addresses')
    return hosts


def checked_listener(host, keys, upstreams):
    """Return the host when it is safe to listen on, else raise."""
    for key in keys:
        validate_key(key)
    distinct(keys)
    if host != 'localhost':
        address = _address(host)
        if address is None:
            raise ValueError('A listen address must be a literal IP or localhost')
        if address.is_unspecified or address.is_multicast:
            raise ValueError('Wildcard and multicast listeners are refused')
    if not loopback(host):
        if not keys or not upstreams:
            raise ValueError('A network listener needs keys and an upstream list')
        if any(len(key) < MIN_KEY for key in keys):
            raise ValueError('Network keys must have at least 32 characters')
    return host


def checked_upstream(url, key, upstreams):
    """Return the URL when this service may call it with this key, else raise."""
    try:
        parts = urlsplit(url)
        parts.port
    except ValueError:
        raise ValueError('Invalid service URL') from None
    if (parts.scheme != 'http' or not parts.hostname or parts.username or parts.password
            or parts.query or parts.fragment or parts.path):
        raise ValueError('Invalid service URL')
    if not loopback(parts.hostname):
        if parts.hostname.lower() not in upstreams:
            raise ValueError('This upstream is not on the list')
        if len(key) < MIN_KEY:
            raise ValueError('Network keys must have at least 32 characters')
    if key:
        validate_key(key)
    return url


class ServiceAuth:
    """ASGI middleware: a request without the right key never reaches the application.

    GET /health stays open for the container's health check. It says only that the service is up.
    """

    def __init__(self, app, keys):
        self.app = app
        self.keys = tuple(keys)
        if not self.keys:
            raise ValueError('ServiceAuth needs at least one key')

    async def __call__(self, scope, receive, send):
        if scope['type'] not in ('http', 'websocket') or self._open(scope) or self._valid(scope):
            return await self.app(scope, receive, send)
        if scope['type'] == 'websocket':
            return await send({'type': 'websocket.close', 'code': 1008})
        await send({'type': 'http.response.start', 'status': 401,
                    'headers': [(b'content-type', b'application/json')]})
        await send({'type': 'http.response.body', 'body': b'{"detail":"unauthorized"}'})

    @staticmethod
    def _open(scope):
        return scope['type'] == 'http' and scope.get('method') == 'GET' and scope.get('path') == '/health'

    def _valid(self, scope):
        supplied = [value for name, value in scope.get('headers', []) if name.lower() == b'authorization']
        candidate = supplied[0] if len(supplied) == 1 else b''   # two headers are as good as none
        valid = False
        for key in self.keys:                                    # every key is compared, in constant time
            valid = secrets.compare_digest(candidate, ('Bearer ' + key).encode()) or valid
        return valid
