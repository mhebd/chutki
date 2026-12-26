"""Runs against a private D-Bus with a stand-in for the desktop's tray."""
import shutil
import subprocess
import time

import pytest
from gi.repository import Gio, GLib

from chutki.tray import Tray

pytestmark = pytest.mark.skipif(not shutil.which("dbus-daemon"), reason="no dbus-daemon")

WATCHER = """<node><interface name="org.kde.StatusNotifierWatcher">
  <method name="RegisterStatusNotifierItem"><arg type="s" direction="in"/></method>
</interface></node>"""


def wait(until):
    deadline = time.monotonic() + 5
    while not until() and time.monotonic() < deadline:
        GLib.MainContext.default().iteration(False)
        time.sleep(0.001)
    assert until()


class Desktop:
    def __init__(self):
        self.daemon = subprocess.Popen(["dbus-daemon", "--session", "--nofork",
                                        "--print-address"], stdout=subprocess.PIPE, text=True)
        address = self.daemon.stdout.readline().strip()
        flags = (Gio.DBusConnectionFlags.AUTHENTICATION_CLIENT
                 | Gio.DBusConnectionFlags.MESSAGE_BUS_CONNECTION)
        self.host, self.app = (Gio.DBusConnection.new_for_address_sync(address, flags, None, None)
                               for _ in range(2))
        self.registered, self.signals = [], []
        node = Gio.DBusNodeInfo.new_for_xml(WATCHER)
        self.host.register_object("/StatusNotifierWatcher", node.interfaces[0],
                                  self._register, None, None)
        self.host.signal_subscribe(None, None, None, None, None, Gio.DBusSignalFlags.NONE,
                                   lambda *a: self.signals.append(a[4]))

    def _register(self, _c, _sender, _path, _iface, _method, params, invocation):
        self.registered.append(params.unpack()[0])
        invocation.return_value(None)

    def show_tray(self):
        self.host.call_sync("org.freedesktop.DBus", "/org/freedesktop/DBus",
                            "org.freedesktop.DBus", "RequestName",
                            GLib.Variant("(su)", ("org.kde.StatusNotifierWatcher", 0)),
                            None, Gio.DBusCallFlags.NONE, 1000, None)

    def call(self, path, interface, method, signature=None, *args):
        result = []
        self.host.call(self.app.get_unique_name(), path, interface, method,
                       GLib.Variant(signature, args) if signature else None, None,
                       Gio.DBusCallFlags.NONE, 2000, None,
                       lambda c, r: result.append(c.call_finish(r)))
        wait(lambda: result)
        return result[0].unpack()

    def prop(self, name):
        return self.call("/StatusNotifierItem", "org.freedesktop.DBus.Properties", "Get",
                         "(ss)", "org.kde.StatusNotifierItem", name)[0]

    def menu(self):
        _, (_, _, children) = self.call("/MenuBar", "com.canonical.dbusmenu", "GetLayout",
                                        "(iias)", 0, -1, [])
        return [(i, props) for i, props, _ in children]

    def click(self, item):
        self.call("/MenuBar", "com.canonical.dbusmenu", "Event", "(isvu)",
                  item, "clicked", GLib.Variant("i", 0), 0)


@pytest.fixture
def desktop():
    d = Desktop()
    yield d
    d.daemon.terminate()
    d.daemon.wait()


@pytest.fixture
def tray(desktop):
    state = {"enabled": True, "listening": True, "pressed": []}
    desktop.show_tray()
    icon = Tray(desktop.app, on_open=lambda: state["pressed"].append("open"),
                on_toggle=lambda: state["pressed"].append("toggle"),
                on_quit=lambda: state["pressed"].append("quit"),
                state=lambda: (state["enabled"], state["listening"]))
    wait(lambda: desktop.registered)
    yield icon, state
    icon.close()


def test_registers_with_the_desktop(desktop, tray):
    assert desktop.registered == [desktop.app.get_unique_name()]


def test_registers_when_the_tray_appears_later(desktop):
    icon = Tray(desktop.app, lambda: None, lambda: None, lambda: None, lambda: (True, True))
    desktop.show_tray()
    wait(lambda: desktop.registered)
    icon.close()


def test_menu_entries_and_their_actions(desktop, tray):
    menu = desktop.menu()
    assert [p.get("label") for _, p in menu] == ["Open Chutki", "Listening", None,
                                                 "Quit Chutki"]
    assert menu[1][1]["toggle-state"] == 1
    for item, props in menu:
        if "label" in props:
            desktop.click(item)
    assert tray[1]["pressed"] == ["open", "toggle", "quit"]


def test_left_click_opens(desktop, tray):
    desktop.call("/StatusNotifierItem", "org.kde.StatusNotifierItem", "Activate",
                 "(ii)", 0, 0)
    assert tray[1]["pressed"] == ["open"]


def test_icon_and_tick_follow_the_state(desktop, tray):
    icon, state = tray
    on = desktop.prop("IconName")
    state.update(enabled=False, listening=False)
    icon.update()
    wait(lambda: "NewIcon" in desktop.signals and "LayoutUpdated" in desktop.signals)
    assert desktop.prop("IconName") != on
    assert desktop.menu()[1][1]["toggle-state"] == 0
