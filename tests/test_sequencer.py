from chutki.sequencer import Sequencer


def play(*sounds, until=6.0):  # sounds: (time, label)
    s, out = Sequencer(), []
    events = sorted([(t, 0, l, t) for t, l in sounds]
                    + [(t + 0.4, 1, l, t) for t, l in sounds],
                    key=lambda e: e[:2])
    for i in range(int(until * 100)):
        now = i / 100
        while events and events[0][0] <= now:
            _, kind, label, t = events.pop(0)
            s.onset(t) if kind == 0 else s.label(t, label)
        if r := s.tick(now):
            out.append(r)
    return out


def test_snap():          assert play((1.0, "snap")) == ["snap"]
def test_one_clap():      assert play((1.0, "clap")) == ["clap"]
def test_double_clap():   assert play((1.0, "clap"), (1.3, "clap")) == ["double_clap"]
def test_late_second():   assert play((1.0, "clap"), (3.5, "clap")) == ["clap", "clap"]
def test_three_claps():   assert play((1.0, "clap"), (1.3, "clap"), (1.6, "clap")) == []
def test_applause():      assert play(*[(1 + i * 0.2, "clap") for i in range(12)]) == []
def test_noise():         assert play((1.0, None)) == []
def test_cooldown():      assert play((1.0, "snap"), (1.8, "snap")) == ["snap"]
def test_echo_is_ignored():   assert play((1.0, "clap"), (1.2, None)) == ["clap"]
def test_mixed_is_nothing():  assert play((1.0, "clap"), (1.3, "snap")) == []
