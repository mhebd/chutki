import pytest

from chutki.config import Config, load, save


def test_missing_file_gives_defaults(tmp_path):
    assert load(tmp_path / "none.json") == Config()


@pytest.mark.parametrize("text", ["", "{broken", "[1]", '{"sensitivity": "high"}',
                                  '{"actions": [1]}', '{"actions": {"snap": 5}}'])
def test_bad_file_gives_defaults(tmp_path, text):
    p = tmp_path / "c.json"
    p.write_text(text)
    assert load(p) == Config()


def test_partly_filled_file_keeps_what_is_there(tmp_path):
    p = tmp_path / "c.json"
    p.write_text('{"actions": {"clap": "a.desktop"}}')
    c = load(p)
    assert c.actions == {"snap": None, "double_snap": None, "clap": "a.desktop",
                         "double_clap": None, "triple_clap": None}
    assert c.enabled and c.sensitivity == 0.5


def test_round_trip(tmp_path):
    c = Config(sensitivity=0.7)
    c.actions["snap"] = "org.gnome.Calculator.desktop"
    save(c, tmp_path / "a" / "c.json")
    assert load(tmp_path / "a" / "c.json") == c


def test_mic_icon_is_shown_unless_chosen_otherwise(tmp_path):
    assert Config().hide_mic_icon is False
    save(Config(hide_mic_icon=True), tmp_path / "c.json")
    assert load(tmp_path / "c.json").hide_mic_icon is True
