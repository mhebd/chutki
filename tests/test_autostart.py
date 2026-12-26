from chutki.autostart import set_enabled


def test_enable_then_disable(tmp_path):
    path = tmp_path / "autostart" / "io.github.chutki.desktop"
    set_enabled(True, path)
    text = path.read_text()
    assert "--background" in text and "run.py" in text
    set_enabled(False, path)
    assert not path.exists()
    set_enabled(False, path)
