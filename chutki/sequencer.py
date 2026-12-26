"""Turn labelled sounds into triggers: snap, clap or double_clap."""

GAP = 0.5       # sounds closer than this belong together
COOLDOWN = 2.0  # quiet time after a trigger
QUIET = 1.0     # silence needed before a new group, so applause is ignored
EPS = 1e-6

TRIGGERS = {("snap",): "snap", ("clap",): "clap", ("clap", "clap"): "double_clap"}


class Sequencer:
    def __init__(self):
        self._groups = []   # each group: {onset time: label, or ... while unknown}
        self._fired = None
        self._last = None
        self._noisy = set()   # first onset of each group that followed too closely

    def onset(self, t):
        if self._groups and t - max(self._groups[-1]) <= GAP + EPS:
            self._groups[-1][t] = ...
        else:
            if self._last is not None and t - self._last < QUIET - EPS:
                self._noisy.add(t)
            self._groups.append({t: ...})
        self._last = t

    def label(self, t, label):
        for group in self._groups:
            if t in group:
                group[t] = label

    def tick(self, now):
        if not self._groups:
            return None
        group = self._groups[0]
        if now + EPS < max(group) + GAP or ... in group.values():
            return None
        self._groups.pop(0)
        if len(group) > 2 or min(group) in self._noisy:
            return None
        trigger = TRIGGERS.get(tuple(x for x in group.values() if x))
        if not trigger or (self._fired is not None and now - self._fired < COOLDOWN):
            return None
        self._fired = now
        return trigger
