from chutki.ui import selected_index

APPS = [("a.desktop", "A"), ("b.desktop", "B")]


def test_first_choice_is_not_selected():
    assert selected_index(APPS, None) == 0


def test_chosen_app_is_found():
    assert selected_index(APPS, "b.desktop") == 2


def test_uninstalled_app_shows_not_selected():
    assert selected_index(APPS, "gone.desktop") == 0
