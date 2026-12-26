"""The settings window and the background application around the listener."""
import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gio, GLib, Gtk  # noqa: E402

from . import apps, autostart, config  # noqa: E402
from .classifier import Classifier  # noqa: E402
from .engine import Engine  # noqa: E402
from .training_window import TrainingWindow  # noqa: E402
from .tray import Tray  # noqa: E402

APP_ID = "io.github.chutki"
ROWS = (("snap", "One snap"), ("double_snap", "Two snaps"), ("clap", "One clap"),
        ("double_clap", "Two claps"), ("triple_clap", "Three claps"))
NOT_TRAINED = "Not trained yet: press Train again"


def selected_index(choices, app_id):
    """Row number in the dropdown; 0 is "Not selected"."""
    for i, (found, _) in enumerate(choices, 1):
        if found == app_id:
            return i
    return 0


def action_buttons(on_train, on_quit):
    """Train again and Quit, side by side."""
    box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12,
                  margin_top=12, halign=Gtk.Align.CENTER)
    for label, action in (("Train again", on_train), ("Quit Chutki", on_quit)):
        button = Gtk.Button(label=label)
        button.connect("clicked", lambda _, run=action: run())
        box.append(button)
    return box


class ChutkiApp(Adw.Application):
    def __init__(self):
        super().__init__(application_id=APP_ID,
                         flags=Gio.ApplicationFlags.HANDLES_COMMAND_LINE)
        self.add_main_option("background", 0, GLib.OptionFlags.NONE,
                             GLib.OptionArg.NONE, "Start without a window", None)
        self.cfg = config.load()
        self.window = None
        self.engine = None
        self.training = None
        self.tray = None
        self.listening_row = None
        self.status = "starting"

    def do_startup(self):
        Adw.Application.do_startup(self)
        self.hold()     # keep listening when the window is closed
        if self.cfg.start_at_login:     # point the entry at this installation
            autostart.set_enabled(True)
        self.start_engine()
        self.tray = Tray(self.get_dbus_connection(), on_open=self.open_window,
                         on_toggle=self.toggle_listening, on_quit=self.quit,
                         state=lambda: (self.cfg.enabled, self.status == "listening"))

    def open_window(self):
        self.show_window()
        if not self.engine:     # never sit silently without training
            self.open_training()

    def toggle_listening(self):
        if self.listening_row:      # the switch saves the change itself
            self.listening_row.set_active(not self.cfg.enabled)
        else:
            self.change(lambda: setattr(self.cfg, "enabled", not self.cfg.enabled))
        if self.tray:
            self.tray.update()

    def start_engine(self):
        try:
            classifier = Classifier()
        except (OSError, ValueError):
            self.show_status(NOT_TRAINED)
            return
        self.engine = Engine(classifier, lambda: self.cfg,
                             on_heard=lambda t: GLib.idle_add(self.show_heard, t),
                             on_status=lambda s: GLib.idle_add(self.show_status, s))
        self.engine.start()

    def stop_engine(self):
        if self.engine:
            self.engine.stop()
            self.engine = None

    def open_training(self):
        if not self.training:
            self.stop_engine()      # training needs the microphone to itself
            self.show_status("paused for training")
            self.training = TrainingWindow(self.training_closed, application=self,
                                           transient_for=self.window)
        self.training.present()

    def training_closed(self):
        self.training = None
        self.start_engine()

    def do_command_line(self, command_line):
        if not command_line.get_options_dict().contains("background"):
            self.open_window()
        elif not self.engine:
            self.open_training()
        return 0

    def do_shutdown(self):
        if self.tray:
            self.tray.close()
            self.tray = None
        if self.training:
            self.training.close()
        self.stop_engine()
        Adw.Application.do_shutdown(self)

    def show_status(self, status):
        self.status = status
        if self.window:
            self.heard_row.set_subtitle(status)
        if self.tray:
            self.tray.update()
        return False

    def show_heard(self, trigger):
        if self.window:
            self.heard_row.set_subtitle(dict(ROWS)[trigger])
        return False

    def change(self, apply):
        apply()
        config.save(self.cfg)

    def show_window(self):
        if not self.window:
            self.window = self.build_window()
        self.window.present()

    def build_window(self):
        window = Adw.PreferencesWindow(application=self, title="Chutki",
                                       hide_on_close=True, search_enabled=False)
        page = Adw.PreferencesPage()
        window.add(page)

        general = Adw.PreferencesGroup()
        listening = Adw.SwitchRow(title="Listening", active=self.cfg.enabled)
        listening.connect("notify::active", lambda row, _: self.change(
            lambda: setattr(self.cfg, "enabled", row.get_active())))
        general.add(listening)
        self.listening_row = listening
        icon = Adw.SwitchRow(title="Hide system mic icon", active=self.cfg.hide_mic_icon,
                             subtitle="GNOME only. The tray icon still shows listening")
        icon.connect("notify::active", lambda row, _: self.change(
            lambda: setattr(self.cfg, "hide_mic_icon", row.get_active())))
        general.add(icon)
        self.heard_row = Adw.ActionRow(title="Last heard", subtitle=self.status)
        general.add(self.heard_row)
        login = Adw.SwitchRow(title="Start at login", active=self.cfg.start_at_login)
        login.connect("notify::active", self.on_login)
        general.add(login)
        general.add(action_buttons(self.open_training, self.quit))
        page.add(general)

        sounds = Adw.PreferencesGroup(title="Open an app with a sound")
        choices = apps.installed()
        names = ["Not selected"] + [name for _, name in choices]
        for trigger, title in ROWS:
            row = Adw.ComboRow(
                title=title, model=Gtk.StringList.new(names), enable_search=True,
                expression=Gtk.PropertyExpression.new(Gtk.StringObject, None, "string"))
            row.set_selected(selected_index(choices, self.cfg.actions[trigger]))
            row.connect("notify::selected", self.on_choice, trigger, choices)
            sounds.add(row)
        page.add(sounds)

        more = Adw.PreferencesGroup()
        sensitivity = Adw.ActionRow(title="Sensitivity",
                                    subtitle="Higher accepts less exact sounds")
        scale = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 1, 0.05)
        scale.set_value(self.cfg.sensitivity)
        scale.set_size_request(200, -1)
        scale.connect("value-changed", lambda s: self.change(
            lambda: setattr(self.cfg, "sensitivity", round(s.get_value(), 2))))
        sensitivity.add_suffix(scale)
        more.add(sensitivity)
        page.add(more)
        return window

    def on_login(self, row, _):
        autostart.set_enabled(row.get_active())
        self.change(lambda: setattr(self.cfg, "start_at_login", row.get_active()))

    def on_choice(self, row, _, trigger, choices):
        i = row.get_selected()
        app_id = choices[i - 1][0] if i else None
        self.change(lambda: self.cfg.actions.__setitem__(trigger, app_id))
