"""Short-lived personal tokens. No persistence or fallback to another session."""
from threading import Lock, Timer
from time import monotonic


class HubSpotSessions:
    lifetime = 30 * 60

    def __init__(self):
        self._entries = {}
        self._lock = Lock()

    def connect(self, session_id, token):
        # Remove idle secrets even if the user closes their browser without logging out.
        timer = Timer(self.lifetime, self._expire, args=(session_id,))
        timer.daemon = True
        with self._lock:
            self._remove(session_id)
            self._entries[session_id] = (token, monotonic() + self.lifetime, timer)
            timer.start()

    def _remove(self, session_id):
        entry = self._entries.pop(session_id, None)
        if entry:
            entry[2].cancel()

    def _expire(self, session_id):
        # An old timer may still be running after a reconnect.
        with self._lock:
            entry = self._entries.get(session_id)
            if entry and monotonic() >= entry[1]:
                self._remove(session_id)

    def get(self, session_id):
        with self._lock:
            entry = self._entries.get(session_id)
            if entry and monotonic() < entry[1]:
                return entry[0]
            self._remove(session_id)
            return None

    def disconnect(self, session_id, *, expected_token=None):
        with self._lock:
            entry = self._entries.get(session_id)
            if entry and expected_token is not None and expected_token != entry[0]:
                return
            self._remove(session_id)


hubspot_sessions = HubSpotSessions()
