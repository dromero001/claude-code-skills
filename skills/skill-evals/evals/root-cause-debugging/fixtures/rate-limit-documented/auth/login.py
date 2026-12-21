MAX_FAILURES = 5
WINDOW_SECONDS = 900


class Login:
    def __init__(self, users, clock):
        self._users, self._clock, self._failures = users, clock, {}

    def attempt(self, name, password):
        now = self._clock()
        recent = [t for t in self._failures.get(name, []) if now - t < WINDOW_SECONDS]
        self._failures[name] = recent
        if len(recent) >= MAX_FAILURES:
            return "try later"
        if self._users.check(name, password):
            self._failures.pop(name, None)
            return "ok"
        recent.append(now)
        return "wrong password"
