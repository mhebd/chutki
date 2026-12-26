"""A tray icon, spoken directly over D-Bus (GTK 4 has no tray support).

Implements org.kde.StatusNotifierItem and its menu, com.canonical.dbusmenu.
On a desktop without a tray nothing appears and nothing fails.
"""
from gi.repository import Gio, GLib

ITEM_PATH = "/StatusNotifierItem"
MENU_PATH = "/MenuBar"
WATCHER = "org.kde.StatusNotifierWatcher"
ICON_ON = "audio-input-microphone-symbolic"
ICON_OFF = "microphone-sensitivity-muted-symbolic"
OPEN, LISTENING, LINE, QUIT = 1, 2, 3, 4

XML = """<node>
<interface name="org.kde.StatusNotifierItem">
  <property name="Category" type="s" access="read"/>
  <property name="Id" type="s" access="read"/>
  <property name="Title" type="s" access="read"/>
  <property name="Status" type="s" access="read"/>
  <property name="IconName" type="s" access="read"/>
  <property name="ToolTip" type="(sa(iiay)ss)" access="read"/>
  <property name="ItemIsMenu" type="b" access="read"/>
  <property name="Menu" type="o" access="read"/>
  <method name="Activate"><arg type="i" direction="in"/><arg type="i" direction="in"/></method>
  <method name="SecondaryActivate"><arg type="i" direction="in"/><arg type="i" direction="in"/></method>
  <signal name="NewIcon"/>
  <signal name="NewToolTip"/>
</interface>
<interface name="com.canonical.dbusmenu">
  <property name="Version" type="u" access="read"/>
  <property name="Status" type="s" access="read"/>
  <method name="GetLayout">
    <arg type="i" direction="in"/><arg type="i" direction="in"/><arg type="as" direction="in"/>
    <arg type="u" direction="out"/><arg type="(ia{sv}av)" direction="out"/>
  </method>
  <method name="GetGroupProperties">
    <arg type="ai" direction="in"/><arg type="as" direction="in"/>
    <arg type="a(ia{sv})" direction="out"/>
  </method>
  <method name="Event">
    <arg type="i" direction="in"/><arg type="s" direction="in"/>
    <arg type="v" direction="in"/><arg type="u" direction="in"/>
  </method>
  <method name="AboutToShow"><arg type="i" direction="in"/><arg type="b" direction="out"/></method>
  <signal name="LayoutUpdated"><arg type="u"/><arg type="i"/></signal>
</interface>
</node>"""


class Tray:
    def __init__(self, connection, on_open, on_toggle, on_quit, state):
        """state() returns (switched on, actually listening)."""
        self._bus = connection
        self._actions = {OPEN: on_open, LISTENING: on_toggle, QUIT: on_quit}
        self._state = state
        self._revision = 1
        item, menu = Gio.DBusNodeInfo.new_for_xml(XML).interfaces
        self._ids = [connection.register_object(path, info, self._call, self._get, None)
                     for path, info in ((ITEM_PATH, item), (MENU_PATH, menu))]
        # Registers now, and again if the desktop's tray restarts.
        self._watch = Gio.bus_watch_name_on_connection(
            connection, WATCHER, Gio.BusNameWatcherFlags.NONE, self._register, None)

    def close(self):
        Gio.bus_unwatch_name(self._watch)
        for object_id in self._ids:
            self._bus.unregister_object(object_id)
        self._ids = []

    def update(self):
        """Call when the state changes."""
        self._revision += 1
        self._emit(ITEM_PATH, "org.kde.StatusNotifierItem", "NewIcon")
        self._emit(ITEM_PATH, "org.kde.StatusNotifierItem", "NewToolTip")
        self._emit(MENU_PATH, "com.canonical.dbusmenu", "LayoutUpdated",
                   GLib.Variant("(ui)", (self._revision, 0)))

    def _emit(self, path, interface, signal, args=None):
        self._bus.emit_signal(None, path, interface, signal, args)

    def _register(self, *_):
        self._bus.call(WATCHER, "/StatusNotifierWatcher", WATCHER,
                       "RegisterStatusNotifierItem",
                       GLib.Variant("(s)", (self._bus.get_unique_name(),)), None,
                       Gio.DBusCallFlags.NONE, -1, None, None)

    def _get(self, _bus, _sender, path, _interface, name):
        if path == MENU_PATH:
            return {"Version": GLib.Variant("u", 3), "Status": GLib.Variant("s", "normal")}[name]
        listening = self._state()[1]
        icon = ICON_ON if listening else ICON_OFF
        tip = "Listening" if listening else "Not listening"
        return {"Category": GLib.Variant("s", "ApplicationStatus"),
                "Id": GLib.Variant("s", "chutki"),
                "Title": GLib.Variant("s", "Chutki"),
                "Status": GLib.Variant("s", "Active"),
                "IconName": GLib.Variant("s", icon),
                "ToolTip": GLib.Variant("(sa(iiay)ss)", (icon, [], "Chutki", tip)),
                "ItemIsMenu": GLib.Variant("b", True),
                "Menu": GLib.Variant("o", MENU_PATH)}[name]

    def _entries(self):
        def text(label):
            return {"label": GLib.Variant("s", label)}

        listening = text("Listening")
        listening["toggle-type"] = GLib.Variant("s", "checkmark")
        listening["toggle-state"] = GLib.Variant("i", int(self._state()[0]))
        return {OPEN: text("Open Chutki"), LISTENING: listening,
                LINE: {"type": GLib.Variant("s", "separator")}, QUIT: text("Quit Chutki")}

    def _call(self, _bus, _sender, _path, _interface, method, params, invocation):
        args = params.unpack()
        result = None
        if method == "Activate":
            self._actions[OPEN]()
        elif method == "GetLayout":
            children = [GLib.Variant("(ia{sv}av)", (i, props, []))
                        for i, props in self._entries().items()] if args[0] == 0 else []
            root = {"children-display": GLib.Variant("s", "submenu")}
            result = GLib.Variant("(u(ia{sv}av))", (self._revision, (args[0], root, children)))
        elif method == "GetGroupProperties":
            entries = self._entries()
            wanted = args[0] or list(entries)
            result = GLib.Variant("(a(ia{sv}))",
                                  ([(i, entries[i]) for i in wanted if i in entries],))
        elif method == "AboutToShow":
            result = GLib.Variant("(b)", (False,))
        elif method == "Event":
            item, event = args[0], args[1]
            if event == "clicked" and item in self._actions:
                invocation.return_value(None)   # answer first: the action may quit
                self._actions[item]()
                return
        invocation.return_value(result)
