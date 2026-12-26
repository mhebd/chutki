import pytest

from chutki.ui import NOT_TRAINED, ChutkiApp, Gtk, action_buttons, selected_index

APPS = [("a.desktop", "A"), ("b.desktop", "B")]


def test_first_choice_is_not_selected():
    assert selected_index(APPS, None) == 0


def test_chosen_app_is_found():
    assert selected_index(APPS, "b.desktop") == 2


def test_uninstalled_app_shows_not_selected():
    assert selected_index(APPS, "gone.desktop") == 0


@pytest.mark.parametrize("background", [True, False])
def test_untrained_start_opens_training_even_in_the_background(background):
    opened = []

    class CommandLine:
        def get_options_dict(self):
            return self

        def contains(self, name):
            return background and name == "background"

    class App:
        engine = None
        show_window = staticmethod(lambda: opened.append("settings"))
        open_training = staticmethod(lambda: opened.append("training"))

    ChutkiApp.do_command_line(App(), CommandLine())
    assert opened[-1] == "training"


def test_untrained_status_names_the_real_button():
    assert "Train again" in NOT_TRAINED


def test_train_and_quit_share_one_line():
    pressed = []
    row = action_buttons(lambda: pressed.append("train"), lambda: pressed.append("quit"))
    assert row.get_orientation() == Gtk.Orientation.HORIZONTAL
    train, quit_button = row.get_first_child(), row.get_last_child()
    assert [train.get_label(), quit_button.get_label()] == ["Train again", "Quit Chutki"]
    train.emit("clicked")
    quit_button.emit("clicked")
    assert pressed == ["train", "quit"]
