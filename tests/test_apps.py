from chutki.apps import installed, launch


def test_launch_unknown_or_unset_returns_false():
    assert launch(None) is False
    assert launch("no-such-app.desktop") is False


def test_installed_lists_apps_sorted_by_name():
    names = [name for _, name in installed()]
    assert names and names == sorted(names, key=str.casefold)
