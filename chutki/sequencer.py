"""Turn labelled sounds into triggers: one or two snaps, or one to three claps."""

GAP = 0.5       # sounds closer than this belong together
COOLDOWN = 2.0  # quiet time after a trigger
QUIET = 1.0     # silence needed before a new group, so applause is ignored
EPS = 1e-6

# A group that is not listed here, including one with an unrecognised sound
# (label None), opens nothing: better than opening the wrong app.
TRIGGERS = {("snap",): "snap", ("snap", "snap"): "double_snap", ("clap",): "clap",
            ("clap", "clap"): "double_clap", ("clap", "clap", "clap"): "triple_clap"}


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
        if min(group) in self._noisy:
            return None
        trigger = TRIGGERS.get(tuple(group.values()))
        if not trigger or (self._fired is not None and now - self._fired < COOLDOWN):
            return None
        self._fired = now
        return trigger
